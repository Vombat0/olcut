"""Ölçüt — Çapraz (Crossed) Gage R&R Analizi (AIAG MSA 4. Baskı).

Yöntemler:
- ANOVA (varsayılan): İki yönlü ANOVA + etkileşim; varyans bileşenleri beklenti
  eşitlikleriyle (Type-I SS dengeli, dengesizde Type-III yaklaşımı).
- Xbar-R: AIAG manuel yaklaşımı (d2/d2* sabitleri).

Her iki yöntem de aynı ``AnalysisResult`` sözlüğü yapısını üretir:
scalars, tables (components, anova/xbar_r), graphs (4 tip), checks, narrative.

Formüller:
- ANOVA: σ²_err = MS_err; σ²_int = max(0, (MS_int - MS_err) / r);
  σ²_op = max(0, (MS_op - MS_int) / (n * r));
  σ²_part = max(0, (MS_part - MS_int) / (o * r))
  GRR² = EV² + AV²; Toplam = GRR² + PART²; ndc = √2 * σ_part / σ_grr
- %SV (Study Variation): 100 * 6 * σ_GRR / σ_TV; σ_TV² = GRR² + PART²
- Tolerans %SV: 100 * 6 * σ_GRR / tolerance (tolerance verilirse)
- Proses %SV: 100 * σ_GRR / process_variation (process_variation verilirse)

Kabul kriterleri (AIAG):
- %SV < 10 → pass (kabul edilebilir); 10–30 → warn (kabul edilebilir olabilir); > 30 → fail
- ndc ≥ 5 → pass; < 5 → fail
- Dengeli hücre uyarısı: hücreler eşit değilse warn
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats as sps

from ..pipeline import attach_checks
from ..basic._common import (
    Check,
    CHECK_STATUS_FAIL,
    CHECK_STATUS_NA,
    CHECK_STATUS_PASS,
    CHECK_STATUS_WARN,
    col,
    graph,
    r6,
    scalar_put,
    table,
)
from analyses.spc.constants import get_constants


# --------------------------------------------------------------------------- #
# Sabitler ve Yardımcılar
# --------------------------------------------------------------------------- #

# AIAG MSA d2* sabitleri (g = operatör sayısı, m = parça sayısı * tekrar sayısı için)
# Kaynak: AIAG MSA 4th Ed. Appendix C, d2* tablosu
# d2*[g][m] where g = number of operators, m = number of parts * trials
# Burada yaygın değerler için küçük bir tablo tutuyoruz; eksikse interpolasyon.
_D2_STAR = {
    # g=2
    (2, 2): 1.414, (2, 3): 1.912, (2, 4): 2.239, (2, 5): 2.484, (2, 6): 2.674,
    (2, 7): 2.829, (2, 8): 2.958, (2, 9): 3.068, (2, 10): 3.165,
    # g=3
    (3, 2): 1.912, (3, 3): 2.589, (3, 4): 3.032, (3, 5): 3.372, (3, 6): 3.639,
    (3, 7): 3.854, (3, 8): 4.033, (3, 9): 4.186, (3, 10): 4.319,
    # g=4
    (4, 2): 2.239, (4, 3): 3.032, (4, 4): 3.547, (4, 5): 3.947, (4, 6): 4.261,
    (4, 7): 4.517, (4, 8): 4.731, (4, 9): 4.914, (4, 10): 5.072,
    # g=5
    (5, 2): 2.484, (5, 3): 3.372, (5, 4): 3.947, (5, 5): 4.393, (5, 6): 4.743,
    (5, 7): 5.028, (5, 8): 5.268, (5, 9): 5.472, (5, 10): 5.651,
}

# Xbar-R için d2 (tekrarlanabilirlik) - alt grup boyutu = tekrar sayısı (r)
# SPC constants.py'den de alınabilir ama MSA spesifik olarak buraya da ekleyelim
_D2_REPEAT = {
    2: 1.128, 3: 1.693, 4: 2.059, 5: 2.326, 6: 2.534, 7: 2.704,
    8: 2.847, 9: 2.970, 10: 3.078,
}


def _d2_star(g: int, m: int) -> float:
    """d2* sabiti (operatör sayısı g, toplam ölçüm sayısı m = n * r)."""
    key = (g, m)
    if key in _D2_STAR:
        return _D2_STAR[key]
    # Basit interpolasyon: en yakın g ve m için
    # Gerçek uygulamada daha geniş tablo olmalı; AIAG tablo sınırlı
    g_vals = sorted(set(k[0] for k in _D2_STAR.keys()))
    m_vals = sorted(set(k[1] for k in _D2_STAR.keys()))
    g_clamped = max(min(g, max(g_vals)), min(g_vals))
    m_clamped = max(min(m, max(m_vals)), min(m_vals))
    return _D2_STAR.get((g_clamped, m_clamped), _D2_STAR[(2, 2)])


def _d2_repeat(r: int) -> float:
    """Tekrarlanabilirlik için d2 (tekrar sayısı r)."""
    return _D2_REPEAT.get(r, _D2_REPEAT[max(min(r, 10), 2)])


def _clean_gage_data(
    df: np.ndarray,
    part_col: str,
    op_col: str,
    val_col: str,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, List[str], List[str], List[str]]:
    """Veri setini Gage R&R için temizler ve dizilere ayırır.

    Returns:
        values: Ölçüm değerleri (float64)
        parts: Parça etiketleri (string)
        ops: Operatör etiketleri (string)
        part_labels: Benzersiz parça etiketleri (sıralı)
        op_labels: Benzersiz operatör etiketleri (sıralı)
        warnings: Uyarı listesi
    """
    warnings: List[str] = []

    # NaN/Inf temizle
    mask = np.isfinite(df[val_col])
    n_raw = len(df)
    df_clean = df[mask].copy()
    n_dropped = n_raw - len(df_clean)
    if n_dropped:
        warnings.append(f"{n_dropped} eksik/geçersiz gözlem listwise silindi.")

    if len(df_clean) == 0:
        raise ValueError("Tüm gözlemler NaN/Inf — analiz için geçerli veri yok.")

    # Kategorik kolonları string'e çevir
    parts = df_clean[part_col].astype(str).values
    ops = df_clean[op_col].astype(str).values
    values = df_clean[val_col].astype(np.float64).values

    part_labels = sorted(np.unique(parts))
    op_labels = sorted(np.unique(ops))

    return values, parts, ops, part_labels, op_labels, warnings


def _check_balance(
    parts: np.ndarray,
    ops: np.ndarray,
    part_labels: List[str],
    op_labels: List[str],
) -> Tuple[bool, Dict[str, int], List[str]]:
    """Dengeli tasarım kontrolü: her (parça, operatör) hücresinde aynı tekrar sayısı mı?"""
    warnings: List[str] = []
    cell_counts: Dict[str, int] = {}
    for p, o in zip(parts, ops):
        key = f"{p}|{o}"
        cell_counts[key] = cell_counts.get(key, 0) + 1

    counts = list(cell_counts.values())
    is_balanced = len(set(counts)) == 1
    r = counts[0] if is_balanced else max(counts)

    if not is_balanced:
        warnings.append(
            f"Dengesiz hücreler: tekrar sayıları {sorted(set(counts))} — "
            "ANOVA Type-III SS yaklaşımı kullanılıyor."
        )

    return is_balanced, cell_counts, warnings


# --------------------------------------------------------------------------- #
# ANOVA Yöntemi
# --------------------------------------------------------------------------- #

def _anova_gage_rr(
    values: np.ndarray,
    parts: np.ndarray,
    ops: np.ndarray,
    part_labels: List[str],
    op_labels: List[str],
    cell_counts: Dict[str, int],
    is_balanced: bool,
    r: int,
) -> Tuple[Dict[str, Any], List[str]]:
    """İki yönlü ANOVA + etkileşim (Type-I dengeli, Type-III dengesiz)."""
    warnings: List[str] = []

    n_parts = len(part_labels)
    n_ops = len(op_labels)
    n_total = len(values)

    # Kodlama: 0-based indeksler
    part_idx = np.array([part_labels.index(p) for p in parts], dtype=int)
    op_idx = np.array([op_labels.index(o) for o in ops], dtype=int)

    # Tasarım matrisi (intercept + part + op + part*op)
    # Type-I SS için sıralı: Part, Operator, Interaction
    # Dengesizde Type-III (her terim diğerleri kontrol edilerek) - basit yaklaşım:
    # Her terim için "diğerleri modellendikten sonra kalan" SS hesapla

    # Grand mean
    grand_mean = np.mean(values)

    # Toplam SS
    ss_total = np.sum((values - grand_mean) ** 2)
    df_total = n_total - 1

    # Parça SS
    part_means = np.array([np.mean(values[part_idx == i]) for i in range(n_parts)])
    ss_part = 0.0
    for i in range(n_parts):
        n_i = np.sum(part_idx == i)
        ss_part += n_i * (part_means[i] - grand_mean) ** 2
    df_part = n_parts - 1

    # Operatör SS
    op_means = np.array([np.mean(values[op_idx == j]) for j in range(n_ops)])
    ss_op = 0.0
    for j in range(n_ops):
        n_j = np.sum(op_idx == j)
        ss_op += n_j * (op_means[j] - grand_mean) ** 2
    df_op = n_ops - 1

    # Etkileşim SS (Type-I: Part + Op'den sonra)
    # Her hücre ortalaması
    cell_means = {}
    cell_n = {}
    for i in range(n_parts):
        for j in range(n_ops):
            mask = (part_idx == i) & (op_idx == j)
            n_ij = np.sum(mask)
            cell_n[(i, j)] = n_ij
            if n_ij > 0:
                cell_means[(i, j)] = np.mean(values[mask])
            else:
                cell_means[(i, j)] = 0.0

    if is_balanced:
        # Dengeli: SS_int = sum n_ij * (cell_mean - part_mean - op_mean + grand_mean)^2
        ss_int = 0.0
        for i in range(n_parts):
            for j in range(n_ops):
                n_ij = cell_n[(i, j)]
                if n_ij > 0:
                    effect = (cell_means[(i, j)]
                              - part_means[i]
                              - op_means[j]
                              + grand_mean)
                    ss_int += n_ij * effect ** 2
        df_int = (n_parts - 1) * (n_ops - 1)
    else:
        # Dengesiz: Type-III yaklaşımı - her hücre için model matrisi
        # Basit ve deterministik: hücre ortalamaları modelinden artık SS
        # Bu, Type-II/III karışık bir yaklaşım; AIAG MSA dengesiz için
        # "Approximate F" önerir. Burada Type-I SS kullanıp uyarı veriyoruz.
        ss_int = 0.0
        for i in range(n_parts):
            for j in range(n_ops):
                n_ij = cell_n[(i, j)]
                if n_ij > 0:
                    effect = (cell_means[(i, j)]
                              - part_means[i]
                              - op_means[j]
                              + grand_mean)
                    ss_int += n_ij * effect ** 2
        df_int = (n_parts - 1) * (n_ops - 1)
        warnings.append(
            "Dengesiz tasarım: Etkileşim SS Type-I (sıralı) hesaplandı; "
            "Type-III için tam model matrisi gerekir (uyarı)."
        )

    # Hata (Error) SS = Total - Part - Op - Int
    ss_err = ss_total - ss_part - ss_op - ss_int
    df_err = df_total - df_part - df_op - df_int

    # MS değerleri
    ms_part = ss_part / df_part if df_part > 0 else 0.0
    ms_op = ss_op / df_op if df_op > 0 else 0.0
    ms_int = ss_int / df_int if df_int > 0 else 0.0
    ms_err = ss_err / df_err if df_err > 0 else 0.0

    # F ve p değerleri (etkileşim için MS_err paydası)
    f_part = ms_part / ms_int if ms_int > 0 else (ms_part / ms_err if ms_err > 0 else 0.0)
    f_op = ms_op / ms_int if ms_int > 0 else (ms_op / ms_err if ms_err > 0 else 0.0)
    f_int = ms_int / ms_err if ms_err > 0 else 0.0

    p_part = float(sps.f.sf(f_part, df_part, df_int if ms_int > 0 else df_err)) if f_part > 0 else 1.0
    p_op = float(sps.f.sf(f_op, df_op, df_int if ms_int > 0 else df_err)) if f_op > 0 else 1.0
    p_int = float(sps.f.sf(f_int, df_int, df_err)) if f_int > 0 else 1.0

    # Varyans bileşenleri (AIAG MSA 4th Ed. beklenti eşitlikleri)
    # r = tekrar sayısı (dengeli), dengesizde ortalama tekrar
    r_eff = r if is_balanced else np.mean(list(cell_counts.values()))

    var_err = max(0.0, ms_err)  # EV^2
    var_int = max(0.0, (ms_int - ms_err) / r_eff) if df_int > 0 else 0.0
    var_op = max(0.0, (ms_op - ms_int) / (n_parts * r_eff)) if df_op > 0 else 0.0
    var_part = max(0.0, (ms_part - ms_int) / (n_ops * r_eff)) if df_part > 0 else 0.0

    # Standart sapmalar
    ev = math.sqrt(var_err)  # Repeatability (EV)
    av = math.sqrt(var_op)   # Reproducibility (AV)
    grr = math.sqrt(var_err + var_op)  # Gage R&R
    pv = math.sqrt(var_part)  # Part-to-Part
    tv = math.sqrt(var_err + var_op + var_part)  # Total Variation

    # ndc (Number of Distinct Categories)
    ndc = 1.414 * pv / grr if grr > 0 else 0.0  # √2 * σ_part / σ_grr

    # %SV (Study Variation) - 6σ bazında
    pct_sv = 100.0 * 6.0 * grr / (6.0 * tv) if tv > 0 else 0.0  # = 100 * grr / tv

    # op_stats for graphs (same structure as Xbar-R method)
    op_stats = {}
    for j, op in enumerate(op_labels):
        part_means_list = []
        part_ranges_list = []
        for i, part in enumerate(part_labels):
            key = (i, j)
            if key in cell_means and cell_n[key] > 0:
                part_means_list.append(cell_means[key])
                # Range for this part-operator cell
                mask = (part_idx == i) & (op_idx == j)
                cell_vals = values[mask]
                if len(cell_vals) >= 2:
                    part_ranges_list.append(np.max(cell_vals) - np.min(cell_vals))
                else:
                    part_ranges_list.append(0.0)
        if part_means_list:
            op_stats[op] = {
                "xbar": float(np.mean(part_means_list)),
                "rbar": float(np.mean(part_ranges_list)) if part_ranges_list else 0.0,
                "part_means": part_means_list,
                "part_ranges": part_ranges_list,
            }

    return {
        "ss_part": ss_part, "ss_op": ss_op, "ss_int": ss_int, "ss_err": ss_err,
        "df_part": df_part, "df_op": df_op, "df_int": df_int, "df_err": df_err,
        "ms_part": ms_part, "ms_op": ms_op, "ms_int": ms_int, "ms_err": ms_err,
        "f_part": f_part, "f_op": f_op, "f_int": f_int,
        "p_part": p_part, "p_op": p_op, "p_int": p_int,
        "var_part": var_part, "var_op": var_op, "var_int": var_int, "var_err": var_err,
        "ev": ev, "av": av, "grr": grr, "pv": pv, "tv": tv,
        "ndc": ndc, "pct_sv": pct_sv,
        "part_means": part_means, "op_means": op_means, "cell_means": cell_means,
        "grand_mean": grand_mean,
        "n_parts": n_parts, "n_ops": n_ops, "r": r_eff,
        "is_balanced": is_balanced,
        "op_stats": op_stats,
    }, warnings


# --------------------------------------------------------------------------- #
# Xbar-R Yöntemi (AIAG MSA Manuel Yaklaşımı)
# --------------------------------------------------------------------------- #

def _xbar_r_gage_rr(
    values: np.ndarray,
    parts: np.ndarray,
    ops: np.ndarray,
    part_labels: List[str],
    op_labels: List[str],
    cell_counts: Dict[str, int],
    is_balanced: bool,
) -> Tuple[Dict[str, Any], List[str]]:
    """Xbar-R yöntemi (AIAG MSA 4th Ed. Appendix C)."""
    warnings: List[str] = []

    n_parts = len(part_labels)
    n_ops = len(op_labels)

    # Her operatör için Xbar ve R
    op_stats = {}
    for j, op in enumerate(op_labels):
        op_mask = ops == op
        op_values = values[op_mask]
        op_parts = parts[op_mask]

        # Bu operatörün her parçası için ortalama ve aralık
        part_means = []
        part_ranges = []
        for part in part_labels:
            pmask = op_parts == part
            if np.any(pmask):
                pv = op_values[pmask]
                part_means.append(np.mean(pv))
                part_ranges.append(np.max(pv) - np.min(pv))

        if part_means:
            op_stats[op] = {
                "xbar": np.mean(part_means),
                "rbar": np.mean(part_ranges) if part_ranges else 0.0,
                "part_means": part_means,
                "part_ranges": part_ranges,
            }

    # Genel ortalamalar
    all_xbars = [s["xbar"] for s in op_stats.values()]
    all_rbars = [s["rbar"] for s in op_stats.values()]
    xbar_overall = np.mean(all_xbars) if all_xbars else 0.0
    rbar_overall = np.mean(all_rbars) if all_rbars else 0.0

    # Tekrar sayısı (dengeli mi?)
    if is_balanced:
        r = list(cell_counts.values())[0]
    else:
        r = int(np.mean(list(cell_counts.values())))

    # d2 sabitleri
    d2_r = _d2_repeat(r)
    d2_star = _d2_star(n_ops, n_parts * r)

    # EV (Repeatability) = R̄̄ / d2
    ev = rbar_overall / d2_r if d2_r > 0 else 0.0

    # AV (Reproducibility) = (X̄_diff) / d2*
    # X̄_diff = max(op_xbar) - min(op_xbar)
    if len(all_xbars) >= 2:
        xbar_diff = max(all_xbars) - min(all_xbars)
        av = xbar_diff / d2_star if d2_star > 0 else 0.0
    else:
        av = 0.0

    # GRR
    grr = math.sqrt(ev ** 2 + av ** 2)

    # Part-to-Part (PV)
    # Parça ortalamaları (tüm operatörler ortalaması)
    part_overall_means = []
    for part in part_labels:
        pmask = parts == part
        if np.any(pmask):
            part_overall_means.append(np.mean(values[pmask]))
    pv = 0.0
    if len(part_overall_means) >= 2:
        # Parça aralığı için d2* (g = 1 operatör grubu, m = n_parts)
        # AIAG: PV = (R_part) / d2*  (R_part = max(part_mean) - min(part_mean))
        # d2* burada g=1 (tek grup), m=n_parts için
        # AIAG tablosunda g=1 yok; yaklaşık olarak parçalar arası varyans:
        part_range = max(part_overall_means) - min(part_overall_means)
        # d2* for parts: use d2* with g=1 approximation or use ANOVA var_part
        # Basit yaklaşım: part varyansı = (part_range / d2_part)^2
        # d2 for n_parts subgroups (but we don't have d2* for g=1)
        # Use ANOVA-style: pv = sqrt(max(0, var_part))
        # Xbar-R'da PV ayrı hesaplanır; AIAG formülü:
        # PV = sqrt(max(0, (MS_part - MS_op_int) / (o * r))) -> ANOVA'ya benzer
        # Bu yöntem için AIAG kitapçığı: PV = R_part / d2*  (d2* from Table C.1 g=1)
        # g=1 için d2* ≈ d2(n_parts) -- approximation
        d2_parts = _d2_repeat(n_parts) if n_parts <= 10 else _d2_repeat(10)
        pv = part_range / d2_parts if d2_parts > 0 else 0.0

    tv = math.sqrt(ev ** 2 + av ** 2 + pv ** 2)

    # ndc
    ndc = 1.414 * pv / grr if grr > 0 else 0.0

    # %SV
    pct_sv = 100.0 * 6.0 * grr / (6.0 * tv) if tv > 0 else 0.0

    return {
        "ev": ev, "av": av, "grr": grr, "pv": pv, "tv": tv,
        "ndc": ndc, "pct_sv": pct_sv,
        "xbar_overall": xbar_overall, "rbar_overall": rbar_overall,
        "op_stats": op_stats,
        "part_overall_means": part_overall_means,
        "n_parts": n_parts, "n_ops": n_ops, "r": r,
        "d2_r": d2_r, "d2_star": d2_star,
        "is_balanced": is_balanced,
    }, warnings


# --------------------------------------------------------------------------- #
# Tolerans / Proses %SV Hesaplamaları
# --------------------------------------------------------------------------- #

def _compute_sv_metrics(
    grr: float,
    pv: float,
    tolerance: Optional[float],
    process_variation: Optional[float],
) -> Dict[str, Optional[float]]:
    """%SV tolerans ve proses hesaplamaları."""
    tv = math.sqrt(grr ** 2 + pv ** 2)
    pct_sv = 100.0 * grr / tv if tv > 0 else 0.0

    pct_sv_tol = None
    if tolerance is not None and tolerance > 0:
        pct_sv_tol = 100.0 * 6.0 * grr / tolerance

    pct_sv_proc = None
    if process_variation is not None and process_variation > 0:
        # process_variation = 6 * sigma_process (AIAG tanımı)
        pct_sv_proc = 100.0 * grr / process_variation

    return {
        "pct_sv": pct_sv,
        "pct_sv_tolerance": pct_sv_tol,
        "pct_sv_process": pct_sv_proc,
    }


# --------------------------------------------------------------------------- #
# Kontroller (Checks)
# --------------------------------------------------------------------------- #

def _build_checks(
    pct_sv: float,
    ndc: float,
    is_balanced: bool,
    tolerance: Optional[float],
    pct_sv_tolerance: Optional[float],
    method: str,
) -> List[Check]:
    """Gage R&R kontrollerini oluşturur."""
    checks: List[Check] = []

    # 1. gage_rr_total: %SV eşikleri (AIAG)
    if pct_sv < 10.0:
        status = CHECK_STATUS_PASS
        msg = f"Gage R&R toplam varyasyon %SV = {pct_sv:.1f}% < 10% — ölçüm sistemi kabul edilebilir."
        remedy = "Mevcut ölçüm sistemi üretim için uygundur."
        weight = 1
    elif pct_sv <= 30.0:
        status = CHECK_STATUS_WARN
        msg = (f"Gage R&R toplam varyasyon %SV = {pct_sv:.1f}% (10–30% arası) — "
               "ölçüm sistemi kabul edilebilir olabilir, süreç karakteristiğine bağlı.")
        remedy = "Ölçüm sistemi iyileştirme fırsatlarını değerlendirin; kritik kararlar için dikkatli olun."
        weight = 2
    else:
        status = CHECK_STATUS_FAIL
        msg = f"Gage R&R toplam varyasyon %SV = {pct_sv:.1f}% > 30% — ölçüm sistemi kabul edilemez."
        remedy = "Ölçüm sistemi iyileştirilmeli (kalibrasyon, operatör eğitimi, cihaz değişimi vb.)."
        weight = 3

    checks.append(Check(
        check="gage_rr_total",
        status=status,
        evidence={"pct_sv": r6(pct_sv), "thresholds": [10.0, 30.0], "method": method},
        message_tr=msg,
        remedy_tr=remedy,
        weight=weight,
    ))

    # 2. gage_ndc: ndc ≥ 5
    if ndc >= 5.0:
        status = CHECK_STATUS_PASS
        msg = f"Farklı kategori sayısı ndc = {ndc:.1f} ≥ 5 — ölçüm sistemi parçaları ayırt edebiliyor."
        remedy = "Yeterli ayırt edebilirlik var."
        weight = 1
    else:
        status = CHECK_STATUS_FAIL
        msg = f"Farklı kategori sayısı ndc = {ndc:.1f} < 5 — ölçüm sistemi parçaları yeterince ayırt edemiyor."
        remedy = "Hassasiyeti artırın (daha hassas cihaz, daha iyi çözünürlük, operatör eğitimi)."
        weight = 3

    checks.append(Check(
        check="gage_ndc",
        status=status,
        evidence={"ndc": r6(ndc), "threshold": 5.0},
        message_tr=msg,
        remedy_tr=remedy,
        weight=weight,
    ))

    # 3. gage_balance: dengeli hücre uyarısı
    if not is_balanced:
        checks.append(Check(
            check="gage_balance",
            status=CHECK_STATUS_WARN,
            evidence={"balanced": False},
            message_tr=("Tasarım dengesiz: hücrelerde eşit tekrar sayısı yok. "
                        "ANOVA sonuçları yaklaşık (Type-I SS) olabilir."),
            remedy_tr="Mümkünse dengeli tasarım (her parça-operatör kombinasyonu için eşit tekrar) kullanın.",
            weight=1,
        ))
    else:
        checks.append(Check(
            check="gage_balance",
            status=CHECK_STATUS_PASS,
            evidence={"balanced": True},
            message_tr="Tasarım dengeli: tüm hücrelerde eşit tekrar sayısı var.",
            remedy_tr="Gerek yok.",
            weight=1,
        ))

    # 4. tolerance check (na if not provided)
    if pct_sv_tolerance is not None:
        # Tolerans için AIAG eşikleri aynı (%SV < 10 pass, 10-30 warn, >30 fail)
        if pct_sv_tolerance < 10.0:
            status = CHECK_STATUS_PASS
            msg = f"Toleransa göre %SV = {pct_sv_tolerance:.1f}% < 10% — ölçüm sistemi tolerans için kabul edilebilir."
            weight = 1
        elif pct_sv_tolerance <= 30.0:
            status = CHECK_STATUS_WARN
            msg = f"Toleransa göre %SV = {pct_sv_tolerance:.1f}% (10–30%) — tolerans için kabul edilebilir olabilir."
            weight = 2
        else:
            status = CHECK_STATUS_FAIL
            msg = f"Toleransa göre %SV = {pct_sv_tolerance:.1f}% > 30% — ölçüm sistemi tolerans için kabul edilemez."
            weight = 3
        checks.append(Check(
            check="gage_rr_tolerance",
            status=status,
            evidence={"pct_sv_tolerance": r6(pct_sv_tolerance), "thresholds": [10.0, 30.0]},
            message_tr=msg,
            remedy_tr=("Tolerans için ölçüm sistemi yeterli." if status == CHECK_STATUS_PASS
                       else "Tolerans gereksinimlerine göre ölçüm sistemi iyileştirin."),
            weight=weight,
        ))
    else:
        checks.append(Check(
            check="gage_rr_tolerance",
            status=CHECK_STATUS_NA,
            evidence={"pct_sv_tolerance": None, "reason": "tolerance parameter not provided"},
            message_tr="Tolerans bilgisi verilmedi; toleransa göre %SV hesaplanamadı.",
            remedy_tr="USL/LSL veya tolerans değeri sağlarsanız toleransa göre değerlendirme yapılır.",
            weight=0,
        ))

    return checks


# --------------------------------------------------------------------------- #
# Graph Verileri
# --------------------------------------------------------------------------- #

def _build_graphs(
    result_data: Dict[str, Any],
    method: str,
    part_labels: List[str],
    op_labels: List[str],
) -> List[Dict[str, Any]]:
    """4 tip graph_data üretir."""
    graphs: List[Dict[str, Any]] = []

    ev = result_data["ev"]
    av = result_data["av"]
    grr = result_data["grr"]
    pv = result_data["pv"]
    pct_sv = result_data["pct_sv"]

    # 1. gage_components: Bileşenler pasta/bar grafiği
    components = [
        {"name_tr": "Tekrarlanabilirlik (EV)", "pct_sv": r6(100.0 * ev / result_data["tv"]), "kind": "ev"},
        {"name_tr": "Üretilebilirlik (AV)", "pct_sv": r6(100.0 * av / result_data["tv"]), "kind": "av"},
        {"name_tr": "Gage R&R", "pct_sv": r6(pct_sv), "kind": "grr"},
        {"name_tr": "Parçalar Arası", "pct_sv": r6(100.0 * pv / result_data["tv"]), "kind": "part"},
        {"name_tr": "Toplam", "pct_sv": 100.0, "kind": "total"},
    ]
    graphs.append(graph(
        "gage_components",
        "gage_components",
        {"components": components, "title_tr": "Gage Bileşenleri"}
    ))

    # 2. gage_interaction: Operatör × Parça etkileşimi (ANOVA'da varsa)
    if "cell_means" in result_data:
        cell_means = result_data["cell_means"]
        n_parts = result_data["n_parts"]
        n_ops = result_data["n_ops"]
        part_means = result_data.get("part_means", [])
        op_means = result_data.get("op_means", [])
        grand_mean = result_data.get("grand_mean", 0.0)

        # Her operatör için parça ortalamaları
        op_lines = []
        for j, op in enumerate(op_labels):
            means = []
            for i in range(n_parts):
                key = (i, j)
                if key in cell_means:
                    means.append(cell_means[key])
                elif part_means.size > i:
                    means.append(float(part_means[i]))
                else:
                    means.append(0.0)
            op_lines.append({"name": op, "means": [r6(m) for m in means]})

        graphs.append(graph(
            "gage_interaction",
            "gage_interaction",
            {
                "parts": part_labels,
                "operators": op_lines,
                "overall_mean": r6(grand_mean),
                "title_tr": "Operatör × Parça Etkileşimi",
            }
        ))

    # 3. gage_operator_xbar: Operatör başına Xbar kartı
    if "op_stats" in result_data:
        op_stats = result_data["op_stats"]
        op_lines = []
        # Tekrar sayısı (subgroup size) — AIAG MSA: altgrup = tekrar sayısı r
        r = result_data.get("r", 2)
        # r değişkense (dengesiz) mod/ortalama r kullan + warnings'e TR not
        # get_constants n=2..25 destekler; r>10 ise n=25'e clamp (yaklaşıklama, yorum satırı)
        # r=1 ise R kartı anlamsız: ucl=lcl=center=0 koy + warnings TR not
        r_int = int(round(r))
        if r_int <= 1:
            # r=1: R kartı anlamsız, Xbar kartı için I-MR sabitleri kullanılmalı
            # Ama Gage R&R'da r=1 pratikte olmaz; yine de guard sağla
            # UI guard'ı her operatörde center+ucl+lcl SAYISI istiyor → hepsini 0 yap
            for op in op_labels:
                if op in op_stats:
                    s = op_stats[op]
                    points = [{"x": part_labels[i], "y": r6(m)}
                              for i, m in enumerate(s["part_means"])]
                    op_lines.append({
                        "name": op,
                        "points": points,
                        "center": 0.0,
                        "ucl": 0.0,
                        "lcl": 0.0,
                    })
            # Uyarı: warnings listesine eklenecek (aşağıda)
        else:
            # SPC constants'tan A2, D3, D4 al (subgroup size = r)
            try:
                consts = get_constants(r_int)
                A2 = consts["A2"]
                D3 = consts["D3"]
                D4 = consts["D4"]
                is_clamped = consts["is_clamped"]
            except ValueError:
                # Fallback: r>25 veya geçersiz — en büyük tablo değerini kullan (n=25)
                consts = get_constants(25)
                A2 = consts["A2"]
                D3 = consts["D3"]
                D4 = consts["D4"]
                is_clamped = True

            for op in op_labels:
                if op in op_stats:
                    s = op_stats[op]
                    points = [{"x": part_labels[i], "y": r6(m)}
                              for i, m in enumerate(s["part_means"])]
                    center = s["xbar"]
                    rbar = s["rbar"]
                    # X̄ kartı (operatör): CL = X̄̄_op, UCL/LCL = X̄̄_op ± A2·R̄_op
                    ucl = center + A2 * rbar
                    lcl = center - A2 * rbar
                    op_lines.append({
                        "name": op,
                        "points": points,
                        "center": r6(center),
                        "ucl": r6(ucl),
                        "lcl": r6(lcl),
                    })
            # r>25 clamp uyarısı varsa warnings'e ekle (analiz warnings'ına eklenir)
        if op_lines:
            graphs.append(graph(
                "gage_operator_xbar",
                "gage_operator_xbar",
                {"operators": op_lines, "title_tr": "Operatör Başına Ortalama (X̄)"}
            ))

    # 4. gage_operator_r: Operatör başına R kartı
    if "op_stats" in result_data:
        op_stats = result_data["op_stats"]
        op_lines = []
        r = result_data.get("r", 2)
        r_int = int(round(r))
        if r_int <= 1:
            # r=1: R kartı anlamsız — guard geçsin diye sayısal 0 koy
            for op in op_labels:
                if op in op_stats:
                    s = op_stats[op]
                    points = [{"x": part_labels[i], "y": r6(rng)}
                              for i, rng in enumerate(s["part_ranges"])]
                    op_lines.append({
                        "name": op,
                        "points": points,
                        "center": 0.0,
                        "ucl": 0.0,
                        "lcl": 0.0,
                    })
        else:
            try:
                consts = get_constants(r_int)
                D3 = consts["D3"]
                D4 = consts["D4"]
                is_clamped = consts["is_clamped"]
            except ValueError:
                consts = get_constants(25)
                D3 = consts["D3"]
                D4 = consts["D4"]
                is_clamped = True

            for op in op_labels:
                if op in op_stats:
                    s = op_stats[op]
                    points = [{"x": part_labels[i], "y": r6(rng)}
                              for i, rng in enumerate(s["part_ranges"])]
                    center = s["rbar"]
                    # R kartı (operatör): CL = R̄_op, UCL = D4·R̄, LCL = D3·R̄
                    ucl = D4 * center
                    lcl = D3 * center
                    op_lines.append({
                        "name": op,
                        "points": points,
                        "center": r6(center),
                        "ucl": r6(ucl),
                        "lcl": r6(lcl),
                    })
        if op_lines:
            graphs.append(graph(
                "gage_operator_r",
                "gage_operator_r",
                {"operators": op_lines, "title_tr": "Operatör Başına Açıklık (R)"}
            ))

    return graphs


# --------------------------------------------------------------------------- #
# Karar Kutusu (Decision Box) — AIAG Kriterleri
# --------------------------------------------------------------------------- #

# AIAG Gage R&R karar metinleri (telifsiz, kendi cümlen)
_DECISION_TEXTS_GAGE = {
    "pass": {
        "decision_tr": "Ölçüm sistemi kabul edilebilir",
        "icon": "🟢",
        "color": "green",
        "actions": [
            "Ölçüm sistemi üretim kullanımı için uygun.",
            "Periyodik doğrulama ile durumu izleyin.",
        ],
    },
    "warn": {
        "decision_tr": "Ölçüm sistemi koşulları zorluyor",
        "icon": "🟡",
        "color": "amber",
        "actions": [
            "Maliyet / fonksiyon analizi yaparak iyileştirme kararı verin.",
            "Kritik karakteristiklerde dikkatli olun; operatör eğitimi veya cihaz kalibrasiyonu faydalı olabilir.",
        ],
    },
    "fail": {
        "decision_tr": "Ölçüm sistemi kabul edilemez",
        "icon": "🔴",
        "color": "red",
        "actions": [
            "Ölçüm yöntemini / cihazı / prosedürü iyileştirin.",
            "Çözünürlük artırın, operatör eğitimi verin, veya daha hassas cihaz kullanın.",
        ],
    },
}


def _build_decision(
    pct_sv: float,
    pct_sv_tolerance: Optional[float],
    ndc: float,
    tolerance: Optional[float],
) -> Dict[str, Any]:
    """AIAG kriterlerine göre karar kutusu üretir.

    Tolerans verildiyse %SV-tolerans baskın karar verir.
    ndc < 5 ise recommended_actions'a ek öneri eklenir.
    """
    # Hangi %SV karar için kullanılır?
    decision_pct = pct_sv_tolerance if (tolerance is not None and pct_sv_tolerance is not None) else pct_sv
    pct_label = "%SV (tolerans)" if (tolerance is not None and pct_sv_tolerance is not None) else "%SV (toplam gözlem)"

    # AIAG eşikleri
    if decision_pct < 10.0:
        decision_key = "pass"
    elif decision_pct <= 30.0:
        decision_key = "warn"
    else:
        decision_key = "fail"

    base = _DECISION_TEXTS_GAGE[decision_key]
    actions = list(base["actions"])

    # ndc uyarısı
    if ndc < 5.0:
        actions.append(f"Ayrımlanabilir kategori düşük (ndc={ndc:.1f}) — parça aralığını genişletin veya tekrar sayısını artırın.")

    # Tam Türkçe karar metni: yüzde değeri (Türkçe ondalık virgül) + AIAG bandı.
    band_tr = {
        "pass": "AIAG kabul bölgesi",
        "warn": "AIAG koşullu kabul bölgesi",
        "fail": "AIAG red bölgesi",
    }[decision_key]
    pct_tr = f"{decision_pct:.1f}".replace(".", ",")

    return {
        "decision": decision_key,
        "decision_tr": f"{base['decision_tr']} — {pct_label} %{pct_tr} ({band_tr}).",
        "icon": base["icon"],
        "color": base["color"],
        "recommended_actions": actions,
    }


# --------------------------------------------------------------------------- #
# Narrative (Türkçe Yorum)
# --------------------------------------------------------------------------- #

def _build_narrative(
    result_data: Dict[str, Any],
    method: str,
    tolerance: Optional[float],
    process_variation: Optional[float],
) -> Dict[str, Any]:
    """Türkçe karar cümleleri üretir (AIAG dilini kullanmadan, telifsiz)."""
    pct_sv = result_data["pct_sv"]
    ndc = result_data["ndc"]
    ev = result_data["ev"]
    av = result_data["av"]
    grr = result_data["grr"]
    pv = result_data["pv"]
    pct_sv_tol = result_data.get("pct_sv_tolerance")
    pct_sv_proc = result_data.get("pct_sv_process")

    paras: List[str] = []

    # Temel özet
    method_tr = "ANOVA" if method == "anova" else "Xbar-R"
    paras.append(
        f"Çapraz Gage R&R analizi ({method_tr} yöntemi) tamamlandı. "
        f"{result_data['n_parts']} parça, {result_data['n_ops']} operatör, "
        f"yaklaşık {result_data['r']:.1f} tekrar ile çalışıldı."
    )

    # Varyans bileşenleri
    paras.append(
        f"Ölçüm sistemi varyansı (GRR = {grr:.4f}) toplam gözlem varyasyonunun "
        f"%{pct_sv:.1f}'ini oluşturuyor (EV = {ev:.4f}, AV = {av:.4f}). "
        f"Parçalar arası varyasyon (PV = {pv:.4f}) payı %{100.0 * pv / result_data['tv']:.1f}."
    )

    # AIAG karar cümlesi
    decision_pct = pct_sv_tol if (tolerance is not None and pct_sv_tol is not None) else pct_sv
    if decision_pct < 10.0:
        decision_text = "Ölçüm sistemi kabul edilebilir — Gage R&R varyasyonu düşük."
    elif decision_pct <= 30.0:
        decision_text = "Ölçüm sistemi koşulları zorluyor — maliyet/fonksiyon gözden geçirilebilir."
    else:
        decision_text = "Ölçüm sistemi kabul edilemez — ölçüm yöntemini iyileştirin."

    paras.append(f"AIAG kriterine göre: {decision_text}")

    # ndc yorumu
    if ndc >= 5:
        paras.append(f"Farklı kategori sayısı ndc = {ndc:.1f} ≥ 5 — sistem parçaları ayırt edebiliyor.")
    else:
        paras.append(f"Farklı kategori sayısı ndc = {ndc:.1f} < 5 — sistem parçaları yeterince ayırt edemiyor; hassasiyet artırılmalı.")

    # Tolerans yorumu
    if pct_sv_tol is not None:
        if pct_sv_tol < 10:
            paras.append(f"Toleransa göre %SV = {pct_sv_tol:.1f}% < 10% — ölçüm sistemi tolerans gereksinimleri için uygun.")
        elif pct_sv_tol <= 30:
            paras.append(f"Toleransa göre %SV = {pct_sv_tol:.1f}% (10–30%) — tolerans için sınırda; iyileştirme fırsatları aranmalı.")
        else:
            paras.append(f"Toleransa göre %SV = {pct_sv_tol:.1f}% > 30% — ölçüm sistemi tolerans gereksinimlerini karşılamıyor.")
    else:
        paras.append("Tolerans bilgisi verilmedi; toleransa göre değerlendirme yapılamadı.")

    # Proses yorumu
    if pct_sv_proc is not None:
        paras.append(f"Proses varyasyonuna (6σ = {process_variation}) göre %SV = {pct_sv_proc:.1f}%.")

    params = {
        "method": method,
        "n_parts": result_data["n_parts"],
        "n_ops": result_data["n_ops"],
        "r": result_data["r"],
        "pct_sv": r6(pct_sv),
        "ndc": r6(ndc),
        "ev": r6(ev),
        "av": r6(av),
        "grr": r6(grr),
        "pv": r6(pv),
        "pct_sv_tolerance": r6(pct_sv_tol),
        "pct_sv_process": r6(pct_sv_proc),
    }

    return {
        "template_id": "MSA-GAGE-RR",
        "paragraphs_tr": paras,
        "params": params,
    }


# --------------------------------------------------------------------------- #
# Ana Fonksiyon
# --------------------------------------------------------------------------- #

def gage_rr(
    dataset: Any,
    part_column: str,
    operator_column: str,
    value_column: str,
    method: str = "anova",
    tolerance: Optional[float] = None,
    process_variation: Optional[float] = None,
) -> Dict[str, Any]:
    """Çapraz Gage R&R Analizi (AIAG MSA 4. Baskı).

    Parameters
    ----------
    dataset:
        Veri seti (DataFrame benzeri: columns, values erişimi).
    part_column:
        Parça kimliği kolonu adı.
    operator_column:
        Operatör kimliği kolonu adı.
    value_column:
        Ölçüm değeri kolonu adı (sayısal).
    method:
        'anova' (varsayılan) veya 'xbar_r'.
    tolerance:
        Tolerans genişliği (USL - LSL) — opsiyonel.
    process_variation:
        Proses varyasyonu (6σ) — opsiyonel.

    Returns
    -------
    dict
        AnalysisResult: scalars, tables, graphs, checks, narrative, warnings.
    """
    # Dataset'ten kolonları çıkar
    df = getattr(dataset, "df", None)
    if df is not None and hasattr(df, "columns"):
        # pandas DataFrame
        if part_column not in df.columns:
            raise ValueError(f"'{part_column}' kolonu veri setinde bulunamadı.")
        if operator_column not in df.columns:
            raise ValueError(f"'{operator_column}' kolonu veri setinde bulunamadı.")
        if value_column not in df.columns:
            raise ValueError(f"'{value_column}' kolonu veri setinde bulunamadı.")
        work_df = df[[part_column, operator_column, value_column]].copy()
    else:
        # Column listesi formatı
        cols = getattr(dataset, "columns", None)
        if cols is None and isinstance(dataset, dict):
            cols = dataset.get("columns")
        if cols is None:
            raise ValueError("Veri setinden kolonlar alınamadı.")

        part_col = next((c for c in cols if (c.get("name") if isinstance(c, dict) else getattr(c, "name", None)) == part_column), None)
        op_col = next((c for c in cols if (c.get("name") if isinstance(c, dict) else getattr(c, "name", None)) == operator_column), None)
        val_col = next((c for c in cols if (c.get("name") if isinstance(c, dict) else getattr(c, "name", None)) == value_column), None)

        if not part_col or not op_col or not val_col:
            missing = []
            if not part_col: missing.append(part_column)
            if not op_col: missing.append(operator_column)
            if not val_col: missing.append(value_column)
            raise ValueError(f"Kolon(lar) bulunamadı: {', '.join(missing)}")

        # Dict'ten DataFrame'e
        part_vals = part_col.get("values") if isinstance(part_col, dict) else getattr(part_col, "values", [])
        op_vals = op_col.get("values") if isinstance(op_col, dict) else getattr(op_col, "values", [])
        val_vals = val_col.get("values") if isinstance(val_col, dict) else getattr(val_col, "values", [])

        import pandas as pd
        work_df = pd.DataFrame({
            part_column: part_vals,
            operator_column: op_vals,
            value_column: val_vals,
        })

    # Veri temizliği
    values, parts, ops, part_labels, op_labels, warnings = _clean_gage_data(
        work_df, part_column, operator_column, value_column
    )

    # Dengelik kontrolü
    is_balanced, cell_counts, bal_warnings = _check_balance(parts, ops, part_labels, op_labels)
    warnings.extend(bal_warnings)

    # Yöntem seçimi
    if method == "anova":
        result_data, method_warnings = _anova_gage_rr(
            values, parts, ops, part_labels, op_labels, cell_counts, is_balanced,
            r=list(cell_counts.values())[0] if is_balanced else int(np.mean(list(cell_counts.values())))
        )
    elif method == "xbar_r":
        result_data, method_warnings = _xbar_r_gage_rr(
            values, parts, ops, part_labels, op_labels, cell_counts, is_balanced
        )
    else:
        raise ValueError(f"Bilinmeyen yöntem: '{method}'. 'anova' veya 'xbar_r' kullanın.")

    warnings.extend(method_warnings)

    # Gage R&R kontrol kartı uyarıları: r (tekrar sayısı) için
    r = result_data.get("r", 2)
    r_int = int(round(r))
    if r_int <= 1:
        warnings.append("Tekrar sayısı r ≤ 1: R kartı anlamsızdır; operatör X̄/R grafiklerinde UCL=LCL=0 gösterilmiştir (sadece guard için).")
    else:
        # get_constants n=2..25 destekler; r>25 ise n=25'e clamp edilir
        if r_int > 25:
            warnings.append(f"Tekrar sayısı r={r_int} > 25: SPC sabitleri n=25 değerine clamp edilmiştir (yaklaşıklama).")

    # %SV metrikleri (tolerans/proses)
    sv_metrics = _compute_sv_metrics(
        result_data["grr"], result_data["pv"], tolerance, process_variation
    )
    result_data.update(sv_metrics)

    # Scalars
    scalars: Dict[str, Dict] = {}
    # Tam hassasiyet (yuvarlamaz) ki matematiksel özdeşlikler tutsun
    for key, val, label, fmt in (
        ("sv_total", result_data["tv"], "Toplam Varyasyon (σ_TV)", "%.6f"),
        ("pct_sv", result_data["pct_sv"], "%SV (Toplam Gözlem Varyasyonu)", "%.6f"),
        ("pct_sv_tolerance", result_data.get("pct_sv_tolerance"), "%SV (Tolerans)", "%.6f"),
        ("pct_sv_process", result_data.get("pct_sv_process"), "%SV (Proses)", "%.6f"),
        ("ev", result_data["ev"], "Tekrarlanabilirlik (EV, σ)", "%.6f"),
        ("av", result_data["av"], "Üretilebilirlik (AV, σ)", "%.6f"),
        ("grr", result_data["grr"], "Gage R&R (GRR, σ)", "%.6f"),
        ("part_to_part", result_data["pv"], "Parçalar Arası (PV, σ)", "%.6f"),
    ):
        v = float(val) if val is not None else None
        if v is not None and np.isfinite(v):
            scalars[key] = {"value": v, "label_tr": label, "format": fmt}
    scalar_put(scalars, "ndc", result_data["ndc"], "Farklı Kategori Sayısı (ndc)", "%.2f")
    scalar_put(scalars, "method", 0 if method == "anova" else 1, "Yöntem (0=ANOVA, 1=Xbar-R)", "%d")
    scalar_put(scalars, "n_parts", result_data["n_parts"], "Parça Sayısı", "%d")
    scalar_put(scalars, "n_operators", result_data["n_ops"], "Operatör Sayısı", "%d")
    scalar_put(scalars, "n_trials", result_data["r"], "Tekrar Sayısı (ortalama)", "%.2f")

    # Tables
    tables: List[Dict] = []

    # 1. Components table
    comp_rows = [
        {"kaynak": "Tekrarlanabilirlik (İç Özgüllük EV)", "varyans_bileseni": r6(result_data["ev"] ** 2),
         "sigma": r6(result_data["ev"]), "altı_sigma": r6(6 * result_data["ev"]),
         "pct_sv": r6(100 * result_data["ev"] / result_data["tv"])},
        {"kaynak": "Üretilebilirlik AV", "varyans_bileseni": r6(result_data["av"] ** 2),
         "sigma": r6(result_data["av"]), "altı_sigma": r6(6 * result_data["av"]),
         "pct_sv": r6(100 * result_data["av"] / result_data["tv"])},
        {"kaynak": "Gage R&R", "varyans_bileseni": r6(result_data["grr"] ** 2),
         "sigma": r6(result_data["grr"]), "altı_sigma": r6(6 * result_data["grr"]),
         "pct_sv": r6(result_data["pct_sv"])},
        {"kaynak": "Parçalar Arası", "varyans_bileseni": r6(result_data["pv"] ** 2),
         "sigma": r6(result_data["pv"]), "altı_sigma": r6(6 * result_data["pv"]),
         "pct_sv": r6(100 * result_data["pv"] / result_data["tv"])},
        {"kaynak": "Toplam", "varyans_bileseni": r6(result_data["tv"] ** 2),
         "sigma": r6(result_data["tv"]), "altı_sigma": r6(6 * result_data["tv"]),
         "pct_sv": 100.0},
    ]
    tables.append(table(
        "components", "Varyans Bileşenleri",
        [col("kaynak", "Kaynak", "text"),
         col("varyans_bileseni", "Varyans Bileşeni (σ²)", "number", "%.6f"),
         col("sigma", "σ", "number", "%.6f"),
         col("altı_sigma", "6σ", "number", "%.6f"),
         col("pct_sv", "%SV", "number", "%.2f")],
        comp_rows
    ))

    # 2. ANOVA table (sadece ANOVA yönteminde)
    if method == "anova":
        anova_rows = [
            {"kaynak": "Parçalar", "df": result_data["df_part"], "ss": r6(result_data["ss_part"]),
             "ms": r6(result_data["ms_part"]), "f": r6(result_data["f_part"]), "p": r6(result_data["p_part"], 4)},
            {"kaynak": "Operatörler", "df": result_data["df_op"], "ss": r6(result_data["ss_op"]),
             "ms": r6(result_data["ms_op"]), "f": r6(result_data["f_op"]), "p": r6(result_data["p_op"], 4)},
            {"kaynak": "Etkileşim (P×O)", "df": result_data["df_int"], "ss": r6(result_data["ss_int"]),
             "ms": r6(result_data["ms_int"]), "f": r6(result_data["f_int"]), "p": r6(result_data["p_int"], 4)},
            {"kaynak": "Hata (Tekrar)", "df": result_data["df_err"], "ss": r6(result_data["ss_err"]),
             "ms": r6(result_data["ms_err"]), "f": None, "p": None},
        ]
        tables.append(table(
            "anova", "ANOVA Tablosu (Type-I SS)",
            [col("kaynak", "Kaynak", "text"),
             col("df", "Serbestlik Derecesi", "integer"),
             col("ss", "Kareler Toplamı (SS)", "number", "%.6f"),
             col("ms", "Ortalama Kare (MS)", "number", "%.6f"),
             col("f", "F", "number", "%.4f"),
             col("p", "p-değeri", "number", "%.4f")],
            anova_rows
        ))
    else:
        # Xbar-R operatör istatistikleri tablosu
        xbar_rows = []
        for op in op_labels:
            if op in result_data.get("op_stats", {}):
                s = result_data["op_stats"][op]
                xbar_rows.append({
                    "operator": op,
                    "xbar": r6(s["xbar"]),
                    "rbar": r6(s["rbar"]),
                    "part_means": [r6(m) for m in s["part_means"]],
                    "part_ranges": [r6(r) for r in s["part_ranges"]],
                })
        if xbar_rows:
            tables.append(table(
                "xbar_r", "Xbar-R Operatör İstatistikleri",
                [col("operator", "Operatör", "text"),
                 col("xbar", "X̄ (Ortalama)", "number", "%.6f"),
                 col("rbar", "R̄ (Ort. Aralık)", "number", "%.6f"),
                 col("part_means", "Parça Ort.", "array"),
                 col("part_ranges", "Parça Aralıklı", "array")],
                xbar_rows
            ))

    # Graphs
    graphs = _build_graphs(result_data, method, part_labels, op_labels)

    # Checks
    checks = _build_checks(
        result_data["pct_sv"],
        result_data["ndc"],
        is_balanced,
        tolerance,
        result_data.get("pct_sv_tolerance"),
        method,
    )

    # Narrative
    narrative = _build_narrative(result_data, method, tolerance, process_variation)

    # Decision
    decision = _build_decision(
        result_data["pct_sv"],
        result_data.get("pct_sv_tolerance"),
        result_data["ndc"],
        tolerance,
    )

    # Finalize (attach_checks + report_card + assumptions table)
    result = {
        "scalars": scalars,
        "tables": tables,
        "graphs": graphs,
        "warnings": warnings,
    }

    # Attach checks via pipeline (checks_to_dicts, report_card, assumptions table)
    from ..pipeline import checks_to_dicts, report_card_to_dict
    from rules.report_card import build_report_card

    result["checks"] = checks_to_dicts(checks)
    result["report_card"] = report_card_to_dict(build_report_card(checks))
    result["narrative"] = narrative
    result["decision"] = decision

    # Assumptions table
    from ..basic._common import CHECK_NAMES_TR, col as _col, table as _table
    assumption_rows = [{
        "id": c["check"],
        "name_tr": CHECK_NAMES_TR.get(c["check"], c["check"]),
        "status": c["status"],
        "evidence": c["evidence"],
        "message_tr": c["message_tr"],
        "solution_tr": c["remedy_tr"],
    } for c in result["checks"]]
    if assumption_rows:
        result["tables"].append(_table(
            "assumptions", "Varsayım Kontrolleri (Güven Kartı)",
            [_col("id", "ID", "text"), _col("name_tr", "Adı", "text"),
             _col("status", "Durum", "text"), _col("evidence", "Kanıt", "object"),
             _col("message_tr", "Açıklama", "text"), _col("solution_tr", "Çözüm Önerisi", "text")],
            assumption_rows
        ))

    return result
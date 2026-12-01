"""Ölçüt — Tek Yönlü ANOVA + Tukey HSD / Games-Howell (docs/spec/basic/07).

ANOVA tablosu (SS/df/MS/F/p; §5.2 birebir, scipy.stats.f_oneway ile birebir
eşleşir), eta-kare ve omega-kare (§5.3), grup ortalaması CI'leri (df_W),
Tukey HSD (statsmodels pairwise_tukeyhsd) veya Games-Howell (§5.6 elle +
scipy.stats.studentized_range). Ek olarak Welch ANOVA (§5.6) referans olarak
raporlanır. Kontroller: CTRL-MISSING, CTRL-MIN-N, CTRL-NORM, CTRL-EQ-VAR,
CTRL-OUTLIER (hepsi grup bazlı).
"""

from __future__ import annotations

import itertools
import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats as sps
from statsmodels.stats.multicomp import pairwise_tukeyhsd

from rules.assumptions import check_missing_data
from rules.check import (
    Check,
    CHECK_STATUS_FAIL,
    CHECK_STATUS_PASS,
    CHECK_STATUS_WARN,
)

from ._common import (
    clean_1d,
    col,
    fence_outliers,
    finalize,
    graph,
    grubbs_test,
    norm_check,
    p_display,
    r6,
    scalar_put,
    simple_narrative,
    status_from_p,
    table,
)

WorstKey = {"pass": 0, "na": 0, "warn": 1, "fail": 2}


def _effect_label(v: Optional[float]) -> str:
    """eta²/omega² etiketi (spec §5.3; Cohen 1988 uyarlaması)."""

    if v is None or not np.isfinite(v):
        return "bilinmiyor"
    if v < 0.01:
        return "çok küçük"
    if v < 0.06:
        return "küçük"
    if v < 0.14:
        return "orta"
    return "büyük"


def _welch_anova(gs: List[np.ndarray]) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """Welch ANOVA (§5.6): (F_W, df2_W, p). Sıfır varyanslı grup varsa None."""

    k = len(gs)
    if k < 2 or any(float(np.var(g, ddof=1)) <= 0.0 for g in gs):
        return None, None, None
    w = np.array([g.size / float(np.var(g, ddof=1)) for g in gs])
    means = np.array([float(g.mean()) for g in gs])
    w_sum = float(w.sum())
    grand_w = float((w * means).sum() / w_sum)
    a = float((w * (means - grand_w) ** 2).sum() / (k - 1))
    b_term = float(sum((1.0 - wi / w_sum) ** 2 / (g.size - 1)
                       for wi, g in zip(w, gs)))
    denom = 1.0 + (2.0 * (k - 2) / (k ** 2 - 1)) * b_term
    f_w = a / denom
    df1 = float(k - 1)
    df2 = float((k ** 2 - 1) / (3.0 * b_term)) if b_term > 0 else float("inf")
    p = float(sps.f.sf(f_w, df1, df2)) if np.isfinite(df2) else 0.0
    return f_w, df2, p


def _tukey_rows(names: List[str], values: np.ndarray, labels: np.ndarray,
                alpha: float, msw: float, dfw: float) -> List[Dict[str, Any]]:
    """pairwise_tukeyhsd satırları; q elle: |meandiff| / std_pairs (§6.2)."""

    tk = pairwise_tukeyhsd(endog=values, groups=labels, alpha=alpha)
    pairs = list(itertools.combinations(tk.groupsunique, 2))
    std_pairs = getattr(tk, "std_pairs", None)
    rows = []
    n_by_name = {nm: int((labels == nm).sum()) for nm in names}
    for (a, b), md, (lo, hi), p_adj, rej, se in zip(
        pairs, tk.meandiffs, tk.confint, tk.pvalues, tk.reject,
        std_pairs if std_pairs is not None
        else [math.sqrt(msw / 2.0 * (1 / n_by_name[a] + 1 / n_by_name[b]))
              for a, b in pairs],
    ):
        q = abs(md) / se if se > 0 else 0.0
        se_t = math.sqrt(se ** 2 * 2.0)  # t-CI SE'si: sqrt(MSW(1/ni+1/nj))
        p_raw = float(2.0 * sps.t.sf(abs(md) / se_t, dfw)) if se_t > 0 and dfw > 0 else None
        rows.append({"grup1": str(a), "grup2": str(b), "fark_ort": r6(md),
                     "ci_low": r6(lo), "ci_high": r6(hi), "q": r6(q),
                     "p_raw": r6(p_raw), "p_adj": r6(float(p_adj)),
                     "anlamli": "evet" if bool(rej) else "hayır"})
    return rows


def _games_howell_rows(gs: Dict[str, np.ndarray], names: List[str],
                       alpha: float, k: int) -> List[Dict[str, Any]]:
    """Games-Howell (§5.6 elle): q, df_GH, studentized range p, eş zamanlı CI."""

    rows = []
    for a, b in itertools.combinations(names, 2):
        ga, gb = gs[a], gs[b]
        va, vb = float(np.var(ga, ddof=1)), float(np.var(gb, ddof=1))
        na, nb = ga.size, gb.size
        v_a, v_b = va / na, vb / nb
        se = math.sqrt(v_a + v_b)
        diff = float(ga.mean() - gb.mean())
        df_den = (v_a ** 2) / (na - 1) + (v_b ** 2) / (nb - 1)
        df_gh = float((v_a + v_b) ** 2 / df_den) if df_den > 0 else float(na + nb - 2)
        p_raw, q, p_adj, lo, hi = 1.0, 0.0, 1.0, 0.0, 0.0
        if se > 0:
            q = abs(diff) / se
            q_stat = q * math.sqrt(2.0)  # studentized-range ölçeğine çevir
            p_adj = float(sps.studentized_range.sf(q_stat, k, df_gh))
            p_raw = float(2.0 * sps.t.sf(q, df_gh))
            q_crit = float(sps.studentized_range.ppf(1.0 - alpha, k, df_gh))
            half = q_crit / math.sqrt(2.0) * se
            lo, hi = diff - half, diff + half
        rows.append({"grup1": a, "grup2": b, "fark_ort": r6(diff),
                     "ci_low": r6(lo), "ci_high": r6(hi), "q": r6(q),
                     "p_raw": r6(p_raw), "p_adj": r6(p_adj),
                     "anlamli": "evet" if p_adj < alpha else "hayır"})
    return rows


def one_way_anova(groups: Dict[str, List], alpha: float = 0.05,
                  posthoc: str = "tukey", ci_level: float = 0.95) -> Dict[str, Any]:
    """Tek yönlü ANOVA + çoklu karşılaştırma (07-one-way-anova).

    Parameters
    ----------
    groups:
        ``{"A": [...], "B": [...], ...}`` — en az 2 grup, her grupta n ≥ 2
        (aksinde ValueError, CTRL-MIN-N fail).
    alpha:
        Anlamlılık düzeyi (ANOVA ve çoklu karşılaştırma).
    posthoc:
        "tukey" (varsayılan, pairwise_tukeyhsd) | "games_howell"
        (eşit varyans yokken önerilir).
    ci_level:
        Grup ortalaması CI düzeyi (df_W t-kritik ile, spec §5.4).

    Dönüş: AnalysisResult sözlüğü; ``anova_table``, ``group_summary``,
    ``tukey_hsd``/``games_howell``, ``assumptions`` tabloları.
    """

    if posthoc not in ("tukey", "tukey_hsd", "games_howell"):
        raise ValueError(f"Geçersiz posthoc: {posthoc!r}.")
    names_in = list(groups)
    if len(names_in) < 2:
        raise ValueError("En az 2 grup gerekir (k ≥ 2).")

    warnings: List[str] = []
    gs: Dict[str, np.ndarray] = {}
    n_raw_total = n_dropped_total = 0
    for nm in names_in:
        arr, n_raw, n_used, dropped = clean_1d(groups[nm], f"grup {nm}")
        n_raw_total += n_raw
        n_dropped_total += dropped
        if n_used == 0:
            warnings.append(f"Boş grup '{nm}' atıldı.")
            continue
        if n_used < 2:
            raise ValueError(
                f"Grup '{nm}': n={n_used} < 2 — ANOVA yapılamaz (CTRL-MIN-N).")
        gs[nm] = arr
    names = list(gs)
    k = len(names)
    if k < 2:
        raise ValueError("En az 2 dolu grup gerekir (k ≥ 2).")

    sizes = [int(gs[nm].size) for nm in names]
    means = {nm: float(gs[nm].mean()) for nm in names}
    vars_ = {nm: float(np.var(gs[nm], ddof=1)) for nm in names}
    all_vals = np.concatenate([gs[nm] for nm in names])
    n_total = int(all_vals.size)
    grand = float(all_vals.mean())

    # ---- ANOVA tablosu (§5.2) --------------------------------------------- #
    ssb = float(sum(gs[nm].size * (means[nm] - grand) ** 2 for nm in names))
    ssw = float(sum(float(((gs[nm] - means[nm]) ** 2).sum()) for nm in names))
    sst = ssb + ssw
    dfb, dfw = k - 1, n_total - k
    msb = ssb / dfb if dfb > 0 else float("nan")
    msw = ssw / dfw if dfw > 0 else float("nan")
    reference_only = False
    if not np.isfinite(msw) or msw <= 0.0:
        reference_only = True
        if abs(ssb) < 1e-15:
            f_stat, p_val = 0.0, 1.0
        else:
            f_stat, p_val = float("nan"), 0.0
            warnings.append("Bir veya daha fazla grupta varyans sıfır; "
                            "ANOVA yalnızca referans (reference_only).")
    else:
        f_stat = msb / msw
        p_val = float(sps.f.sf(f_stat, dfb, dfw))

    eta_sq = ssb / sst if sst > 0 else 0.0
    omega_sq = ((ssb - dfb * msw) / (sst + msw)) if (sst + msw) > 0 else 0.0
    welch_f, welch_df2, welch_p = _welch_anova([gs[nm] for nm in names])
    if welch_f is None:
        warnings.append("Sıfır varyanslı grup nedeniyle Welch ANOVA hesaplanamadı.")

    # ---- Grup CI'leri (df_W; spec §5.4) ------------------------------------ #
    tcrit = float(sps.t.isf((1.0 - ci_level) / 2.0, dfw)) if dfw > 0 else float("nan")

    # ---- Posthoc ------------------------------------------------------------- #
    posthoc = "games_howell" if posthoc == "games_howell" else "tukey_hsd"
    labels = np.concatenate([[nm] * gs[nm].size for nm in names])
    if posthoc == "tukey_hsd" and np.isfinite(msw) and msw > 0:
        ph_rows = _tukey_rows(names, all_vals, labels, alpha, msw, float(dfw))
        ph_id = "tukey_hsd"
    elif posthoc == "tukey_hsd":
        ph_rows, ph_id = [], "tukey_hsd"
    else:
        ph_rows = _games_howell_rows(gs, names, alpha, k)
        ph_id = "games_howell"
    n_sig = sum(1 for r in ph_rows if r["anlamli"] == "evet")

    if any(sz < 5 for sz in sizes):
        warnings.append("Bir veya daha fazla grupta n < 5; Tukey güç düşüklüğü.")

    # ---- checks ---------------------------------------------------------------- #
    raw_concat = np.concatenate(
        [np.asarray(groups[nm], dtype=np.float64).ravel() for nm in names_in])
    mc = check_missing_data(raw_concat)
    mc.check = "CTRL-MISSING"  # kanonik spec ID (07-one-way-anova §4.1)
    checks: List[Check] = [
        mc,
        Check(check="CTRL-MIN-N", status=CHECK_STATUS_PASS,
              evidence={"k": k, "n_per_group": sizes, "N": n_total,
                        "df_within": dfw},
              message_tr=f"k={k} grup, her grupta n ≥ 2 (N={n_total}).",
              remedy_tr="Gerek yok.", weight=1),
    ]
    subs = [norm_check(gs[nm], alpha=alpha, group=nm) for nm in names]
    checks.append(Check(
        check="CTRL-NORM",
        status=max((c.status for c in subs), key=lambda st: WorstKey[st]),
        evidence={"groups": {nm: c.evidence for nm, c in zip(names, subs)}},
        message_tr=" ".join(c.message_tr for c in subs),
        remedy_tr=("En az bir grup normal değil; veri dönüşümü veya "
                   "Kruskal-Wallis önerilir."
                   if any(c.status == CHECK_STATUS_FAIL for c in subs)
                   else "Normallik sağlanıyor; ANOVA uygundur."),
        weight=max(c.weight for c in subs),
    ))
    try:
        lev_w, lev_p = (float(v) for v in sps.levene(*[gs[nm] for nm in names],
                                                     center="median"))
    except Exception:  # noqa: BLE001
        lev_w, lev_p = float("nan"), float("nan")
    nz = [v for v in vars_.values() if v > 0]
    if len(nz) == len(vars_) and min(nz) > 0:
        var_ratio = max(vars_.values()) / min(nz)
    else:
        var_ratio = float("inf")
    eq = status_from_p(lev_p if np.isfinite(lev_p) else None, alpha)
    if np.isfinite(var_ratio) and var_ratio > 10.0:
        eq = CHECK_STATUS_FAIL
    elif np.isfinite(var_ratio) and var_ratio > 4.0 and eq == CHECK_STATUS_PASS:
        eq = CHECK_STATUS_WARN
    checks.append(Check(
        check="CTRL-EQ-VAR", status=eq,
        evidence={"test": "Levene (median)", "W": r6(lev_w), "p": r6(lev_p),
                  "k": k, "N": n_total,
                  "var_ratio": r6(var_ratio, 4) if np.isfinite(var_ratio) else "inf"},
        message_tr=(f"Eşit varyans sağlanıyor (Levene p={p_display(lev_p)}, "
                    f"oran={var_ratio:.2f})." if eq == CHECK_STATUS_PASS else
                    f"Varyans homojenliği sorunlu (Levene p={p_display(lev_p)}, "
                    f"oran={var_ratio:.2f}); Welch ANOVA / Games-Howell önerilir."),
        remedy_tr=("Klasik ANOVA uygundur." if eq == CHECK_STATUS_PASS else
                   "equal_var=False → Welch ANOVA; posthoc='games_howell'."),
        weight={"pass": 1, "warn": 2, "fail": 3, "na": 1}.get(eq, 1),
    ))
    flagged = []
    for nm in names:
        g_stat, g_p = grubbs_test(gs[nm])
        outs = fence_outliers(gs[nm])
        if outs or (g_p is not None and g_p < 0.05):
            flagged.append({"group": nm, "count": len(outs),
                            "grubbs_p": r6(g_p, 4)})
    checks.append(Check(
        check="CTRL-OUTLIER",
        status=CHECK_STATUS_WARN if flagged else CHECK_STATUS_PASS,
        evidence={"flagged": flagged},
        message_tr=(f"En az bir grupta aykırı değer tespit edildi "
                    f"({len(flagged)} grup). Değer atılmaz, işaretlenir."
                    if flagged else "Aykırı değer tespit edilmedi."),
        remedy_tr="Ölçüm hatası / özel neden kontrol edin." if flagged
        else "Gerek yok.",
        weight=1,
    ))

    # ---- scalars --------------------------------------------------------------- #
    s: Dict[str, Dict] = {}
    scalar_put(s, "statistic", f_stat, "F istatistiği", "%.6f")
    scalar_put(s, "p", p_val, "p-değeri", "%.6f")
    scalar_put(s, "df1", dfb, "df (gruplar arası)", "%d")
    scalar_put(s, "df2", dfw, "df (gruplar içi)", "%d")
    scalar_put(s, "ss_between", ssb, "SSB", "%.6f")
    scalar_put(s, "ss_within", ssw, "SSW", "%.6f")
    scalar_put(s, "ss_total", sst, "SST", "%.6f")
    scalar_put(s, "ms_between", msb, "MSB", "%.6f")
    scalar_put(s, "ms_within", msw, "MSW", "%.6f")
    scalar_put(s, "eta_squared", eta_sq, "Eta-kare (η²)", "%.6f")
    scalar_put(s, "omega_squared", omega_sq, "Omega-kare (ω²)", "%.6f")
    scalar_put(s, "welch_statistic", welch_f, "Welch F", "%.6f")
    scalar_put(s, "welch_p", welch_p, "Welch p", "%.6f")
    scalar_put(s, "welch_df2", welch_df2, "Welch df2", "%.6f")
    scalar_put(s, "n_raw", n_raw_total, "Ham gözlem sayısı", "%d")
    scalar_put(s, "n_used", n_total, "Kullanılan gözlem sayısı", "%d")
    scalar_put(s, "n_dropped", n_dropped_total, "Silinen sayısı", "%d")
    scalar_put(s, "k", k, "Grup sayısı", "%d")
    scalar_put(s, "alpha", alpha, "Anlamlılık düzeyi", "%.2f")
    scalar_put(s, "ci_level", ci_level, "CI düzeyi", "%.2f")
    s["p_display"] = {"value": p_display(p_val), "label_tr": "p gösterimi",
                      "format": "s"}
    s["effect_size"] = {"value": round(omega_sq, 6),
                        "label_tr": "Etki büyüklüğü (ω²)", "format": "%.6f"}
    s["effect_size_label"] = {"value": _effect_label(omega_sq),
                              "label_tr": "Etki büyüklüğü etiketi", "format": "s"}
    s["significant"] = {"value": bool(p_val < alpha),
                        "label_tr": "Anlamlı mı (p < α)", "format": "b"}
    s["posthoc_method"] = {"value": posthoc, "label_tr": "Çoklu karşılaştırma",
                           "format": "s"}
    if reference_only:
        result_flags = {"reference_only": True}
    else:
        result_flags = {}

    # ---- tables / graphs --------------------------------------------------------- #
    f6, f4 = "%.6f", "%.4f"
    tables = [
        table("anova_table", "ANOVA Tablosu",
              [col("kaynak", "Kaynak", "text"), col("SS", "SS", "number", f4),
               col("df", "df", "integer"), col("MS", "MS", "number", f4),
               col("F", "F", "number", f4), col("p", "p", "number", f4)],
              [{"kaynak": "Gruplar arası (Between)", "SS": r6(ssb, 4),
                "df": dfb, "MS": r6(msb, 4), "F": r6(f_stat, 4),
                "p": r6(p_val, 4)},
               {"kaynak": "Gruplar içi (Within)", "SS": r6(ssw, 4), "df": dfw,
                "MS": r6(msw, 4), "F": None, "p": None},
               {"kaynak": "Toplam (Total)", "SS": r6(sst, 4), "df": n_total - 1,
                "MS": None, "F": None, "p": None}]),
        table("group_summary", "Grup Özeti",
              [col("grup", "Grup", "text"), col("n", "n", "integer"),
               col("ortalama", "Ortalama", "number", f4),
               col("std", "Std (ddof=1)", "number", f4),
               col("ci_low", "CI alt", "number", f4),
               col("ci_high", "CI üst", "number", f4)],
              [{"grup": nm, "n": sizes[i], "ortalama": r6(means[nm], 4),
                "std": r6(math.sqrt(vars_[nm]), 4),
                "ci_low": r6(means[nm] - tcrit * math.sqrt(vars_[nm] / sizes[i]), 4),
                "ci_high": r6(means[nm] + tcrit * math.sqrt(vars_[nm] / sizes[i]), 4)}
               for i, nm in enumerate(names)]),
    ]
    ph_cols = [col("grup1", "Grup 1", "text"), col("grup2", "Grup 2", "text"),
               col("fark_ort", "Ortalama fark", "number", f4),
               col("ci_low", "CI alt", "number", f4),
               col("ci_high", "CI üst", "number", f4),
               col("q", "q", "number", "%.3f"),
               col("p_raw", "p ham", "number", f4),
               col("p_adj", "p düzeltilmiş", "number", f4),
               col("anlamli", "Anlamlı", "text")]
    tables.append(table(ph_id, f"Çoklu Karşılaştırma ({ph_id})", ph_cols, ph_rows))

    box_specs = []
    for nm in names:
        a = gs[nm]
        q1, med, q3 = np.percentile(a, [25, 50, 75])
        iqr = q3 - q1
        lo_f, hi_f = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        inside = a[(a >= lo_f) & (a <= hi_f)]
        box_specs.append({
            "group": nm, "n": int(a.size),
            "whisker_low": r6(inside.min() if inside.size else a.min(), 4),
            "q1": r6(q1, 4), "median": r6(med, 4), "q3": r6(q3, 4),
            "whisker_high": r6(inside.max() if inside.size else a.max(), 4),
            "outliers": [r6(v, 4) for v in fence_outliers(a)],
            "mean": r6(means[nm], 4),
            "ci_low": r6(means[nm] - tcrit * math.sqrt(vars_[nm] / a.size), 4),
            "ci_high": r6(means[nm] + tcrit * math.sqrt(vars_[nm] / a.size), 4),
        })
    graphs = [graph("group_boxplots", "boxplot", {"groups": box_specs,
                                                  "show_mean_ci": True})]

    # ---- narrative (T07) --------------------------------------------------------- #
    if p_val < alpha:
        paras = [f"En az bir grup ortalaması diğerlerinden farklı "
                 f"(F({dfb},{dfw}) = {f_stat:.4f}, p {p_display(p_val)}). "
                 f"Etki büyüklüğü {_effect_label(omega_sq)} (ω² = {omega_sq:.4f})."]
        if n_sig:
            paras.append(f"Çiftli karşılaştırma ({ph_id}): {n_sig} çift anlamlı; "
                         "detay tabloda.")
        else:
            paras.append(f"Çiftli karşılaştırma ({ph_id}): anlamlı çift yok "
                         "(ANOVA sınırda olabilir).")
    else:
        paras = [f"Grup ortalamaları arasında istatistiksel olarak anlamlı "
                 f"fark yok (F({dfb},{dfw}) = {f_stat:.4f}, p "
                 f"{p_display(p_val)})."]
    if eq == CHECK_STATUS_FAIL:
        paras.append("Varyans homojenliği ihlal edildi; Welch ANOVA / "
                     "Games-Howell baz alınmalı (Welch p = "
                     f"{p_display(welch_p)}).")
    if reference_only:
        paras.append("Sıfır varyans nedeniyle sonuç yalnızca referanstır.")
    narrative = simple_narrative("T07-ANOVA", paras, {
        "F": r6(f_stat), "p": r6(p_val), "p_display": p_display(p_val),
        "df1": dfb, "df2": dfw, "eta_squared": r6(eta_sq),
        "omega_squared": r6(omega_sq), "posthoc": posthoc, "n_sig_pairs": n_sig,
    })

    result = {"scalars": s, "tables": tables, "graphs": graphs,
              "warnings": warnings, **result_flags}
    return finalize(result, "one_way_anova", all_vals, checks, narrative)

"""Ölçüt — Nelson / Western Electric Koşu Kuralları (8 kural).

Her kural ayrı fonksiyon olarak tanımlanır; imza:
``(values, center, sigma) -> list[dict]``. İsteğe bağlı ``ucl``/``lcl``
parametreleri verilmezse limitler ``center ± 3*sigma`` kabul edilir.

Kural tanımları, pencere boyutları, ihlal koşulları, önem dereceleri ve
kart tipi uygulanabilirlik matrisi docs/spec/spc/run-rules.md'den birebir
alınmıştır (Nelson 1984, WE Handbook 1956, Montgomery Ch. 5).

Önem:
    - Kural 1-4 → "critical", Kural 5-8 → "warning".
    - R/S/MR (yayılım) kartlarında YALNIZCA Kural 1 uygulanır.
    - İhlal, pencerenin SON noktasında işaretlenir (0-based ``index``).
    - sigma = 0 ise yalnızca Kural 1 değerlendirilir (doküman kuralı).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Union

import numpy as np

# Kural numaraları.
ALL_RULES = (1, 2, 3, 4, 5, 6, 7, 8)

# Merkez çizgisi kartları: Kural 2-8 uygulanır (run-rules.md §3 matris).
CENTERLINE_CHART_TYPES = {"IMR_I", "XBAR_R_XBAR", "XBAR_S_XBAR", "P", "NP", "C", "U"}
# Yayılım kartları: yalnızca Kural 1 uygulanır.
AUX_CHART_TYPES = {"IMR_MR", "XBAR_R_R", "XBAR_S_S"}

# Kural adları (Türkçe, özet için).
RULE_NAMES_TR = {
    1: "Tek nokta 3-sigma dışında",
    2: "9 nokta aynı tarafta (kayma)",
    3: "6 nokta trend",
    4: "14 nokta alternatif (aşırı kontrol)",
    5: "3'ten 2'si 2-sigma dışında (erken kayma)",
    6: "5'ten 4'ü 1-sigma dışında (hafif kayma)",
    7: "15 nokta 1-sigma içinde (stratifikasyon)",
    8: "8 nokta 1-sigma dışında (bimodal)",
}


def _as_array(values) -> np.ndarray:
    """Girdiyi float64 dizisine çevirir ve doğrular."""
    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1:
        raise ValueError(
            f"Değerler tek boyutlu dizi olmalıdır, gelen boyut: {arr.ndim}."
        )
    if arr.size == 0:
        raise ValueError("Değerler boş — en az bir gözlem gerekir.")
    if not np.all(np.isfinite(arr)):
        raise ValueError(
            "Değerler NaN/Inf içeriyor — önce eksik/sonsuza giden değerleri temizleyin."
        )
    return arr


def _scalar(x) -> float:
    """Skaler dönüşüm + doğrulama."""
    v = float(x)
    if not np.isfinite(v):
        raise ValueError("center/sigma parametreleri sonlu (finite) olmalıdır.")
    return v


def _sigma_at(sigma, start: int, end: int):
    """Kural penceresindeki sigma değer(ler)ini döndürür.

    sigma skaler ise pencere boyunca aynı değer; dizi ise pencere dilimi
    (P/U kartlarında nokta bazlı sigma — run-rules.md §5).
    """

    if np.isscalar(sigma) or np.ndim(sigma) == 0:
        return float(sigma)
    arr = np.asarray(sigma, dtype=np.float64)
    return arr[start : end + 1]


def _sigma_i(sigma, i: int) -> float:
    """i. noktanın sigma değeri (skaler ya da dizi)."""
    if np.isscalar(sigma) or np.ndim(sigma) == 0:
        return float(sigma)
    return float(np.asarray(sigma, dtype=np.float64)[i])


def rule_1(
    values,
    center,
    sigma,
    ucl=None,
    lcl=None,
) -> List[Dict]:
    """Kural 1 — Tek nokta kontrol limitleri (3σ) dışında.

    Koşul: xᵢ > UCLᵢ VEYA xᵢ < LCLᵢ. Pencere 1, önem critical,
    TÜM kart tiplerinde uygulanır (run-rules.md §2 Kural 1).

    ``ucl``/``lcl`` skaler VEYA nokta sayısı uzunluğunda dizi olabilir
    (P/U kartları ve değişken alt grup boyutunda her noktanın kendi
    limiti — run-rules.md §5). None ise ``center ± 3·sigmaᵢ``.
    """

    arr = _as_array(values)
    cl = _scalar(center)

    def _per_point(limit, sign: float):
        if limit is None:
            if np.isscalar(sigma) or np.ndim(sigma) == 0:
                return np.full(arr.shape[0], cl + sign * 3.0 * float(sigma))
            sig = np.asarray(sigma, dtype=np.float64)
            return cl + sign * 3.0 * sig
        lim = np.asarray(limit, dtype=np.float64)
        if lim.ndim == 0:
            return np.full(arr.shape[0], float(lim))
        if lim.shape[0] != arr.shape[0]:
            raise ValueError(
                f"ucl/lcl dizisi uzunluğu ({lim.shape[0]}) gözlem sayısına "
                f"({arr.shape[0]}) eşit olmalıdır."
            )
        return lim

    upper = _per_point(ucl, +1.0)
    lower = _per_point(lcl, -1.0)
    out: List[Dict] = []
    for i in range(arr.shape[0]):
        x = float(arr[i])
        if x > upper[i] or x < lower[i]:
            side = "UCL üstünde" if x > upper[i] else "LCL altında"
            out.append({
                "rule": 1,
                "index": i,
                "window_start": i,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Tek nokta kontrol limitleri dışında ({side})."
                ),
                "severity": "critical",
            })
    return out


def rule_2(values, center, sigma, **_kw) -> List[Dict]:
    """Kural 2 — 9 ardışık nokta merkez çizgisinin aynı tarafında.

    Koşul: ∀j ∈ [i-8, i]: xⱼ > CL VEYA hepsi xⱼ < CL. Pencere 9,
    önem critical. Merkez çizgisi kartlarında uygulanır (run-rules.md §2).
    """

    arr = _as_array(values)
    cl = _scalar(center)
    out: List[Dict] = []
    for i in range(8, arr.shape[0]):
        w = arr[i - 8 : i + 1]
        if bool(np.all(w > cl)) or bool(np.all(w < cl)):
            out.append({
                "rule": 2,
                "index": i,
                "window_start": i - 8,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Son 9 nokta merkez çizgisinin aynı "
                    "tarafında — süreç merkezi kayması."
                ),
                "severity": "critical",
            })
    return out


def rule_3(values, center, sigma, **_kw) -> List[Dict]:
    """Kural 3 — 6 ardışık nokta sürekli artan VEYA azalan.

    Koşul: xᵢ₋₅ < xᵢ₋₄ < ... < xᵢ VEYA tam tersi. Eşitlik trendi bozar.
    Pencere 6, önem critical (run-rules.md §2).
    """

    arr = _as_array(values)
    out: List[Dict] = []
    for i in range(5, arr.shape[0]):
        w = arr[i - 5 : i + 1]
        diffs = np.diff(w)
        increasing = bool(np.all(diffs > 0))
        decreasing = bool(np.all(diffs < 0))
        if increasing or decreasing:
            out.append({
                "rule": 3,
                "index": i,
                "window_start": i - 5,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Son 6 nokta sürekli "
                    f"{'artan' if increasing else 'azalan'} — sistematik trend."
                ),
                "severity": "critical",
            })
    return out


def rule_4(values, center, sigma, **_kw) -> List[Dict]:
    """Kural 4 — 14 ardışık nokta CL etrafında alternatif (zigzag).

    Koşul: sign(xⱼ - CL) ≠ sign(xⱼ₊₁ - CL) ∀j; nokta CL'ye eşitse
    (sign=0) alternans bozulur. Pencere 14, önem critical (run-rules.md §2).
    """

    arr = _as_array(values)
    cl = _scalar(center)
    out: List[Dict] = []
    for i in range(13, arr.shape[0]):
        w = arr[i - 13 : i + 1]
        signs = np.where(w > cl, 1, np.where(w < cl, -1, 0))
        if bool(np.all(signs != 0)) and bool(np.all(signs[:-1] != signs[1:])):
            out.append({
                "rule": 4,
                "index": i,
                "window_start": i - 13,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Son 14 nokta merkez çizgisi etrafında "
                    "alternatif — aşırı kontrol / karışık süreçler."
                ),
                "severity": "critical",
            })
    return out


def rule_5(values, center, sigma, **_kw) -> List[Dict]:
    """Kural 5 — Son 3 noktadan ≥2'si aynı tarafta 2σ dışında.

    Koşul: (xⱼ > CL + 2σ) sayısı ≥ 2 VEYA (xⱼ < CL - 2σ) sayısı ≥ 2,
    j ∈ [i-2, i]. Pencere 3, önem warning. 2σ limitleri:
    CL ± 2·σ_within (run-rules.md §2 Kural 5).
    """

    arr = _as_array(values)
    cl = _scalar(center)
    out: List[Dict] = []
    for i in range(2, arr.shape[0]):
        w = arr[i - 2 : i + 1]
        sig_w = _sigma_at(sigma, i - 2, i)
        upper_count = int(np.sum(w > cl + 2.0 * sig_w))
        lower_count = int(np.sum(w < cl - 2.0 * sig_w))
        if upper_count >= 2:
            out.append({
                "rule": 5,
                "index": i,
                "window_start": i - 2,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Son 3 noktadan 2'si 2-sigma sınırı "
                    "dışında (üst taraf) — erken kayma sinyali."
                ),
                "severity": "warning",
            })
        elif lower_count >= 2:
            out.append({
                "rule": 5,
                "index": i,
                "window_start": i - 2,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Son 3 noktadan 2'si 2-sigma sınırı "
                    "dışında (alt taraf) — erken kayma sinyali."
                ),
                "severity": "warning",
            })
    return out


def rule_6(values, center, sigma, **_kw) -> List[Dict]:
    """Kural 6 — Son 5 noktadan ≥4'ü aynı tarafta 1σ dışında.

    Koşul: (xⱼ > CL + σ) sayısı ≥ 4 VEYA (xⱼ < CL - σ) sayısı ≥ 4,
    j ∈ [i-4, i]. Pencere 5, önem warning (run-rules.md §2 Kural 6).
    """

    arr = _as_array(values)
    cl = _scalar(center)
    out: List[Dict] = []
    for i in range(4, arr.shape[0]):
        w = arr[i - 4 : i + 1]
        sig_w = _sigma_at(sigma, i - 4, i)
        upper_count = int(np.sum(w > cl + sig_w))
        lower_count = int(np.sum(w < cl - sig_w))
        if upper_count >= 4:
            out.append({
                "rule": 6,
                "index": i,
                "window_start": i - 4,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Son 5 noktadan 4'ü 1-sigma sınırı "
                    "dışında (üst taraf) — hafif kayma trendi."
                ),
                "severity": "warning",
            })
        elif lower_count >= 4:
            out.append({
                "rule": 6,
                "index": i,
                "window_start": i - 4,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Son 5 noktadan 4'ü 1-sigma sınırı "
                    "dışında (alt taraf) — hafif kayma trendi."
                ),
                "severity": "warning",
            })
    return out


def rule_7(values, center, sigma, **_kw) -> List[Dict]:
    """Kural 7 — 15 ardışık nokta tamamı 1σ bandı içinde.

    Koşul: |xⱼ - CL| ≤ σ ∀j ∈ [i-14, i]. Pencere 15, önem warning.
    Stratifikasyon / örnekleme sorunu işareti (run-rules.md §2 Kural 7).
    """

    arr = _as_array(values)
    cl = _scalar(center)
    out: List[Dict] = []
    for i in range(14, arr.shape[0]):
        w = arr[i - 14 : i + 1]
        sig_w = _sigma_at(sigma, i - 14, i)
        if bool(np.all(np.abs(w - cl) <= sig_w)):
            out.append({
                "rule": 7,
                "index": i,
                "window_start": i - 14,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Son 15 nokta 1-sigma bandı içinde — "
                    "stratifikasyon / örnekleme sorunu / aşırı kontrol."
                ),
                "severity": "warning",
            })
    return out


def rule_8(values, center, sigma, **_kw) -> List[Dict]:
    """Kural 8 — 8 ardışık nokta tamamı 1σ bandı DIŞINDA (her taraf).

    Koşul: |xⱼ - CL| > σ ∀j ∈ [i-7, i]. Pencere 8, önem warning.
    Bimodal dağılım işareti (run-rules.md §2 Kural 8).
    """

    arr = _as_array(values)
    cl = _scalar(center)
    out: List[Dict] = []
    for i in range(7, arr.shape[0]):
        w = arr[i - 7 : i + 1]
        sig_w = _sigma_at(sigma, i - 7, i)
        if bool(np.all(np.abs(w - cl) > sig_w)):
            out.append({
                "rule": 8,
                "index": i,
                "window_start": i - 7,
                "window_end": i,
                "message_tr": (
                    f"Nokta {i + 1}: Son 8 nokta 1-sigma bandı dışında — "
                    "bimodal dağılım / iki süreç karışımı."
                ),
                "severity": "warning",
            })
    return out


# Kural no -> fonksiyon eşlemesi.
RULE_FUNCTIONS = {
    1: rule_1,
    2: rule_2,
    3: rule_3,
    4: rule_4,
    5: rule_5,
    6: rule_6,
    7: rule_7,
    8: rule_8,
}


def rules_for_chart(chart_type: str) -> List[int]:
    """Kart tipine göre uygulanabilir kural numaralarını döndürür.

    R/S/MR kartlarında yalnızca Kural 1; merkez çizgisi kartlarında
    (I, X̄, P, NP, C, U) tüm 8 kural (run-rules.md §3 matris).
    """

    ct = str(chart_type).upper()
    if ct in AUX_CHART_TYPES:
        return [1]
    if ct in CENTERLINE_CHART_TYPES:
        return list(ALL_RULES)
    # Bilinmeyen kart tipi: güvenli tarafta kal, sadece Kural 1.
    return [1]


def check_nelson_rules(
    values,
    center,
    sigma,
    ucl: Optional[float] = None,
    lcl: Optional[float] = None,
    chart_type: Optional[str] = None,
    rules: Optional[Sequence[int]] = None,
    stages: Optional[Sequence] = None,
) -> Dict:
    """Nelson/WE kurallarını değerlendirir ve özet döndürür.

    Parameters
    ----------
    values:
        Zaman sıralı gözlem dizisi (kart noktaları: I, X̄, p, c, ...).
    center:
        Merkez çizgisi (CL).
    sigma:
        Within-sigma. Skaler veya nokta bazlı dizi (P/U kartlarında
        her noktanın kendi σ'sı — run-rules.md §5).
    ucl, lcl:
        Kontrol limitleri. None ise center ± 3·sigma. Skaler veya nokta
        sayısı uzunluğunda dizi olabilir (P/U, değişken n).
    chart_type:
        "IMR_I", "XBAR_R_XBAR", "XBAR_R_R", "P", ... Kart tipine göre
        uygulanabilir kurallar filtrelenir.
    rules:
        Aktif kural numaraları (varsayılan: kart tipi için tümü).
    stages:
        Nokta bazlı aşama etiketleri. Pencere aşama sınırını GEÇEMEZ —
        pencere içindeki tüm noktaların aşaması, pencere son noktasıyla
        aynı olmalıdır (run-rules.md §5).

    Returns
    -------
    dict
        {"violations": [...], "summary": {...}} — run-rules.md §6 şeması.
        ``summary.process_stable``: critical ihlal YOKSA true
        (warning seviyesi sinyaller kararsızlık sayılmaz).
    """

    arr = _as_array(values)
    cl = _scalar(center)
    sig_any = _sigma_i(sigma, 0) if not (np.isscalar(sigma) or np.ndim(sigma) == 0) else float(sigma)
    sig_arr = None
    if not (np.isscalar(sigma) or np.ndim(sigma) == 0):
        sig_arr = np.asarray(sigma, dtype=np.float64)
        if sig_arr.shape[0] != arr.shape[0]:
            raise ValueError(
                f"sigma dizisi uzunluğu ({sig_arr.shape[0]}) gözlem sayısına "
                f"({arr.shape[0]}) eşit olmalıdır."
            )
        if not np.all(np.isfinite(sig_arr)):
            raise ValueError("sigma dizisi NaN/Inf içeriyor.")
        if np.any(sig_arr < 0):
            raise ValueError("sigma değerleri negatif olamaz.")
    elif sig_any < 0:
        raise ValueError("sigma negatif olamaz.")

    stage_arr = None
    if stages is not None:
        stage_arr = np.asarray([str(s) for s in stages])
        if stage_arr.shape[0] != arr.shape[0]:
            raise ValueError(
                "stages dizisi uzunluğu gözlem sayısına eşit olmalıdır "
                f"({stage_arr.shape[0]} != {arr.shape[0]})."
            )

    upper = cl + 3.0 * sig_any if ucl is None else ucl
    lower = cl - 3.0 * sig_any if lcl is None else lcl

    # Aktif kurallar: kart tipi filtresi ∩ istenen kurallar.
    applicable = set(rules_for_chart(chart_type) if chart_type else ALL_RULES)
    if rules is not None:
        wanted = {int(r) for r in rules}
        bad = wanted - set(ALL_RULES)
        if bad:
            raise ValueError(
                f"Geçersiz kural numaraları: {sorted(bad)}. Geçerli aralık: 1-8."
            )
        applicable = applicable & wanted

    warnings: List[str] = []
    zero_sigma = (sig_arr is None and sig_any == 0.0) or (
        sig_arr is not None and bool(np.all(sig_arr == 0.0))
    )
    if zero_sigma:
        # run-rules.md §5: σ=0 ise sadece Kural 1 çalışır, uyarı verilir.
        active = applicable & {1}
        non_active = sorted(applicable - {1})
        if non_active:
            warnings.append(
                "sigma_within = 0 (sabit veri) — yalnızca Kural 1 "
                f"değerlendirildi, kurallar {non_active} atlandı."
            )
    else:
        active = applicable

    violations: List[Dict] = []
    for rule_no in sorted(active):
        func = RULE_FUNCTIONS[rule_no]
        found = func(arr, cl, sigma, ucl=upper, lcl=lower)
        for v in found:
            # Aşama sınırı kontrolü: penceredeki tüm aşamalar aynı mı?
            if stage_arr is not None:
                w_start, w_end = v["window_start"], v["window_end"]
                if not np.all(stage_arr[w_start : w_end + 1] == stage_arr[w_end]):
                    continue  # pencere aşama sınırını geçiyor → ihlal sayılmaz
            violations.append(v)

    critical = [v for v in violations if v["severity"] == "critical"]
    warn_level = [v for v in violations if v["severity"] == "warning"]
    triggered = sorted({v["rule"] for v in violations})

    summary = {
        "critical_count": len(critical),
        "warning_count": len(warn_level),
        "rules_triggered": triggered,
        "process_stable": len(critical) == 0,
    }

    return {
        "violations": violations,
        "summary": summary,
        "warnings": warnings,
        "rule_names_tr": {r: RULE_NAMES_TR[r] for r in triggered},
    }

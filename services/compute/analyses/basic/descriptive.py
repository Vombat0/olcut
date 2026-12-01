"""Ölçüt — Tanımlayıcı İstatistikler (docs/spec/basic/01-descriptive.md).

Tek sayısal değişkenin merkezi eğilim, yayılım, şekil (g₁/g₂) ve aykırı
değer yapısı; histogram (Freedman-Diaconis), boxplot (Tukey çitleri) ve
Q-Q grafiği verisi. Tüm varyanslar ddof=1.

Kontroller: sample_size, missing_data, constant_column, outliers,
CTRL-SKEW, CTRL-KURT (eşikler spec §4).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List

import numpy as np
from scipy import stats as sps

from rules.assumptions import (
    check_constant_column,
    check_missing_data,
    check_outliers,
    check_sample_size,
)
from rules.check import Check, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

from ._common import (
    clean_1d,
    col,
    fence_outliers,
    finalize,
    graph,
    grubbs_test,
    p_display,
    r6,
    scalar_put,
    simple_narrative,
    table,
)

PERCENTILES = [0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99]
QQ_MAX_POINTS = 10000


def _fd_bins(arr: np.ndarray) -> int:
    """Freedman-Diaconis bin sayısı (spec §5.4): min 5, max 100."""

    n = int(arr.size)
    span = float(arr.max() - arr.min())
    if span <= 0.0:
        return 1
    iqr = float(np.percentile(arr, 75.0) - np.percentile(arr, 25.0))
    h = 2.0 * iqr * n ** (-1.0 / 3.0)
    if h <= 0.0:  # IQR = 0 → Sturges yedeği
        return int(min(100, max(5, math.ceil(math.log2(n) + 1))))
    return int(min(100, max(5, math.ceil(span / h))))


def _skew_kurt_checks(g1, g2) -> List[Check]:
    """CTRL-SKEW / CTRL-KURT (spec §4 eşikleri)."""

    checks: List[Check] = []
    for cid, key, g, label, th in (
        ("skewness", "g₁", g1, "çarpıklık", (0.5, 1.0)),
        ("kurtosis", "g₂", g2, "basıklık", (1.0, 2.0)),
    ):
        if g is None:
            checks.append(Check(
                check=cid, status=CHECK_STATUS_NA,
                evidence={key: None, "reason": "n veya varyans yetersiz"},
                message_tr=f"{label} istatistiği hesaplanamadı (n küçük veya sabit veri).",
                remedy_tr="Daha fazla gözlem toplayın.", weight=0,
            ))
            continue
        a = abs(g)
        status = (CHECK_STATUS_PASS if a < th[0]
                  else CHECK_STATUS_WARN if a < th[1] else "fail")
        direction = ("sağa" if g > 0 else "sola") if cid == "skewness" else \
                    ("ağır" if g > 0 else "hafif")
        msg = {
            CHECK_STATUS_PASS: f"Dağılım {label} açısından sorunlu değil ({key}={g:.3f}).",
            CHECK_STATUS_WARN: f"Dağılım {direction} ({key}={g:.3f}); yorumda dikkatli olun.",
            "fail": f"Dağılım belirgin şekilde {direction} ({key}={g:.3f}); "
                    "ortalama/σ güveni düşebilir.",
        }[status]
        checks.append(Check(
            check=cid, status=status,
            evidence={key: r6(g, 4), "abs": round(a, 4), "thresholds": list(th)},
            message_tr=msg,
            remedy_tr=("Medyan/IQR ve dönüşüm (log, sqrt) deneyin."
                       if status != CHECK_STATUS_PASS else "Gerek yok."),
            weight={"pass": 1, "warn": 2, "fail": 3}[status],
        ))
    return checks


def descriptive_stats(values, alpha: float = 0.05, ci_level: float = 0.95) -> Dict[str, Any]:
    """Tanımlayıcı istatistikler + histogram/boxplot/Q-Q verisi (01-descriptive).

    Parameters
    ----------
    values:
        Sayısal gözlem dizisi (NaN/Inf listwise silinir).
    alpha:
        Yorum metinlerinde kullanılan anlamlılık düzeyi.
    ci_level:
        Ortalama ve standart sapma güven aralığı düzeyi (varsayılan 0.95).

    Dönüş: AnalysisResult sözlüğü (scalars/tables/graphs/checks/
    report_card/warnings/narrative).
    """

    arr, n_raw, n_used, n_dropped = clean_1d(values, "values")
    if n_used < 1:
        raise ValueError("En az 1 geçerli gözlem gerekir.")

    warnings: List[str] = []
    if n_dropped:
        warnings.append(f"{n_dropped} eksik/geçersiz gözlem listwise silindi.")

    n = n_used
    mean = float(np.mean(arr))
    std = float(np.std(arr, ddof=1)) if n >= 2 else None
    var = std * std if std is not None else None
    se = std / math.sqrt(n) if std is not None else None
    median = float(np.median(arr))
    q1, q3 = (float(v) for v in np.percentile(arr, [25.0, 75.0]))
    iqr = q3 - q1
    mad = float(1.4826 * np.median(np.abs(arr - median)))
    vmin, vmax = float(arr.min()), float(arr.max())
    const = std == 0.0

    if const:
        warnings.append(f"Sıfır varyans: tüm gözlemler aynı değer ({mean}).")
        g1 = 0.0 if n >= 3 else None
        g2 = -2.0 if n >= 4 else None
        cv = None
    else:
        g1 = float(sps.skew(arr, bias=False)) if n >= 3 else None
        g2 = float(sps.kurtosis(arr, bias=False, fisher=True)) if n >= 4 else None
        cv = std / abs(mean) * 100.0 if (std is not None and mean != 0) else None
    if n == 1:
        warnings.append("n=1: varyans, güven aralığı ve şekil istatistikleri hesaplanamaz.")
    if n == 2:
        warnings.append("n=2: çarpıklık ve basıklık tanımsız.")

    # Güven aralıkları (spec §5.2)
    ci_mean = ci_std = None
    if n >= 2 and std is not None:
        a = 1.0 - ci_level
        t_crit = float(sps.t.isf(a / 2.0, n - 1))
        ci_mean = (mean - t_crit * se, mean + t_crit * se)
        if std > 0.0:
            chi_lo = float(sps.chi2.ppf(1.0 - a / 2.0, n - 1))
            chi_hi = float(sps.chi2.ppf(a / 2.0, n - 1))
            ci_std = (math.sqrt((n - 1) * var / chi_lo),
                      math.sqrt((n - 1) * var / chi_hi))

    # Histogram (spec §5.4)
    n_bins = _fd_bins(arr)
    if arr.size > 1_000_000:
        n_bins = 100
        warnings.append("Büyük veri: histogram/Q-Q örnekleme yapıldı.")
    if vmax - vmin > 0:
        counts, edges = np.histogram(arr, bins=n_bins)
    else:
        counts = np.array([n])
        edges = np.array([vmin - 0.5, vmin + 0.5])
    hist_rows, cum = [], 0
    for i, c in enumerate(counts):
        cum += int(c)
        hist_rows.append({
            "bin_low": r6(edges[i]), "bin_high": r6(edges[i + 1]),
            "count": int(c), "density": r6(int(c) / n),
            "cum_count": cum, "cum_pct": r6(100.0 * cum / n, 4),
        })

    # Boxplot (spec §5.6)
    lo_fence, hi_fence = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    in_fence = arr[(arr >= lo_fence) & (arr <= hi_fence)]
    whisker_low = float(in_fence.min()) if in_fence.size else vmin
    whisker_high = float(in_fence.max()) if in_fence.size else vmax
    outliers = fence_outliers(arr)
    grubbs_g, grubbs_p = grubbs_test(arr)

    # Q-Q noktaları (spec §5.5)
    order = np.sort(arr)
    idx = np.arange(1, n + 1)
    if n > QQ_MAX_POINTS:
        step = n // QQ_MAX_POINTS + 1
        idx_s, order_s = idx[::step], order[::step]
    else:
        idx_s, order_s = idx, order
    theoretical = sps.norm.ppf((idx_s - 0.5) / n)
    qq_rows = [{"theoretical": r6(t), "sample": r6(s)}
               for t, s in zip(theoretical, order_s)]

    # ---- scalars -------------------------------------------------------- #
    s: Dict[str, Dict] = {}
    scalar_put(s, "n_raw", n_raw, "Ham gözlem sayısı", "%d")
    scalar_put(s, "n_used", n_used, "Kullanılan gözlem sayısı", "%d")
    scalar_put(s, "n_dropped", n_dropped, "Silinen (NaN/Inf) sayısı", "%d")
    scalar_put(s, "mean", mean, "Ortalama")
    scalar_put(s, "std", std, "Standart sapma (ddof=1)")
    scalar_put(s, "var", var, "Varyans (ddof=1)")
    scalar_put(s, "se_mean", se, "Ortalama standart hatası")
    scalar_put(s, "median", median, "Medyan")
    scalar_put(s, "mad", mad, "MAD (1.4826 ölçekli)")
    scalar_put(s, "q1", q1, "1. çeyrek (Q1)")
    scalar_put(s, "q3", q3, "3. çeyrek (Q3)")
    scalar_put(s, "iqr", iqr, "IQR")
    scalar_put(s, "min", vmin, "Minimum")
    scalar_put(s, "max", vmax, "Maksimum")
    scalar_put(s, "range", vmax - vmin, "Aralık")
    scalar_put(s, "skewness", g1, "Çarpıklık (g₁)")
    scalar_put(s, "kurtosis", g2, "Basıklık (g₂, excess)")
    scalar_put(s, "cv", cv, "Değişim katsayısı (%)", "%.2f")
    scalar_put(s, "ci_mean_low", ci_mean[0] if ci_mean else None, "Ortalama CI alt")
    scalar_put(s, "ci_mean_high", ci_mean[1] if ci_mean else None, "Ortalama CI üst")
    scalar_put(s, "ci_std_low", ci_std[0] if ci_std else None, "Std sapma CI alt")
    scalar_put(s, "ci_std_high", ci_std[1] if ci_std else None, "Std sapma CI üst")
    scalar_put(s, "ci_level", ci_level, "Güven düzeyi", "%.2f")
    scalar_put(s, "alpha", alpha, "Anlamlılık düzeyi", "%.2f")

    # ---- tables ---------------------------------------------------------- #
    fmt6 = "%.6f"
    summary_rows = [
        {"metric": k, "value": v}
        for k, v in (("mean", s.get("mean")), ("std", s.get("std")),
                     ("median", s.get("median")), ("cv", s.get("cv")),
                     ("skewness", s.get("skewness"))) if v
    ]
    tables = [
        table("summary", "Özet İstatistikler",
              [col("metric", "Metrik", "text"), col("value", "Değer", "object")],
              [{"metric": r["metric"], "value": r["value"]["value"]}
               for r in summary_rows]),
        table("percentiles", "Yüzdeler (R-7)",
              [col("percentile", "Persentil", "number", "%.2f"),
               col("value", "Değer", "number", fmt6)],
              [{"percentile": p * 100, "value": r6(np.percentile(arr, p * 100.0))}
               for p in PERCENTILES]),
        table("histogram", f"Histogram ({n_bins} bin, Freedman-Diaconis)",
              [col("bin_low", "Alt sınır", "number", fmt6),
               col("bin_high", "Üst sınır", "number", fmt6),
               col("count", "Frekans", "integer"),
               col("density", "Yoğunluk", "number", fmt6),
               col("cum_count", "Birikimli", "integer"),
               col("cum_pct", "Birikimli %", "number", "%.4f")],
              hist_rows),
        table("boxplot", "Boxplot (Tukey 1.5×IQR)",
              [col("whisker_low", "Bıyık alt", "number", fmt6),
               col("q1", "Q1", "number", fmt6),
               col("median", "Medyan", "number", fmt6),
               col("q3", "Q3", "number", fmt6),
               col("whisker_high", "Bıyık üst", "number", fmt6),
               col("outliers", "Aykırılar", "array")],
              [{"whisker_low": r6(whisker_low), "q1": r6(q1), "median": r6(median),
                "q3": r6(q3), "whisker_high": r6(whisker_high),
                "outliers": [r6(v) for v in outliers]}]),
        table("qq_points", "Q-Q noktaları",
              [col("theoretical", "Teorik kuantil", "number", fmt6),
               col("sample", "Örnek kuantil", "number", fmt6)],
              qq_rows),
    ]

    # ---- graphs ----------------------------------------------------------- #
    graphs = [
        graph("histogram", "histogram", {"bins": hist_rows, "n_bins": n_bins}),
        graph("boxplot", "boxplot", {
            "whisker_low": r6(whisker_low), "q1": r6(q1), "median": r6(median),
            "q3": r6(q3), "whisker_high": r6(whisker_high),
            "fence_low": r6(lo_fence), "fence_high": r6(hi_fence),
            "outliers": [r6(v) for v in outliers]}),
        graph("qq_plot", "qq_plot", {"points": qq_rows}),
    ]

    # ---- checks ----------------------------------------------------------- #
    checks: List[Check] = [
        check_missing_data(np.asarray(values, dtype=np.float64).ravel()),
        check_sample_size(arr, minimum_n=2, analysis_type="basic"),
        check_constant_column(arr),
        check_outliers(arr),
    ]
    if outliers or (grubbs_p is not None and grubbs_p < 0.05):
        checks[-1].status = CHECK_STATUS_WARN
        checks[-1].evidence.update({
            "grubbs_G": r6(grubbs_g), "grubbs_p": r6(grubbs_p, 4),
            "fence_count": len(outliers),
        })
        checks[-1].message_tr = (
            f"{len(outliers)} olası aykırı değer tespit edildi "
            f"(Tukey çitleri; Grubbs p={p_display(grubbs_p)}). Değerler atılmadı."
        )
    checks.extend(_skew_kurt_checks(g1, g2))

    # ---- narrative (T01-DESC) --------------------------------------------- #
    paras = [
        f"{n} gözlem bulundu ({n_dropped} eksik atıldı). Ortalama {mean:.4f}, "
        f"medyan {median:.4f}"
        + (f", standart sapma {std:.4f}" if std is not None else "")
        + (f" (CV %{cv:.2f})." if cv is not None else ".")
    ]
    if not const and g1 is not None and abs(g1) >= 0.5:
        paras.append(f"Dağılım {'sağa' if g1 > 0 else 'sola'} çarpık "
                     f"(g₁={g1:.3f}); merkezi eğilim için medyan tercih edin.")
    if not const and g2 is not None and abs(g2) >= 1.0:
        paras.append(f"Dağılım {'ağır' if g2 > 0 else 'hafif'} kuyruklu "
                     f"(g₂={g2:.3f}); σ güven aralığı genişleyebilir.")
    if outliers:
        paras.append(f"{len(outliers)} olası aykırı değer işaretlendi "
                     "(atılmadı); özel neden/ölçüm hatası araştırılmalı.")
    narrative = simple_narrative("T01-DESC", paras, {
        "n_used": n, "n_dropped": n_dropped, "mean": r6(mean),
        "median": r6(median), "std": r6(std), "cv": r6(cv, 2),
        "skewness": r6(g1), "kurtosis": r6(g2), "n_outliers": len(outliers),
    })

    result = {"scalars": s, "tables": tables, "graphs": graphs,
              "warnings": warnings}
    return finalize(result, "descriptive_stats", arr, checks, narrative)

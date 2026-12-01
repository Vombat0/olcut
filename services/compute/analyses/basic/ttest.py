"""Ölçüt — İki Örneklem t Testi (docs/spec/basic/04-two-sample-t.md).

Varsayılan **Welch** (eşit varyans varsayılmaz); pooled seçenek; Satterthwaite
df manuel formülle (§5.3). Etki büyüklüğü her zaman pooled SD paydalı Cohen's
d + Hedges' g (J düzeltmesi, pooled df). Kontroller: CTRL-MISSING,
CTRL-MIN-N, CTRL-NORM (her grup), CTRL-EQ-VAR (Levene median + varyans oranı),
CTRL-OUTLIER (grup bazlı Grubbs/Tukey).
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

import numpy as np
from scipy import stats as sps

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

_ALTERNATIVES = ("two-sided", "less", "greater")


def _d_label(d: Optional[float]) -> str:
    """Cohen (1988) etki büyüklüğü etiketi."""

    if d is None:
        return "bilinmiyor"
    a = abs(d)
    if a < 0.2:
        return "negligible"
    if a < 0.5:
        return "küçük"
    if a < 0.8:
        return "orta"
    return "büyük"


def _group_stats(arr: np.ndarray, name: str) -> Dict[str, float]:
    n = int(arr.size)
    mean = float(np.mean(arr))
    var = float(np.var(arr, ddof=1)) if n >= 2 else 0.0
    return {"name": name, "n": n, "mean": mean, "var": var,
            "std": math.sqrt(var), "se": math.sqrt(var / n) if n else 0.0}


def _norm_combined(x: np.ndarray, y: np.ndarray, names: List[str],
                   alpha: float) -> Check:
    """CTRL-NORM: her grup için batarya; durum = en kötü (spec §4)."""

    subs = [norm_check(g, alpha=alpha, group=nm) for g, nm in zip((x, y), names)]
    status = max((c.status for c in subs),
                 key=lambda st: {"pass": 0, "na": 0, "warn": 1, "fail": 2}[st])
    return Check(
        check="CTRL-NORM", status=status,
        evidence={"groups": {nm: c.evidence for nm, c in zip(names, subs)}},
        message_tr=" ".join(c.message_tr for c in subs),
        remedy_tr=" ".join(dict.fromkeys(c.remedy_tr for c in subs
                                         if c.status != "pass"))
        or "Normallik sağlanıyor; parametrik yöntemler uygundur.",
        weight=max(c.weight for c in subs),
    )


def _outlier_combined(groups: List[np.ndarray], names: List[str]) -> Check:
    """CTRL-OUTLIER: grup bazlı Grubbs + Tukey çitleri (atma, işaretle)."""

    flagged, parts = [], []
    for g, nm in zip(groups, names):
        g_stat, g_p = grubbs_test(g)
        outs = fence_outliers(g)
        if outs or (g_p is not None and g_p < 0.05):
            flagged.append(nm)
            parts.append(f"Grup {nm}: {len(outs)} aykırı değer (Grubbs "
                         f"p={p_display(g_p)})")
    status = CHECK_STATUS_WARN if flagged else CHECK_STATUS_PASS
    return Check(
        check="CTRL-OUTLIER", status=status,
        evidence={"flagged_groups": flagged,
                  "methods": ["Grubbs", "Tukey 1.5×IQR"]},
        message_tr=("; ".join(parts) + ". Değerler atılmadı." if flagged
                    else "Aykırı değer tespit edilmedi."),
        remedy_tr="Aykırı değerlerin nedenini (ölçüm hatası, özel neden) araştırın; "
                  "duyarlılık analizi yapın." if flagged else "Gerek yok.",
        weight=1 if flagged else 1,
    )


def two_sample_t(x, y, equal_var: Any = False, alpha: float = 0.05,
                 alternative: str = "two-sided",
                 ci_level: float = 0.95) -> Dict[str, Any]:
    """İki bağımsız grup ortalaması için t testi (04-two-sample-t).

    Parameters
    ----------
    x, y:
        Grup gözlemleri (NaN/Inf grup içinde listwise silinir).
    equal_var:
        ``False``/"welch" (varsayılan) | ``True``/"pooled" | "auto"
        (Levene p ≥ 0.05 → pooled, aksi Welch; şeffaf uyarı ile).
    alpha:
        Anlamlılık düzeyi.
    alternative:
        "two-sided" | "less" (μ₁<μ₂) | "greater" (μ₁>μ₂).
    ci_level:
        Farkın güven aralığı düzeyi.

    Her grupta n ≥ 2 gerekir; aksi ValueError. Etki büyüklüğü d her zaman
    pooled SD paydalıdır (meta-analiz standardı; spec §5.6).
    """

    if alternative not in _ALTERNATIVES:
        raise ValueError(f"Geçersiz alternative: {alternative!r}.")
    x_raw = np.asarray(x, dtype=np.float64).ravel()
    y_raw = np.asarray(y, dtype=np.float64).ravel()
    x_arr, n1_raw, n1, d1 = clean_1d(x_raw, "x")
    y_arr, n2_raw, n2, d2 = clean_1d(y_raw, "y")
    if n1 < 2 or n2 < 2:
        raise ValueError(
            f"Her grupta en az 2 gözlem gerekli (gelen: n1={n1}, n2={n2}).")

    warnings: List[str] = []
    if d1 + d2:
        warnings.append(f"{d1 + d2} eksik/geçersiz gözlem listwise silindi.")
    if n1 + n2 - 2 <= 2:
        warnings.append("Çok küçük örneklem: test gücü kritik derecede düşük.")

    names = ["1", "2"]
    g1, g2 = _group_stats(x_arr, "1"), _group_stats(y_arr, "2")
    diff = g1["mean"] - g2["mean"]
    var1, var2 = g1["var"], g2["var"]

    # ---- Levene (Brown-Forsythe; spec §5.8) ------------------------------ #
    try:
        levene_w, levene_p = (float(v) for v in sps.levene(x_arr, y_arr,
                                                           center="median"))
    except Exception:  # noqa: BLE001 — sabit grup vb.
        levene_w, levene_p = float("nan"), float("nan")
    min_var = min(var1, var2)
    var_ratio = (max(var1, var2) / min_var) if min_var > 0 else (
        float("inf") if max(var1, var2) > 0 else 1.0)

    # ---- Yöntem seçimi ---------------------------------------------------- #
    if isinstance(equal_var, str):
        mode = equal_var.lower()
    else:
        mode = "pooled" if equal_var else "welch"
    if mode == "auto":
        mode = "pooled" if (np.isfinite(levene_p) and levene_p >= 0.05) else "welch"
        warnings.append(f"Auto mod: Levene p={p_display(levene_p)} → "
                        f"{mode} kullanıldı.")
    if mode not in ("welch", "pooled"):
        raise ValueError(f"Geçersiz equal_var: {equal_var!r}.")

    both_const = var1 == 0.0 and var2 == 0.0
    t_stat: Optional[float] = None
    se_diff: Optional[float] = None
    sp2 = ((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2)  # pooled varyans
    df = float(n1 + n2 - 2)
    if both_const:
        warnings.append("Sıfır varyans: her iki grup sabit; t tanımsız "
                        "(SE=0). p = 1 (fark 0) / 0 (fark ≠ 0).")
        p_val = 1.0 if abs(diff) < 1e-15 else 0.0
        se_diff = 0.0
    else:
        if mode == "welch":
            v1, v2 = var1 / n1, var2 / n2
            se_diff = math.sqrt(v1 + v2)
            df_num = (v1 + v2) ** 2
            df_den = (v1 ** 2) / (n1 - 1) + (v2 ** 2) / (n2 - 1)
            df = float(df_num / df_den) if df_den > 0 else float(n1 + n2 - 2)
        else:
            se_diff = math.sqrt(sp2 * (1.0 / n1 + 1.0 / n2))
        if se_diff and se_diff > 0:
            t_stat = diff / se_diff
            if alternative == "two-sided":
                p_val = float(2.0 * sps.t.sf(abs(t_stat), df))
            elif alternative == "less":
                p_val = float(sps.t.cdf(t_stat, df))
            else:
                p_val = float(sps.t.sf(t_stat, df))
        else:  # tek grup sabit, diğer varyanssız olamaz (se>0); koruma dalı
            p_val = 1.0 if abs(diff) < 1e-15 else 0.0

    # ---- CI (fark) ---------------------------------------------------------- #
    a_ci = 1.0 - ci_level
    ci_low = ci_high = None
    if se_diff is not None:
        if alternative == "two-sided":
            tc = float(sps.t.isf(a_ci / 2.0, df))
            ci_low, ci_high = diff - tc * se_diff, diff + tc * se_diff
        elif alternative == "less":
            ci_high = diff + float(sps.t.isf(a_ci, df)) * se_diff
        else:
            ci_low = diff - float(sps.t.isf(a_ci, df)) * se_diff

    # ---- Etki büyüklüğü (daima pooled SD; spec §5.6) ----------------------- #
    sp = math.sqrt(sp2)
    d = diff / sp if sp > 0 else None
    df_pooled = n1 + n2 - 2
    j = 1.0 - 3.0 / (4.0 * df_pooled - 1.0)
    hedges_g = d * j if d is not None else None
    ci_d_low = ci_d_high = None
    if d is not None:
        tc = float(sps.t.isf(a_ci / 2.0, df_pooled))
        half = tc * math.sqrt((n1 + n2) / (n1 * n2) + d ** 2 / (2.0 * df_pooled))
        ci_d_low, ci_d_high = d - half, d + half

    # ---- checks ------------------------------------------------------------ #
    min_n_status = CHECK_STATUS_PASS  # n<2 yukarıda ValueError ile yakalanır
    mc = check_missing_data(np.concatenate([x_raw, y_raw]))
    mc.check = "CTRL-MISSING"  # kanonik spec ID (04-two-sample-t §4)
    checks: List[Check] = [
        mc,
        Check(check="CTRL-MIN-N", status=min_n_status,
              evidence={"n1": n1, "n2": n2, "required": 2},
              message_tr=f"Grup büyüklükleri yeterli (n1={n1}, n2={n2} ≥ 2).",
              remedy_tr="Gerek yok.", weight=1),
        _norm_combined(x_arr, y_arr, names, alpha),
    ]
    eq_status = status_from_p(levene_p if np.isfinite(levene_p) else None, alpha)
    if np.isfinite(var_ratio) and var_ratio > 10.0:
        eq_status = CHECK_STATUS_FAIL
    elif np.isfinite(var_ratio) and var_ratio > 4.0 and eq_status == CHECK_STATUS_PASS:
        eq_status = CHECK_STATUS_WARN
    eq_msgs = {
        CHECK_STATUS_PASS: f"Eşit varyans sağlanıyor (Levene p={p_display(levene_p)}, "
                           f"oran={var_ratio:.2f}).",
        CHECK_STATUS_WARN: f"Eşit varyans sınırda (Levene p={p_display(levene_p)}, "
                           f"oran={var_ratio:.2f}); Welch tercih edin.",
        CHECK_STATUS_FAIL: f"Eşit varyans reddediliyor (Levene p="
                           f"{p_display(levene_p)}, oran={var_ratio:.2f}). "
                           "Welch kullanın; pooled yanıltıcı olabilir.",
        "na": "Levene testi hesaplanamadı.",
    }
    checks.append(Check(
        check="CTRL-EQ-VAR", status=eq_status,
        evidence={"test": "Levene (median/Brown-Forsythe)",
                  "W": r6(levene_w), "p": r6(levene_p),
                  "df1": 1, "df2": n1 + n2 - 2,
                  "var_ratio": r6(var_ratio, 4) if np.isfinite(var_ratio) else "inf"},
        message_tr=eq_msgs.get(eq_status, ""),
        remedy_tr=("Welch t testi kullanın (varsayılan zaten Welch)."
                   if eq_status != CHECK_STATUS_PASS else
                   "Pooled t testi de kullanılabilirdi."),
        weight={"pass": 1, "warn": 2, "fail": 3, "na": 1}.get(eq_status, 1),
    ))
    checks.append(_outlier_combined([x_arr, y_arr], names))

    # ---- scalars ------------------------------------------------------------- #
    s: Dict[str, Dict] = {}
    for key, val, label, fmt in (
        ("n1", n1, "Grup 1 n", "%d"), ("n2", n2, "Grup 2 n", "%d"),
        ("n_raw", n1_raw + n2_raw, "Ham gözlem sayısı", "%d"),
        ("n_dropped", d1 + d2, "Silinen sayısı", "%d"),
        ("mean1", g1["mean"], "Grup 1 ortalaması", "%.6f"),
        ("mean2", g2["mean"], "Grup 2 ortalaması", "%.6f"),
        ("std1", g1["std"], "Grup 1 std (ddof=1)", "%.6f"),
        ("std2", g2["std"], "Grup 2 std (ddof=1)", "%.6f"),
        ("var1", var1, "Grup 1 varyans", "%.6f"),
        ("var2", var2, "Grup 2 varyans", "%.6f"),
        ("mean_diff", diff, "Ortalama fark (1-2)", "%.6f"),
        ("statistic", t_stat, "t istatistiği", "%.6f"),
        ("df", df, "Serbestlik derecesi", "%.6f"),
        ("p", p_val, "p-değeri", "%.6f"),
        ("se_diff", se_diff, "Fark standart hatası", "%.6f"),
        ("ci_low", ci_low, "Fark CI alt", "%.6f"),
        ("ci_high", ci_high, "Fark CI üst", "%.6f"),
        ("ci_level", ci_level, "CI düzeyi", "%.2f"),
        ("levene_statistic", levene_w, "Levene W", "%.6f"),
        ("levene_p", levene_p, "Levene p", "%.6f"),
        ("levene_df1", 1, "Levene df1", "%d"),
        ("levene_df2", n1 + n2 - 2, "Levene df2", "%d"),
        ("var_ratio", var_ratio if np.isfinite(var_ratio) else None,
         "Varyans oranı (max/min)", "%.4f"),
        ("effect_size", d, "Cohen's d (pooled SD)", "%.6f"),
        ("hedges_g", hedges_g, "Hedges' g", "%.6f"),
        ("ci_d_low", ci_d_low, "d CI alt", "%.6f"),
        ("ci_d_high", ci_d_high, "d CI üst", "%.6f"),
        ("alpha", alpha, "Anlamlılık düzeyi", "%.2f"),
    ):
        scalar_put(s, key, val, label, fmt)
    s["equal_var_used"] = {"value": mode, "label_tr": "Varyans yöntemi",
                           "format": "s"}
    s["effect_size_method"] = {"value": "pooled_sd",
                               "label_tr": "Etki büyüklüğü paydası", "format": "s"}
    s["effect_size_label"] = {"value": _d_label(d),
                              "label_tr": "Etki büyüklüğü etiketi", "format": "s"}
    s["p_display"] = {"value": p_display(p_val), "label_tr": "p gösterimi",
                      "format": "s"}
    s["alternative"] = {"value": alternative, "label_tr": "Alternatif hipotez",
                        "format": "s"}
    s["significant"] = {"value": bool(p_val < alpha),
                        "label_tr": "Anlamlı mı (p < α)", "format": "b"}

    # ---- tables / graphs ------------------------------------------------------ #
    def _ci_mean(g: Dict[str, float]) -> tuple:
        if g["n"] < 2 or g["se"] == 0:
            return None, None
        tc = float(sps.t.isf(a_ci / 2.0, g["n"] - 1))
        return g["mean"] - tc * g["se"], g["mean"] + tc * g["se"]

    ci1 = _ci_mean(g1)
    ci2 = _ci_mean(g2)
    f6 = "%.6f"
    tables = [
        table("group_summary", "Grup Özeti",
              [col("group", "Grup", "text"), col("n", "n", "integer"),
               col("mean", "Ortalama", "number", f6),
               col("std", "Std (ddof=1)", "number", f6),
               col("var", "Varyans", "number", f6),
               col("se", "SE", "number", f6),
               col("ci_low", "CI alt", "number", f6),
               col("ci_high", "CI üst", "number", f6)],
              [{"group": nm, "n": g["n"], "mean": r6(g["mean"]),
                "std": r6(g["std"]), "var": r6(g["var"]), "se": r6(g["se"]),
                "ci_low": r6(lo), "ci_high": r6(hi)}
               for nm, g, lo, hi in (("1", g1, ci1[0], ci1[1]),
                                     ("2", g2, ci2[0], ci2[1]))]),
        table("t_test", "t Testi",
              [col("method", "Yöntem", "text"), col("t", "t", "number", f6),
               col("df", "df", "number", f6), col("p", "p", "number", f6),
               col("p_display", "p (UI)", "text"),
               col("mean_diff", "Fark", "number", f6),
               col("se_diff", "SE", "number", f6),
               col("ci_low", "CI alt", "number", f6),
               col("ci_high", "CI üst", "number", f6),
               col("d", "Cohen's d", "number", f6),
               col("d_label", "d etiket", "text"),
               col("g", "Hedges' g", "number", f6),
               col("ci_d_low", "d CI alt", "number", f6),
               col("ci_d_high", "d CI üst", "number", f6)],
              [{"method": mode, "t": r6(t_stat), "df": r6(df), "p": r6(p_val),
                "p_display": p_display(p_val), "mean_diff": r6(diff),
                "se_diff": r6(se_diff), "ci_low": r6(ci_low),
                "ci_high": r6(ci_high), "d": r6(d), "d_label": _d_label(d),
                "g": r6(hedges_g), "ci_d_low": r6(ci_d_low),
                "ci_d_high": r6(ci_d_high)}]),
        table("variance_test", "Eşit Varyans Testi",
              [col("test", "Test", "text"), col("statistic", "W", "number", f6),
               col("df1", "df1", "integer"), col("df2", "df2", "integer"),
               col("p", "p", "number", f6), col("p_display", "p (UI)", "text"),
               col("var_ratio", "Varyans oranı", "text"),
               col("status", "Durum", "text")],
              [{"test": "Levene (median)", "statistic": r6(levene_w),
                "df1": 1, "df2": n1 + n2 - 2, "p": r6(levene_p),
                "p_display": p_display(levene_p),
                "var_ratio": ("inf" if not np.isfinite(var_ratio)
                              else f"{var_ratio:.4f}"),
                "status": eq_status}]),
    ]
    graphs = [graph("group_comparison", "error_bar", {
        "groups": [{"name": nm, "n": g["n"], "mean": r6(g["mean"]),
                    "ci_low": r6(lo), "ci_high": r6(hi)}
                   for nm, g, lo, hi in (("1", g1, ci1[0], ci1[1]),
                                         ("2", g2, ci2[0], ci2[1]))],
        "diff": {"estimate": r6(diff), "ci_low": r6(ci_low),
                 "ci_high": r6(ci_high)},
    })]

    # ---- narrative (T04-TWO-SAMPLE-T) --------------------------------------- #
    method_tr = ("Welch (eşit varyans varsayılmaz)" if mode == "welch"
                 else "Pooled (eşit varyans varsayılır)")
    paras = [
        f"İki örneklem t testi ({method_tr}): Grup 1 (n={n1}) vs Grup 2 "
        f"(n={n2}). Ortalama fark = {diff:.4f}. "
        f"t({df:.2f}) = {'-' if t_stat is None else f'{t_stat:.4f}'}, "
        f"p = {p_display(p_val)}."
    ]
    paras.append("Sonuç istatistiksel olarak anlamlı (p < α); iki grubun "
                 "ortalamaları farklı." if p_val < alpha else
                 "Sonuç anlamlı değil (p ≥ α); fark kanıtı yok.")
    if d is not None:
        paras.append(f"Etki büyüklüğü d = {d:.3f} → **{_d_label(d)}** "
                     f"(Hedges' g = {hedges_g:.3f}; payda pooled SD).")
    if ci_low is not None and ci_high is not None:
        contains = "içeriyor" if ci_low <= 0 <= ci_high else "içermiyor"
        paras.append(f"{ci_level:.0%} CI [{ci_low:.4f}, {ci_high:.4f}] 0 değerini "
                     f"{contains}.")
    if eq_status != CHECK_STATUS_PASS:
        paras.append("Eşit varyans varsayımı sorunlu; Welch yöntemi tercih "
                     "edilir (varsayılan zaten Welch).")
    narrative = simple_narrative("T04-TWO-SAMPLE-T", paras, {
        "method": mode, "t": r6(t_stat), "df": r6(df), "p": r6(p_val),
        "p_display": p_display(p_val), "mean_diff": r6(diff), "d": r6(d),
        "d_label": _d_label(d), "significant": p_val < alpha,
    })

    result = {"scalars": s, "tables": tables, "graphs": graphs,
              "warnings": warnings}
    return finalize(result, "two_sample_t",
                    np.concatenate([x_arr, y_arr]), checks, narrative)

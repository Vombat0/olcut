"""Ölçüt — Normallik Testleri (docs/spec/basic/02-normality.md).

Anderson-Darling (birincil, Stephens 1974 A²* + p formülleri §5.1 birebir),
Shapiro-Wilk (Royston, scipy), Ryan-Joiner (normal skorlar korelasyonu).
Kanok CTRL-NORM eşiği: p ≥ 0.05 pass, 0.01 ≤ p < 0.05 warn, p < 0.01 fail.
n < 8 → overall ``na`` + açıklama (AD gücü düşük); n < 3 → hata.
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
from scipy import stats as sps

from rules.assumptions import check_missing_data
from rules.check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

from ._common import (
    clean_1d,
    col,
    finalize,
    graph,
    norm_check,
    normality_battery,
    p_display,
    r6,
    scalar_put,
    simple_narrative,
    table,
)

PRIMARY_LABELS = {
    "anderson_darling": ("ad_statistic", "ad_p"),
    "shapiro_wilk": ("sw_statistic", "sw_p"),
    "ryan_joiner": ("rj_statistic", "rj_p"),
}
_STATUS_TR = {CHECK_STATUS_PASS: "sağlanıyor", CHECK_STATUS_WARN: "şüpheli (sınırda)",
              CHECK_STATUS_FAIL: "reddediliyor", CHECK_STATUS_NA: "değerlendirilemedi (n < 8)"}


def normality_test(values, alpha: float = 0.05,
                   method: str = "anderson_darling") -> Dict[str, Any]:
    """Normallik bataryası: AD + SW + RJ, kanok CTRL-NORM eşikleriyle.

    Parameters
    ----------
    values:
        Sayısal gözlem dizisi (NaN/Inf listwise silinir).
    alpha:
        Anlamlılık düzeyi (pass eşiği; warn eşiği sabit 0.01).
    method:
        Birincil test: "anderson_darling" (varsayılan) | "shapiro_wilk" |
        "ryan_joiner". Kullanılamazsa otomatik uygun birincile düşer.

    Dönüş: AnalysisResult sözlüğü; scalars'ta her testin istatistik/p ve
    overall_status; graphs'ta Q-Q verisi.
    """

    if method not in PRIMARY_LABELS:
        raise ValueError(f"Geçersiz method: {method!r}. Geçerli: "
                         f"{sorted(PRIMARY_LABELS)}")
    arr, n_raw, n_used, n_dropped = clean_1d(values, "values")
    if n_used < 3:
        raise ValueError("Minimum 3 gözlem gerekli (Shapiro-Wilk için).")

    warnings: List[str] = []
    if n_dropped:
        warnings.append(f"{n_dropped} eksik/geçersiz gözlem listwise silindi.")

    b = normality_battery(arr, alpha)
    if b["degenerate"]:
        warnings.append("Sıfır varyans: normallik tanımsızdır.")
    low_power = n_used < 8
    if low_power:
        warnings.append(
            f"Anderson-Darling için n={n_used} < 8; test gücü düşük — "
            "overall durum 'na' olarak raporlanır.")

    by = b["by"]
    primary = method if by[method]["available"] else b["primary"]
    if primary != method:
        warnings.append(f"Seçilen test '{method}' bu n için kullanılamıyor; "
                        f"'{primary}' birincil kabul edildi.")
    overall = CHECK_STATUS_NA if (low_power or b["overall_status"] == CHECK_STATUS_NA) \
        else b["overall_status"]

    # ---- scalars ---------------------------------------------------------- #
    s: Dict[str, Dict] = {}
    scalar_put(s, "n_raw", n_raw, "Ham gözlem sayısı", "%d")
    scalar_put(s, "n_used", n_used, "Kullanılan gözlem sayısı", "%d")
    scalar_put(s, "n_dropped", n_dropped, "Silinen sayısı", "%d")
    for test_name, (k_stat, k_p) in PRIMARY_LABELS.items():
        scalar_put(s, k_stat, by[test_name]["statistic"], f"{by[test_name]['label']} istatistiği")
        scalar_put(s, k_p, by[test_name]["p"], f"{by[test_name]['label']} p-değeri")
    s["overall_status"] = {"value": overall,
                           "label_tr": "Genel durum (pass/warn/fail/na)",
                           "format": "s"}
    s["consistency_warning"] = {"value": not b["consistent"],
                                "label_tr": "Testler arası tutarsızlık",
                                "format": "b"}
    s["primary_method"] = {"value": primary, "label_tr": "Birincil test",
                           "format": "s"}
    prim_stat_key, prim_p_key = PRIMARY_LABELS[primary]
    p_val = by[primary]["p"]
    if prim_stat_key in s:
        s["statistic"] = {"value": s[prim_stat_key]["value"],
                          "label_tr": "Birincil test istatistiği", "format": "%.4f"}
    if prim_p_key in s:
        s["p"] = {"value": s[prim_p_key]["value"], "label_tr": "Birincil p-değeri",
                  "format": "%.4f"}
    s["p_display"] = {"value": p_display(p_val), "label_tr": "p gösterimi",
                      "format": "s"}
    scalar_put(s, "alpha", alpha, "Anlamlılık düzeyi", "%.2f")

    # ---- tables / graphs ---------------------------------------------------- #
    test_rows = [{
        "test": t["label"], "statistic": r6(t["statistic"]), "p": r6(t["p"]),
        "p_display": p_display(t["p"]) if t["available"] else "-",
        "status": t["status"] if t["available"] else CHECK_STATUS_NA,
        "method": ("stephens_1974" if t["test"] == "anderson_darling"
                   else "royston_1992" if t["test"] == "shapiro_wilk"
                   else "blom_scores_royston_1993") if t["available"] else "-",
    } for t in b["tests"]]
    tables = [table("normality_tests", "Normallik Testleri",
                    [col("test", "Test", "text"),
                     col("statistic", "İstatistik", "number", "%.6f"),
                     col("p", "p-değeri", "number", "%.6f"),
                     col("p_display", "p (UI)", "text"),
                     col("status", "Durum", "text"),
                     col("method", "Yöntem", "text")],
                    test_rows)]

    order = np.sort(arr)
    qq_theo = sps.norm.ppf((np.arange(1, n_used + 1) - 0.5) / n_used)
    qq_rows = [{"theoretical": r6(t), "sample": r6(v)}
               for t, v in zip(qq_theo, order)]
    tables.append(table("qq_points", "Q-Q noktaları",
                        [col("theoretical", "Teorik kuantil", "number", "%.6f"),
                         col("sample", "Örnek kuantil", "number", "%.6f")],
                        qq_rows))
    graphs = [graph("qq_plot", "qq_plot", {"points": qq_rows})]

    # ---- checks --------------------------------------------------------------- #
    mc = check_missing_data(np.asarray(values, dtype=np.float64).ravel())
    mc.check = "CTRL-MISSING"  # kanonik spec ID (02-normality §4)
    checks: List[Check] = [
        mc,
        Check(
            check="CTRL-MIN-N",
            status=CHECK_STATUS_WARN if low_power else CHECK_STATUS_PASS,
            evidence={"n": n_used, "required": 3, "recommended": 8},
            message_tr=(
                f"n={n_used} < 8: AD testi gücü düşük; sonuç 'na' kabul edin."
                if low_power else f"n={n_used} ≥ 3; test yapılabilir."),
            remedy_tr=("Mümkünse n ≥ 8 toplayın; n < 8'de Shapiro-Wilk "
                       "birincil kabul edin." if low_power else "Gerek yok."),
            weight=1,
        ),
        norm_check(arr, alpha=alpha, force_na_below8=True),
        Check(
            check="CTRL-NORM-CONSISTENCY",
            status=CHECK_STATUS_PASS if b["consistent"] else CHECK_STATUS_WARN,
            evidence={t["test"]: r6(t["p"], 4) for t in b["tests"] if t["available"]},
            message_tr=(
                "Testler aynı yönde karar verdi." if b["consistent"] else
                "Testler arası tutarsızlık: "
                + ", ".join(f"{t['label']} p={p_display(t['p'])}"
                            for t in b["tests"] if t["available"])
                + f". Birincil ({by[primary]['label']}) esas alınır."),
            remedy_tr=("Aykırı değer ve çarpıklığı inceleyin; küçük n'de SW, "
                       "ağır kuyrukta AD daha güçlüdür."),
            weight=1 if not b["consistent"] else 1,
        ),
    ]

    # ---- narrative (T02-NORM) ---------------------------------------------- #
    paras = [
        f"n={n_used} için normallik bataryası çalıştırıldı. Birincil test "
        f"{by[primary]['label']} (p={p_display(p_val)}) → "
        f"**{_STATUS_TR[overall]}**."
    ]
    paras.append(" | ".join(
        f"{t['label']}: p={p_display(t['p'])}" for t in b["tests"] if t["available"]))
    if overall == CHECK_STATUS_PASS:
        paras.append("Normallik varsayımı destekleniyor; parametrik yöntemler "
                     "(t, ANOVA, Cp/Cpk) güvenle kullanılabilir.")
    elif overall == CHECK_STATUS_WARN:
        paras.append("Testlerden en az biri sınırda; parametrik testlerde "
                     "dikkatli olun, nonparametrik alternatifi değerlendirin.")
    elif overall == CHECK_STATUS_FAIL:
        paras.append("Normallik reddediliyor; parametrik sonuçlar yalnızca "
                     "referans. Veri dönüşümü veya nonparametrik yöntem önerilir.")
    else:
        paras.append("n < 8 olduğundan AD gücü düşük; normallik kararı 'na' — "
                     "Shapiro-Wilk referans alınabilir, n ≥ 8 önerilir.")
    if not b["consistent"]:
        paras.append("Not: testler arası tutarsızlık var; birincil test esas alındı.")
    narrative = simple_narrative("T02-NORM", paras, {
        "n_used": n_used, "primary": primary, "overall_status": overall,
        "p": r6(p_val), "p_display": p_display(p_val),
    })

    result = {"scalars": s, "tables": tables, "graphs": graphs,
              "warnings": warnings}
    return finalize(result, "normality_test", arr, checks, narrative)

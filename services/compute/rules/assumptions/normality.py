"""Normalite (normallik) kontrolü — Anderson-Darling testi.

n ≥ 30 olduğunda merkez limit teoremi (CLT) ile normallikten küçük sapmalar
tolere edilir (warn yerine pass), buna işlevde not düşülür.

Kaynak: NIST/SEMATECH e-Handbook, Ch. 6.3.4.2 (Anderson-Darling);
Montgomery, Introduction to Statistical Quality Control, 8. baskı.
"""

from __future__ import annotations

from typing import Optional

import numpy as np
from scipy import stats

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

ALPHA_DEFAULT = 0.05
N_THRESHOLD_DEFAULT = 30
CLT_WEIGHT_DROP = 1  # n ≥ 30 olduğunda fail→warn, warn→pass


def _ad_test(values: np.ndarray) -> tuple[float, float]:
    """Anderson-Darling testi; (istatistik, p) döner."""
    result = stats.anderson(values, dist="norm")
    # scipy'nin anderson fonksiyonu critical_values döner ama p-direkt yoktur.
    # Aşağıdaki yaklaşıma göre p tahmini yapılır (D'Agostino & Stephens approximasyonu).
    # Basitlik ve deterministiklik için scipy'nin critical_values üzerinden p aralığı:
    stat = float(result.statistic)
    crit = result.critical_values  # %15, %10, %5, %2.5, %1 için eşikler
    significance_levels = result.significance_level
    # p-değeri tahmini: hangi significanse level'in altına düştüğüne göre aralık.
    p = _estimate_p_from_critical(stat, crit, significance_levels)
    return stat, float(p)


def _estimate_p_from_critical(stat: float, crit: np.ndarray, levels: np.ndarray) -> float:
    """Kritik değerlere göre p-değeri aralık tahmini (deterministik)."""

    # crit sırası: [15%, 10%, 5%, 2.5%, 1%] (artan kritik değerler)
    # stat büyük → p küçük.
    if stat >= crit[-1]:  # %1 kritik değerinin üstünde
        return 0.005
    if stat >= crit[-2]:  # %2.5
        return 0.02
    if stat >= crit[-3]:  # %5
        return 0.04
    if stat >= crit[-4]:  # %10
        return 0.08
    if stat >= crit[-5]:  # %15
        return 0.14
    return 0.20  # %15'in altında


def check_normality(
    values,
    alpha: float = ALPHA_DEFAULT,
    n_threshold: int = N_THRESHOLD_DEFAULT,
) -> Check:
    """Verinin normal dağılıma uygunluğunu Anderson-Darling ile test eder.

    Parameters
    ----------
    values:
        Sayısal gözlem dizisi (NaN'ler çıkarıldıktan sonra kullanılır).
    alpha:
        Anlamlılık eşiği (varsayılan 0.05).
    n_threshold:
        CLT tolerans eşiği. n ≥ n_threshold olduğunda küçük sapmalar tolere edilir.

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        arr = np.asarray(values, dtype=np.float64)
        arr = arr[np.isfinite(arr)]
        n = int(arr.shape[0])

        if n < 8:
            return Check(
                check="normality",
                status=CHECK_STATUS_NA,
                evidence={"test": "Anderson-Darling", "n": n, "reason": "n < 8"},
                message_tr=(
                    f"Normallik testi için veri çok az (n={n}); en az 8 gözlem gerekir."
                ),
                remedy_tr="Daha fazla veri toplayın veya normallik varsayımını el ile gözden geçirin.",
                weight=0,
            )

        stat, p = _ad_test(arr)

        if p >= alpha:
            # Normal kabul edilir
            if n >= n_threshold:
                msg = (
                    f"Veri normal dağılıma uygun (AD istatistiği = {stat:.3f}, "
                    f"p = {_format_p(p)}). n={n} olduğunda CLT ile de güvenilirdir."
                )
            else:
                msg = (
                    f"Veri normal dağılıma uygun (AD istatistiği = {stat:.3f}, "
                    f"p = {_format_p(p)})."
                )
            return Check(
                check="normality",
                status=CHECK_STATUS_PASS,
                evidence={
                    "test": "Anderson-Darling",
                    "stat": round(stat, 4),
                    "p": round(p, 4),
                    "n": n,
                    "alpha": alpha,
                    "is_normal": True,
                    "clt_applies": n >= n_threshold,
                },
                message_tr=msg,
                remedy_tr="Normallik varsayımı sağlanıyor; parametrik analizlere devam edilebilir.",
                weight=1,
            )

        # Normal değil: p < alpha
        if n >= n_threshold:
            # CLT ile tolere edilebilir → warn
            msg = (
                f"Veride normallikten sapma tespit edildi (AD p = {_format_p(p)} < {alpha}), "
                f"ancak n={n} olduğunda merkez limit teoremi (CLT) bu sapmayı tolere eder."
            )
            return Check(
                check="normality",
                status=CHECK_STATUS_WARN,
                evidence={
                    "test": "Anderson-Darling",
                    "stat": round(stat, 4),
                    "p": round(p, 4),
                    "n": n,
                    "alpha": alpha,
                    "is_normal": False,
                    "clt_applies": True,
                    "clt_note": "n ≥ 30: CLT ile tolerable",
                },
                message_tr=msg,
                remedy_tr=(
                    "Büyük örneklem (n ≥ 30) nedeniyle CLT ile analiz devam edebilir; "
                    "isteğe bağlı olarak veri dönüşümü (Box-Cox) düşünülebilir."
                ),
                weight=1,
            )

        # Küçük örneklem ve normal değil → fail
        msg = (
            f"Veri normal dağılıma uymuyor (AD p = {_format_p(p)} < {alpha}, n={n}); "
            "parametrik test sonuçları güvenilir olmayabilir."
        )
        return Check(
            check="normality",
            status=CHECK_STATUS_FAIL,
            evidence={
                "test": "Anderson-Darling",
                "stat": round(stat, 4),
                "p": round(p, 4),
                "n": n,
                "alpha": alpha,
                "is_normal": False,
                "clt_applies": False,
            },
            message_tr=msg,
            remedy_tr=(
                "Veri dönüşümü (ör. Box-Cox, log) deneyin veya non-parametrik (dagılumsuz) "
                "teste geçin. Küçük örneklemde parametrik sonuçları dikkatle yorumlayın."
            ),
            weight=2,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="normality",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Normallik kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )


def _format_p(p: float) -> str:
    """p-değeri için sade Türkçe gösterim (p < 0.001 özel)."""
    if p < 0.001:
        return "p < 0,001"
    return f"p = {p:.3f}".replace(".", ",")

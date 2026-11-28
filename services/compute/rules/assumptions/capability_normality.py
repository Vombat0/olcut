"""Yeterlilik öncesi dağılım kontrolü (capability_normality).

Süreç yeterliliği (Cp/Cpk) hesaplanmadan önce Anderson-Darling testiyle
normallik kontrolü yapılır. Normal değilse Box-Cox / Johnson / non-normal
notu düşülür. capability.modülüne bağımlı olmaz, sadece seriyi alır.

Kaynak: docs/spec/spc/capability.md, Bölüm 2 (Normallik Ön Kontrolü).
"""

from __future__ import annotations

from typing import Optional

import numpy as np
from scipy import stats

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

ALPHA_DEFAULT = 0.05


def _ad_p_value(arr: np.ndarray) -> tuple[float, float]:
    """Anderson-Darling (istatistik, p-tahmini)."""
    result = stats.anderson(arr, dist="norm")
    stat = float(result.statistic)
    crit = np.asarray(result.critical_values, dtype=np.float64)
    levels = np.asarray(result.significance_level, dtype=np.float64)
    # p aralığı tahmini (deterministik)
    if stat >= crit[-1]:
        p = 0.005
    elif stat >= crit[-2]:
        p = 0.02
    elif stat >= crit[-3]:
        p = 0.04
    elif stat >= crit[-4]:
        p = 0.08
    elif stat >= crit[-5]:
        p = 0.14
    else:
        p = 0.20
    return stat, float(p)


def check_capability_normality(
    values,
    alpha: float = ALPHA_DEFAULT,
    allow_clt: bool = False,
    n_threshold: int = 30,
) -> Check:
    """Capability öncesi dağılımın normal olup olmadığını kontrol eder.

    Parameters
    ----------
    values:
        Sayısal gözlem dizisi (NaN'ler çıkarıldıktan sonra).
    alpha:
        Anlamlılık eşiği (0.05).
    allow_clt:
        True ise n ≥ n_threshold olduğunda normal olmasa da CLT ile warn (fail değil).
    n_threshold:
        CLT eşiği (30).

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
                check="capability_normality",
                status=CHECK_STATUS_NA,
                evidence={"test": "Anderson-Darling", "n": n},
                message_tr=(
                    f"Capability normallik ön kontrolü için veri çok az (n={n})."
                ),
                remedy_tr="Capability için en az 8, önerilen 30 gözlem toplayın.",
                weight=0,
            )

        stat, p = _ad_p_value(arr)
        is_normal = p >= alpha

        if is_normal:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = (
                f"Dağılım normal (AD p = {_fmt_p(p)}); standart Cp/Cpk/Pp/Ppk hesaplanabilir."
            )
            remedy = "Normallik sağlanıyor; standart yeterlilik indeksleri kullanılabilir."
            distribution_fit = "normal"
            transformation = "none"
        else:
            distribution_fit = "non_normal"
            transformation = "none"
            if allow_clt and n >= n_threshold:
                status = CHECK_STATUS_WARN
                weight = 2
                msg = (
                    f"Dağılım normal DEĞİL (AD p = {_fmt_p(p)} < {alpha}), ancak n={n} "
                    "için CLT ile tolerable."
                )
                remedy = (
                    "Büyük örneklemle standart indeksler dikkatle kullanılabilir; "
                    "isteğe bağlı Box-Cox / Johnson dönüşümü deneyin."
                )
            else:
                status = CHECK_STATUS_FAIL
                weight = 3
                msg = (
                    f"Dağılım normal DEĞİL (AD p = {_fmt_p(p)} < {alpha}, n={n}); "
                    "standart Cp/Cpk yanıltıcı olabilir."
                )
                remedy = (
                    "Box-Cox veya Johnson dönüşümü deneyin; başarısızsa non-parametrik "
                    "(percentil) yeterlilik yöntemi kullanın."
                )

        return Check(
            check="capability_normality",
            status=status,
            evidence={
                "test": "Anderson-Darling",
                "stat": round(stat, 4),
                "p": round(p, 4),
                "n": n,
                "alpha": alpha,
                "is_normal": is_normal,
                "distribution_fit": distribution_fit,
                "transformation": transformation,
                "clt_applies": bool(allow_clt and n >= n_threshold),
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="capability_normality",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Capability normallik ön kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )


def _fmt_p(p: float) -> str:
    if p < 0.001:
        return "p < 0,001"
    return f"p = {p:.3f}".replace(".", ",")

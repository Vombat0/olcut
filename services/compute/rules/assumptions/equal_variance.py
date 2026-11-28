"""Varyans omojenliği (equal_variance) kontrolü — Levene ve Bartlett testleri.

İki veya daha fazla grubun varyanslarının eşit olup olmadığı test edilir.
Levene: normallikten sapmalara dayanıklıdır (varsayılan tercih).
Bartlett: normal dağılım varsayımına daha hassastır, daha güçlüdür.

Kaynak: NIST/SEMATECH e-Handbook, Ch. 6.3.4.3 (Levene, Bartlett);
Montgomery Ch. 3.
"""

from __future__ import annotations

from typing import Optional

import numpy as np
from scipy import stats

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

ALPHA_DEFAULT = 0.05


def _clean_groups(groups: list[np.ndarray]) -> list[np.ndarray]:
    """NaN'leri temizle ve en az 2 elemanlı grupları döndür."""
    cleaned = []
    for g in groups:
        arr = np.asarray(g, dtype=np.float64)
        arr = arr[np.isfinite(arr)]
        if arr.size >= 2:
            cleaned.append(arr)
    return cleaned


def check_equal_variance(
    *groups,
    alpha: float = ALPHA_DEFAULT,
    prefer_levene: bool = True,
) -> Check:
    """Grubun varyans omojenliğini Levene ve Bartlett ile test eder.

    Parameters
    ----------
    *groups:
        İki veya daha fazla sayısal gözlem dizisi (her biri bir grup).
    alpha:
        Anlamlılık eşiği (varsayılan 0.05).
    prefer_levene:
        True ise Levene önder (dayanıklı), False ise Bartlett önder.

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        cleaned = _clean_groups(list(groups))
        k = len(cleaned)

        if k < 2:
            return Check(
                check="equal_variance",
                status=CHECK_STATUS_NA,
                evidence={"test": "Levene + Bartlett", "n_groups": k},
                message_tr="Varyans omojenliği testi için en az 2 grup gerekir.",
                remedy_tr="En az iki grup verisi girin.",
                weight=0,
            )

        n_per_group = [int(g.shape[0]) for g in cleaned]
        total_n = sum(n_per_group)

        # Levene testi (merkez = median, dayanıklı)
        try:
            levene_stat, levene_p = stats.levene(*cleaned, center="median")
        except Exception:
            levene_stat, levene_p = float("nan"), float("nan")

        # Bartlett testi (normalite varsayar)
        try:
            bartlett_stat, bartlett_p = stats.bartlett(*cleaned)
        except Exception:
            bartlett_stat, bartlett_p = float("nan"), float("nan")

        # Karar: prefer_levene ise Levene, aksi Bartlett; ikisi de fail ise fail.
        primary_stat = levene_stat if prefer_levene else bartlett_stat
        primary_p = levene_p if prefer_levene else bartlett_p
        primary_name = "Levene" if prefer_levene else "Bartlett"
        secondary_name = "Bartlett" if prefer_levene else "Levene"
        secondary_p = bartlett_p if prefer_levene else levene_p

        is_homogeneous = bool(primary_p >= alpha)
        secondary_agrees = bool(secondary_p >= alpha) if not np.isnan(secondary_p) else None

        if not np.isnan(primary_p) and is_homogeneous:
            if secondary_agrees is False:
                # Levene geçti ama Bartlett reddetti → warn (normallik şüphesi)
                status = CHECK_STATUS_WARN
                weight = 2
                msg = (
                    f"{primary_name} testi varyans omojenliğini destekliyor "
                    f"(p = {_fmt_p(primary_p)}), ancak {secondary_name} testi reddetti "
                    f"(p = {_fmt_p(secondary_p)}). Veri normal olmayabilir."
                )
                remedy = (
                    "Veri normaliyetini kontrol edin; normality fail ise Levene sonucuna güvenin."
                )
            else:
                status = CHECK_STATUS_PASS
                weight = 1
                msg = (
                    f"Varyanslar omojen (eşit) ({primary_name} p = {_fmt_p(primary_p)})."
                )
                remedy = "Varyans omijenliği varsayımı sağlanıyor; parametrik geçiş/teste devam edilebilir."
        else:
            # Varyans omijen değil
            if secondary_agrees is False:
                status = CHECK_STATUS_WARN
                weight = 2
            else:
                status = CHECK_STATUS_FAIL
                weight = 3
            msg = (
                f"Varyanslar omijen DEĞİL ({primary_name} p = {_fmt_p(primary_p)} < {alpha})."
            )
            remedy = (
                "Varyans omijenliği ihlali var. Welch t-testi gibi varyans eşitliği "
                "gerektirmeyen yöntemleri kullanın veya veri dönüşümü deneyin."
            )

        return Check(
            check="equal_variance",
            status=status,
            evidence={
                "test": f"{primary_name} + {secondary_name}",
                "primary": primary_name,
                "primary_stat": round(float(primary_stat), 4) if not np.isnan(primary_stat) else None,
                "primary_p": round(float(primary_p), 4) if not np.isnan(primary_p) else None,
                "secondary_p": round(float(secondary_p), 4) if not np.isnan(secondary_p) else None,
                "alpha": alpha,
                "n_groups": k,
                "n_per_group": n_per_group,
                "total_n": total_n,
                "is_homogeneous": is_homogeneous,
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="equal_variance",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Varyans omijenliği kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )


def _fmt_p(p: float) -> str:
    if p < 0.001:
        return "p < 0,001"
    return f"p = {p:.3f}".replace(".", ",")

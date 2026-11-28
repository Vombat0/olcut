"""Alt grup boyutu (subgroup_size) kontrolü — SPC minimum alt grup.

SPC kontrol kartları için minimum alt grup boyutu ve alt grup sayısı kontrol edilir.

Kaynak: docs/spec/spc/00-index.md (min_subgroups_limits=20, min_subgroups_capability=25);
docs/spec/spc/data-requirements.md, Bölüm 1.
"""

from __future__ import annotations

from typing import Optional, Sequence

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

MIN_SUBGROUPS_LIMITS_DEFAULT = 20
MIN_SUBGROUPS_CAPABILITY_DEFAULT = 25


def check_subgroup_size(
    subgroup_sizes: Sequence[int] | np.ndarray | None = None,
    n_subgroups: Optional[int] = None,
    subgroup_size: Optional[int] = None,
    purpose: str = "limits",  # "limits" | "capability"
) -> Check:
    """SPC için alt grup boyutu ve sayısını kontrol eder.

    Parameters
    ----------
    subgroup_sizes:
        Her alt grubun boyutu dizisi (I-MR için tek değer 1).
    n_subgroups:
        Toplam alt grup sayısı. Verilmezse subgroup_sizes uzunluğu kullanılır.
    subgroup_size:
        Tek (sabit) alt grup boyutu (I-MR = 1).
    purpose:
        "limits" (kontrol limitleri) veya "capability" (yeterlilik).

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        if n_subgroups is None:
            if subgroup_sizes is not None:
                n_subgroups = int(len(subgroup_sizes))
            else:
                n_subgroups = 0

        n_subgroups = int(n_subgroups)

        # Minimum alt grup sayısı eşiği
        if purpose == "capability":
            min_subgroups = MIN_SUBGROUPS_CAPABILITY_DEFAULT
        else:
            min_subgroups = MIN_SUBGROUPS_LIMITS_DEFAULT

        # Alt grup boyutu bilgisi
        sizes_arr: list[int] = []
        if subgroup_sizes is not None:
            sizes_arr = [int(s) for s in subgroup_sizes if s is not None]
        elif subgroup_size is not None:
            sizes_arr = [int(subgroup_size)] * max(1, n_subgroups)

        avg_size = float(np.mean(sizes_arr)) if sizes_arr else 0.0
        min_size = int(min(sizes_arr)) if sizes_arr else 0

        # Karar: öncelik alt grup sayısı
        if n_subgroups == 0:
            status = CHECK_STATUS_NA
            weight = 0
            msg = "Alt grup bilgisi yok; alt grup boyutu kontrolü atlandı."
            remedy = "Alt grup verisi girin."
        elif n_subgroups < min_subgroups:
            if n_subgroups >= max(5, int(0.5 * min_subgroups)):
                status = CHECK_STATUS_WARN
                weight = 2
            else:
                status = CHECK_STATUS_FAIL
                weight = 3
            msg = (
                f"Alt grup sayısı yetersiz (n_alt_grup = {n_subgroups}, önerilen ≥ {min_subgroups}); "
                f"{purpose} sınırları güvenilir olmayabilir."
            )
            remedy = (
                f"En az {min_subgroups} alt grup toplayın (AIAG: 20-25 alt grup, 100+ gözlem)."
            )
        else:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = f"Alt grup sayısı yeterli (n_alt_grup = {n_subgroups}, ≥ {min_subgroups})."
            remedy = "Alt grup sayısı yeterli; kontrol limitleri hesaplanabilir."

        # Alt grup boyutu notu (n=1 I-MR özel)
        size_note = ""
        if sizes_arr:
            if min_size == 1:
                size_note = " (n = 1 → I-MR kartı)"
            elif min_size < 2:
                size_note = " (alt grup boyutu çok düşük)"

        if size_note:
            msg += size_note

        return Check(
            check="subgroup_size",
            status=status,
            evidence={
                "n_subgroups": n_subgroups,
                "min_subgroups_required": min_subgroups,
                "purpose": purpose,
                "subgroup_sizes": sizes_arr[:20] if sizes_arr else [],
                "avg_subgroup_size": round(avg_size, 2),
                "min_subgroup_size": min_size,
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="subgroup_size",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Alt grup boyutu kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

"""Sabit sütun (constant_column) kontrolü — varyans sıfır.

Tüm değerler aynıysa analiz anlamsızdır (bölme-sıfıra neden olabilir).

Kaynak: Genel istatistiksel analiz primipleri; Montgomery Ch. 2.
"""

from __future__ import annotations

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS


def check_constant_column(values) -> Check:
    """Sütunun tüm değerlerinin eşit (varyans sıfır) olup olmadığını kontrol eder.

    Parameters
    ----------
    values:
        Sayısal gözlem dizisi (NaN'ler çıkarıldıktan sonra).

    Returns
    -------
    Check
        status: pass / fail / na
    """

    try:
        arr = np.asarray(values, dtype=np.float64)
        arr = arr[np.isfinite(arr)]
        n = int(arr.shape[0])

        if n == 0:
            return Check(
                check="constant_column",
                status=CHECK_STATUS_NA,
                evidence={"n": 0},
                message_tr="Veri yok; sabit sütun kontrolü yapılamadı.",
                remedy_tr="Geçerli sayısal veri girin.",
                weight=0,
            )

        unique_vals = np.unique(arr)
        n_unique = int(unique_vals.shape[0])
        variance = float(np.var(arr, ddof=1)) if n > 1 else 0.0
        std = float(np.std(arr, ddof=1)) if n > 1 else 0.0

        if n_unique == 1:
            status = CHECK_STATUS_FAIL
            weight = 3
            msg = (
                f"Sütun sabit (tüm {n} değer aynı = {unique_vals[0]}); varyans = 0."
            )
            remedy = (
                "Sabit sütun analizde değişkenlik taşımayacağından atılmalı veya "
                "değişkenlik taşıyan bir sütun kullanılmalı."
            )
        elif variance < 1e-12:
            # Nümerik olarak sıfır (floating point tolerance)
            status = CHECK_STATUS_FAIL
            weight = 3
            msg = (
                f"Sütun nümerik olarak sabit (varyans ≈ 0, {n_unique} benzersiz değer)."
            )
            remedy = "Nümerik sabit sütun; analizden çıkarılması önerilir."
        else:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = f"Sütun sabit değil (benzersiz değer = {n_unique}, varyans = {variance:.6g})."
            remedy = "Değişkenlik taşıyan sütun; analizde kullanılabilir."

        return Check(
            check="constant_column",
            status=status,
            evidence={
                "n": n,
                "n_unique": n_unique,
                "variance": round(variance, 10),
                "std": round(std, 10),
                "is_constant": n_unique == 1 or variance < 1e-12,
                "unique_value": float(unique_vals[0]) if n_unique == 1 else None,
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="constant_column",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Sabit sütun kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

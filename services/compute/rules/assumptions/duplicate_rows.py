"""Tekrar eden satır (duplicate_rows) kontrolü — tekrar oranı.

Aynı satırların (gözlemlerin) veri setindeki oranını hesaplar. Yüksek tekrar oranı
örneklemi temsil etmez ve ağırlıklı tahminleri saplayabilir.

Kaynak: Genel veri kalitesi primipleri; Montgomery Ch. 2.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

DUPLICATE_WARN_PCT = 5.0   # %5 üzeri uyarı
DUPLICATE_FAIL_PCT = 20.0  # %20 üzeri fail


def check_duplicate_rows(rows: Sequence[Sequence[object] | np.ndarray]) -> Check:
    """Tekrar eden satır oranını hesaplar.

    Parameters
    ----------
    rows:
        2D veri dizisi (her satır bir gözlem). NaN'ler olduğu gibi karşılaştırılır.

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        if rows is None:
            return Check(
                check="duplicate_rows",
                status=CHECK_STATUS_NA,
                evidence={"total": 0, "duplicates": 0, "duplicate_pct": 0.0},
                message_tr="Veri yok; tekrar satır kontrolü yapılamadı.",
                remedy_tr="Geçerli veri girin.",
                weight=0,
            )

        arr = np.asarray(rows, dtype=object)
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)

        n = int(arr.shape[0])
        if n == 0:
            return Check(
                check="duplicate_rows",
                status=CHECK_STATUS_NA,
                evidence={"total": 0, "duplicates": 0, "duplicate_pct": 0.0},
                message_tr="Veri yok; tekrar satır kontrolü yapılamadı.",
                remedy_tr="Geçerli veri girin.",
                weight=0,
            )

        # Satırları hashlenebilir demete çevir
        tuples = [tuple(str(v) for v in row) for row in arr]
        unique_tuples = set(tuples)
        n_unique = len(unique_tuples)
        n_duplicates = n - n_unique
        duplicate_pct = round(n_duplicates / n * 100.0, 2)

        if n_duplicates == 0:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = "Tekrar eden satır yok; tüm gözlemler benzersiz."
            remedy = "Tekrar yok; işleme devam edilebilir."
        elif duplicate_pct < DUPLICATE_WARN_PCT:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = (
                f"Tekrar eden satır oranı düşük ({duplicate_pct}%, {n_duplicates}/{n}); "
                "etkisi minimal."
            )
            remedy = "Tekrar oranı düşük; opsiyonel olarak çıkarılabilir."
        elif duplicate_pct < DUPLICATE_FAIL_PCT:
            status = CHECK_STATUS_WARN
            weight = 2
            msg = (
                f"Tekrar eden satır oranı orta ({duplicate_pct}%, {n_duplicates}/{n}); "
                "temsil edicilik dikkatle değerlendirilmeli."
            )
            remedy = (
                "Tekrar eden satırları inceleyin (giriş hatası mı, gerçek tekrarlanma mı?). "
                "Gerektiğinde kaldırarak tekrarlayın."
            )
        else:
            status = CHECK_STATUS_FAIL
            weight = 3
            msg = (
                f"Tekrar eden satır oranı yüksek ({duplicate_pct}%, {n_duplicates}/{n}); "
                "örneklem temsil etmiyor olabilir."
            )
            remedy = (
                "Tekrar eden satırları temizleyin veya benzersiz gözlemlerle analiz tecrübesini "
                "tekrarlayın; sonuçları karşılaştırın."
            )

        return Check(
            check="duplicate_rows",
            status=status,
            evidence={
                "total": n,
                "unique": n_unique,
                "duplicates": n_duplicates,
                "duplicate_pct": duplicate_pct,
                "threshold_warn": DUPLICATE_WARN_PCT,
                "threshold_fail": DUPLICATE_FAIL_PCT,
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="duplicate_rows",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Tekrar eden satır kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

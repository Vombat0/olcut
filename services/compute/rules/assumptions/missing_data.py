"""Eksik veri (missing_data) kontrolü — eksik oranı ve etkisi.

NaN / None / boş hücrelerin yüzdesini hesaplar ve analiz üzerindeki etkiyi sınıflandırır.

Kaynak: docs/spec/spc/data-requirements.md, Bölüm 4 (Eksik Veri);
Rubin (1987) Missing Data.
"""

from __future__ import annotations

from typing import Optional

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

# Eksik oran eşikleri (yüzde olarak)
MISSING_WARN_PCT = 5.0   # %5 üzeri uyarı
MISSING_FAIL_PCT = 20.0  # %20 üzeri fail


def check_missing_data(values) -> Check:
    """Girdi dizisindeki eksik (NaN/None) değer oranını hesaplar.

    Parameters
    ----------
    values:
        Gözlem dizisi (sayısal veya nesne; NaN/None/"" sayılır).

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        arr = np.asarray(values, dtype=object)
        n = int(arr.shape[0])

        if n == 0:
            return Check(
                check="missing_data",
                status=CHECK_STATUS_NA,
                evidence={"total": 0, "missing": 0, "missing_pct": 0.0},
                message_tr="Veri yok; eksik veri oranı hesaplanamadı.",
                remedy_tr="Geçerli veri girin.",
                weight=0,
            )

        missing = 0
        for v in arr:
            if v is None:
                missing += 1
                continue
            try:
                f = float(v)
                if np.isnan(f) or np.isinf(f):
                    missing += 1
            except (TypeError, ValueError):
                # Sayısal olmayan ama boş olmayan değer → eksik sayılmaz (kategorik olabilir)
                s = str(v).strip()
                if s == "" or s.lower() in ("nan", "n/a", "na", "-", "null", "none"):
                    missing += 1

        missing_pct = round(missing / n * 100.0, 2)

        if missing == 0:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = "Eksik değer yok; veri tam."
            remedy = "Eksik veri yok; işleme devam edilebilir."
        elif missing_pct < MISSING_WARN_PCT:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = (
                f"Eksik değer oranı düşük ({missing_pct}%, {missing}/{n}); analiz etkisi minimal."
            )
            remedy = "Eksik değerler düşük oranda; silme veya doldurma opsiyoneldir."
        elif missing_pct < MISSING_FAIL_PCT:
            status = CHECK_STATUS_WARN
            weight = 2
            msg = (
                f"Eksik değer oranı orta ({missing_pct}%, {missing}/{n}); sonuçlar dikkatle yorumlanmalı."
            )
            remedy = (
                "Eksik değerleri inceleyin. İsteğe bağlı olarak satır silme (listwise) veya "
                "doldurma (imputation) uygulayın; etkisini raporlayın."
            )
        else:
            status = CHECK_STATUS_FAIL
            weight = 3
            msg = (
                f"Eksik değer oranı yüksek ({missing_pct}%, {missing}/{n}); sonuç güvenilir olmayabilir."
            )
            remedy = (
                "Veri kaynağını gözden geçirin. Eksik veri %20'nin üzerindese analiz sonuçları "
                "güvenilir değildir; daha fazla veri toplanmalı."
            )

        return Check(
            check="missing_data",
            status=status,
            evidence={
                "total": n,
                "missing": missing,
                "missing_pct": missing_pct,
                "threshold_warn": MISSING_WARN_PCT,
                "threshold_fail": MISSING_FAIL_PCT,
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="missing_data",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Eksik veri kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

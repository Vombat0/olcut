"""Bağımsızlık ipucu (independence_note) — oto-korelasyon / Durbin-Watson.

Zaman sıralı veride ardışık gözlemler arasındaki korelasyonu kontrol eder.
Durbin-Watson istatistiği 2'ye yakınsa bağımsızlık kabul edilir.

Kaynak: Durbin & Watson (1950, 1951); NIST/SEMATECH e-Handbook, Ch. 6.3.4;
Montgomery Ch. 11.
"""

from __future__ import annotations

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

DW_LOWER_DEFAULT = 1.5
DW_UPPER_DEFAULT = 2.5


def check_independence_note(values, lag: int = 1) -> Check:
    """Ardışık gözlemler arasındaki otomatik korelasyonu ve Durbin-Watson'u hesaplar.

    Parameters
    ----------
    values:
        Zaman sıralı sayısal gözlem dizisi (NaN'ler çıkarıldıktan sonra).
    lag:
        Gecikme (lag) değeri, varsayılan 1.

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        arr = np.asarray(values, dtype=np.float64)
        arr = arr[np.isfinite(arr)]
        n = int(arr.shape[0])

        if n < max(8, lag + 4):
            return Check(
                check="independence_note",
                status=CHECK_STATUS_NA,
                evidence={"test": "Durbin-Watson / lag-1 correlation", "n": n, "lag": lag},
                message_tr=(
                    f"Bağımsızlık ipucu için veri yetersiz (n={n}, lag={lag})."
                ),
                remedy_tr="Daha fazla zaman sıralı veri toplayın.",
                weight=0,
            )

        # Lag-1 otomatik korelasyon (veya belirtilen lag)
        y = arr[lag:]
        x = arr[:-lag]
        if len(x) < 2:
            return Check(
                check="independence_note",
                status=CHECK_STATUS_NA,
                evidence={"test": "lag-" + str(lag) + " correlation", "n": n},
                message_tr="Lag penceresinden sonra veri kalmadı.",
                remedy_tr="Daha uzun seri veya daha küçük lag kullanın.",
                weight=0,
            )

        x_mean = float(np.mean(x))
        y_mean = float(np.mean(y))
        x_std = float(np.std(x, ddof=1)) if len(x) > 1 else 0.0
        y_std = float(np.std(y, ddof=1)) if len(y) > 1 else 0.0

        if x_std == 0 or y_std == 0:
            autocorr = 0.0
        else:
            autocorr = float(np.mean((x - x_mean) * (y - y_mean))) / (x_std * y_std)
            autocorr = max(-1.0, min(1.0, autocorr))

        # Durbin-Watson (yaklaşık: DW ≈ 2(1 - r) lag-1 için)
        dw = 2.0 * (1.0 - autocorr)

        # Karar
        if DW_LOWER_DEFAULT <= dw <= DW_UPPER_DEFAULT:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = (
                f"Bağımsızlık varsayımı kabul edilebilir (Durbin-Watson = {dw:.3f}, "
                f"lag-{lag} korelasyon = {autocorr:.3f})."
            )
            remedy = "Gözlemler arasında önemli oto-korelasyon yok; bağımsızlık varsayımı sağlanıyor."
        elif (DW_LOWER_DEFAULT - 0.3) <= dw <= (DW_UPPER_DEFAULT + 0.3) or abs(autocorr) < 0.2:
            status = CHECK_STATUS_WARN
            weight = 2
            direction = "pozitif" if autocorr > 0 else "negatif"
            msg = (
                f"Hafif oto-korelasyon şüphesi var (DW = {dw:.3f}, lag-{lag} korelasyon = {autocorr:.3f}, {direction})."
            )
            remedy = (
                "Oto-korelasyon düşük. Durum düşükse analiz devam edebilir; yüksekse "
                "seri fark alma veya GENERALİZED least squares düşünün."
            )
        else:
            status = CHECK_STATUS_FAIL
            weight = 3
            direction = "pozitif" if autocorr > 0 else "negatif"
            msg = (
                f"Önemli oto-korelasyon tespit edildi (DW = {dw:.3f}, lag-{lag} korelasyon = {autocorr:.3f}, {direction}); "
                "gözlemler bağımsız değil."
            )
            remedy = (
                "Bağımsızlık varsayımı ihlalı var. Seri fark alma, Daly-Watson düzeltmesi veya "
                "zaman serisi modeli (ARIMA) düşünün. Standart parametrik testler geçersiz olabilir."
            )

        return Check(
            check="independence_note",
            status=status,
            evidence={
                "test": "Durbin-Watson / lag-" + str(lag) + " autocorrelation",
                "lag": lag,
                "n": n,
                "autocorrelation": round(autocorr, 4),
                "durbin_watson": round(dw, 4),
                "dw_lower": DW_LOWER_DEFAULT,
                "dw_upper": DW_UPPER_DEFAULT,
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="independence_note",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Bağımsızlık ipucu kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

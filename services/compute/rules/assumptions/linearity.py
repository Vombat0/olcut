"""Doğrusallık (linearity) kontrolü — residual vs fitted eğilim.

Regresyon residuallerinin tahmin değerlerindeki sistematik eğilimini kontrol eder.
Eğilim varsa doğrusallık ihlali vardır.

Kaynak: Montgomery, Peck & Vining, Ch. 3 (Residual Analysis);
NIST/SEMATECH e-Handbook, Ch. 6.3.2.
"""

from __future__ import annotations

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

TREND_PVALUE_ALPHA = 0.05


def check_linearity(X, y, trend_alpha: float = TREND_PVALUE_ALPHA) -> Check:
    """Residual vs fitted değerler arasındaki sistematik eğilimi test eder.

    Parameters
    ----------
    X:
        2D özellik matrisi (n × p).
    y:
        1D hedef vektörü (n,).
    trend_alpha:
        Eğilim testi anlamlılık eşiği (varsayılan 0.05).

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        X_arr = np.asarray(X, dtype=np.float64)
        y_arr = np.asarray(y, dtype=np.float64).ravel()

        if X_arr.ndim == 1:
            X_arr = X_arr.reshape(-1, 1)

        valid = np.all(np.isfinite(X_arr), axis=1) & np.isfinite(y_arr)
        X_arr = X_arr[valid]
        y_arr = y_arr[valid]

        n, p = X_arr.shape

        if n < p + 3:
            return Check(
                check="linearity",
                status=CHECK_STATUS_NA,
                evidence={"n": n, "n_features": p},
                message_tr=(
                    f"Doğrusallık testi için veri yetersiz (n={n}, özellik={p})."
                ),
                remedy_tr="Daha fazla gözlem veya daha az özellik kullanın.",
                weight=0,
            )

        # OLS
        X_aug = np.column_stack([np.ones(n), X_arr])
        beta = np.linalg.pinv(X_aug) @ y_arr
        y_hat = X_aug @ beta
        residuals = y_arr - y_hat

        # Residual üzerinde fitted değerlere doğru basit lineer trend (korelasyon)
        x = y_hat
        y_res = residuals
        x_mean = float(np.mean(x))
        y_mean = float(np.mean(y_res))
        x_std = float(np.std(x, ddof=1)) if n > 1 else 0.0
        y_std = float(np.std(y_res, ddof=1)) if n > 1 else 0.0

        if x_std == 0 or y_std == 0:
            trend_r = 0.0
            trend_p = 1.0
        else:
            trend_r = float(np.mean((x - x_mean) * (y_res - y_mean))) / (x_std * y_std)
            trend_r = max(-1.0, min(1.0, trend_r))
            # r için p-değeri (t testi, df = n-2)
            df = n - 2
            if df <= 0:
                trend_p = 1.0
            else:
                t_stat = trend_r * np.sqrt(df / max(1e-12, 1.0 - trend_r ** 2))
                # iki tarafalı p (yaklaşık, t dağılımı yoksa normal aproximasyonu)
                # Basit ve deterministik: t'yi normal CDF ile p'ye çevir (yaklaşık)
                from math import erf, sqrt

                z = abs(t_stat) / sqrt(2.0)  # approximation
                trend_p = float(2.0 * (1.0 - 0.5 * (1.0 + erf(z))))

        # Karar
        if trend_p >= trend_alpha:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = (
                f"Doğrusallık varsayımı sağlanıyor (residual-fitted korelasyon = {trend_r:.3f}, "
                f"p = {_fmt_p(trend_p)}); sistematik eğilim yok."
            )
            remedy = "Doğrusallık varsayımı sağlanıyor; regresyona devam edilebilir."
        else:
            direction = "pozitif" if trend_r > 0 else "negatif"
            if abs(trend_r) >= 0.5:
                status = CHECK_STATUS_FAIL
                weight = 3
            else:
                status = CHECK_STATUS_WARN
                weight = 2
            msg = (
                f"Doğrusallık ihlali şüphesi var (residual-fitted korelasyon = {trend_r:.3f}, "
                f"{direction} eğilim, p = {_fmt_p(trend_p)} < {trend_alpha})."
            )
            remedy = (
                "Doğrusal olmayan ilişki olabilir. Polynom terimi, log dönüşümü veya "
                "doğrusal olmayan model düşünün."
            )

        return Check(
            check="linearity",
            status=status,
            evidence={
                "n": n,
                "n_features": p,
                "trend_correlation": round(trend_r, 4),
                "trend_p": round(trend_p, 4),
                "alpha": trend_alpha,
                "direction": "pozitif" if trend_r > 0 else ("negatif" if trend_r < 0 else "yok"),
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="linearity",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Doğrusallık kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )


def _fmt_p(p: float) -> str:
    if p < 0.001:
        return "p < 0,001"
    return f"p = {p:.3f}".replace(".", ",")

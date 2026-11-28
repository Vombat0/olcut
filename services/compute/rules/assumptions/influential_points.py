"""Etkili noktalar (influential_points) kontrolü — Cook's mesafesi ve leverage.

Regresyon modelinde modeli aşırı etkileyen gözlemleri tespit eder.
Cook's mesafesi > 1 etkili nokta olarak işaretlenir.

Kaynak: Cook (1977); Belsley, Kuh & Welsch (1980);
NIST/SEMATECH e-Handbook, Ch. 6.3.2.
"""

from __future__ import annotations

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

COOK_THRESHOLD = 1.0


def _ols_fit(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """OLS regresyon: (katsayılar, fitted değerler, residual standart sapması)."""
    X_aug = np.column_stack([np.ones(X.shape[0]), X])
    beta = np.linalg.pinv(X_aug) @ y
    y_hat = X_aug @ beta
    residuals = y - y_hat
    dof = max(1, X_aug.shape[0] - X_aug.shape[1])
    mse = float(np.sum(residuals ** 2)) / dof
    return beta, y_hat, mse


def check_influential_points(X, y, cook_threshold: float = COOK_THRESHOLD) -> Check:
    """Cook's mesafesi ve leverage ile etkili noktaları tespit eder.

    Parameters
    ----------
    X:
        2D özellik matrisi (n × p).
    y:
        1D hedef vektörü (n,).
    cook_threshold:
        Cook's mesafesi eşiği (varsayılan 1.0).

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

        # Satır bazlı NaN temizliği (X ve y eş zamanlı)
        valid = np.all(np.isfinite(X_arr), axis=1) & np.isfinite(y_arr)
        X_arr = X_arr[valid]
        y_arr = y_arr[valid]

        n, p = X_arr.shape

        if n < p + 3:
            return Check(
                check="influential_points",
                status=CHECK_STATUS_NA,
                evidence={"n": n, "n_features": p},
                message_tr=(
                    f"Etkili nokta testi için veri yetersiz (n={n}, özellik={p})."
                ),
                remedy_tr="Daha fazla gözlem veya daha az özellik kullanın.",
                weight=0,
            )

        # OLS
        X_aug = np.column_stack([np.ones(n), X_arr])
        beta = np.linalg.pinv(X_aug) @ y_arr
        y_hat = X_aug @ beta
        residuals = y_arr - y_hat
        dof = max(1, n - X_aug.shape[1])
        mse = float(np.sum(residuals ** 2)) / dof
        if mse == 0:
            mse = 1e-12

        # Hat matrisi: H = X (X'X)^-1 X'
        try:
            H = X_aug @ np.linalg.pinv(X_aug.T @ X_aug) @ X_aug.T
        except np.linalg.LinAlgError:
            H = X_aug @ np.linalg.pinv(X_aug.T @ X_aug + 1e-10 * np.eye(X_aug.shape[1])) @ X_aug.T

        leverage = np.diag(H)  # h_ii
        # Cook's mesafesi: D_i = r_i^2 / (p * MSE) * h_i / (1 - h_i)^2
        p_param = X_aug.shape[1]  # intercept dahil
        with np.errstate(divide="ignore", invalid="ignore"):
            cook = (residuals ** 2) / (p_param * mse) * (leverage / (1.0 - leverage) ** 2)
        cook = np.nan_to_num(cook, nan=0.0, posinf=float("inf"), neginf=0.0)

        cook_indices = [int(i) for i in np.where(cook > cook_threshold)[0]]
        leverage_threshold = 3.0 * p_param / n
        leverage_indices = [int(i) for i in np.where(leverage > leverage_threshold)[0]]

        n_cook = len(cook_indices)
        n_lev = len(leverage_indices)

        if n_cook == 0 and n_lev == 0:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = (
                f"Etkili nokta tespit edilmedi (max Cook = {float(np.max(cook)):.3f}, "
                f"max leverage = {float(np.max(leverage)):.3f})."
            )
            remedy = "Etkili nokta yok; regresyon sonuçları güvenilir."
        elif n_cook > 0:
            status = CHECK_STATUS_WARN if n_cook <= max(1, int(0.05 * n)) else CHECK_STATUS_FAIL
            weight = 2 if status == CHECK_STATUS_WARN else 3
            idx_tr = ", ".join(str(i + 1) for i in cook_indices[:8])
            more = "" if len(cook_indices) <= 8 else f" ve {len(cook_indices) - 8} daha"
            msg = (
                f"{n_cook} etkili gözlem var (Cook's mesafesi > {cook_threshold}, "
                f"satır {idx_tr}{more})."
            )
            remedy = (
                "Etkili noktaları inceleyin (giriş hatası mı, gerçek özel neden mi?). "
                "Güvenilir değilse modeli hatalı gözlemler hariç yeniden kurun ve karşılaştırın."
            )
        else:
            # Sadece leverage yüksek, Cook düşük
            status = CHECK_STATUS_WARN
            weight = 2
            msg = (
                f"{n_lev} yüksek-leverage noktası var (eşik = {leverage_threshold:.3f}), "
                "ama Cook's mesafesi eşiği aşılamadı."
            )
            remedy = "Yüksek-leverage noktalar gözden geçirilsin; model hassasiyeti değerlendirilsin."

        return Check(
            check="influential_points",
            status=status,
            evidence={
                "n": n,
                "n_features": p,
                "cook_threshold": cook_threshold,
                "cook_values": [round(float(v), 4) for v in cook],
                "cook_indices": cook_indices,
                "n_cook": n_cook,
                "leverage": [round(float(v), 4) for v in leverage],
                "leverage_indices": leverage_indices,
                "n_leverage": n_lev,
                "leverage_threshold": round(leverage_threshold, 4),
                "max_cook": round(float(np.max(cook)), 4),
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="influential_points",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Etkili nokta kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

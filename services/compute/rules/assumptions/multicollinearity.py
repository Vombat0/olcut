"""Çoklu doğrusal bağlantı (multicollinearity) kontrolü — VIF.

Değişkenler arasındaki çoklu doğrusal ilişkiyi VIF (Variance Inflation Factor)
ile ölçer. VIF > 5 orta, > 10 yüksek risk.

Kaynak: Neter et al., Applied Linear Statistical Models;
Montgomery, Peck & Vining, Introduction to Linear Regression Analysis.
"""

from __future__ import annotations

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

VIF_MODERATE = 5.0
VIF_HIGH = 10.0


def _vif_for_column(X: np.ndarray, col_idx: int) -> float:
    """Bir sütunun diğerlerine göre R^2'inden VIF hesaplar."""
    y = X[:, col_idx]
    X_others = np.delete(X, col_idx, axis=1)
    if X_others.shape[1] == 0:
        return 1.0
    # Intercept ekle
    X_aug = np.column_stack([np.ones(X_others.shape[0]), X_others])
    # Normal denklemler (pseudo-inverse, tekli matrise karşı dayanıklı)
    try:
        beta = np.linalg.pinv(X_aug) @ y
        y_hat = X_aug @ beta
        ss_res = float(np.sum((y - y_hat) ** 2))
        ss_tot = float(np.sum((y - np.mean(y)) ** 2))
        if ss_tot == 0:
            return 1.0
        r_squared = 1.0 - ss_res / ss_tot
        r_squared = max(0.0, min(1.0, r_squared))
        if r_squared >= 1.0 - 1e-12:
            return float("inf")
        return 1.0 / (1.0 - r_squared)
    except np.linalg.LinAlgError:
        return float("inf")


def check_multicollinearity(X, vif_moderate: float = VIF_MODERATE, vif_high: float = VIF_HIGH) -> Check:
    """Özellik matrisindeki çoklu doğrusal bağlantıyı VIF ile değerlendirir.

    Parameters
    ----------
    X:
        2D sayısal matris (n_gözlem × n_özellik). NaN'ler satır bazında çıkarılır.
    vif_moderate:
        Orta risk eşiği (varsayılan 5).
    vif_high:
        Yüksek risk eşiği (varsayılan 10).

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        arr = np.asarray(X, dtype=np.float64)
        if arr.ndim == 1:
            arr = arr.reshape(-1, 1)
        if arr.ndim != 2 or arr.shape[1] < 2:
            return Check(
                check="multicollinearity",
                status=CHECK_STATUS_NA,
                evidence={"n_features": int(arr.shape[1]) if arr.ndim == 2 else 1},
                message_tr="Çoklu bağlantı testi için en az 2 özellik gerekir.",
                remedy_tr="Enaz iki sayısal özellik sütunu girin.",
                weight=0,
            )

        # Satır bazlı NaN temizliği (tüm sütunlar için geçerli değerler)
        row_mask = np.all(np.isfinite(arr), axis=1)
        arr = arr[row_mask]
        n, p = arr.shape

        if n < p + 2:
            return Check(
                check="multicollinearity",
                status=CHECK_STATUS_NA,
                evidence={"n": n, "n_features": p},
                message_tr=(
                    f"Çoklu bağlantı testi için veri yetersiz (n={n}, özellik={p})."
                ),
                remedy_tr="Daha fazla gözlem veya daha az özellik kullanın.",
                weight=0,
            )

        vif_values = [_vif_for_column(arr, j) for j in range(p)]
        vif_array = np.array(vif_values, dtype=np.float64)

        max_vif = float(np.max(vif_array))
        max_idx = int(np.argmax(vif_array))
        n_high = int(np.sum(vif_array > vif_high))
        n_moderate = int(np.sum((vif_array > vif_moderate) & (vif_array <= vif_high)))

        # Karar
        if max_vif == float("inf") or n_high > 0:
            status = CHECK_STATUS_FAIL
            weight = 3
            msg = (
                f"Yüksek çoklu doğrusal bağlantı var (max VIF = {max_vif:.2f} "
                f"özellik #{max_idx + 1}); {n_high} özellik VIF > {vif_high}."
            )
            remedy = (
                "Korelasyonlu özellikleri birleştirin, çıkarım yapın veya düzenlileştirme "
                "(ridge/LASSO) kullanın."
            )
        elif n_moderate > 0 or max_vif > vif_moderate:
            status = CHECK_STATUS_WARN
            weight = 2
            msg = (
                f"Orta çoklu bağlantı riski (max VIF = {max_vif:.2f}, özellik #{max_idx + 1}); "
                f"{n_moderate} özellik {vif_moderate} < VIF ≤ {vif_high}."
            )
            remedy = "Özellik korelasyonlarını gözden geçirin; gerekirse bir özelliği çıkarın."
        else:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = f"Çoklu bağlantı riski düşük (max VIF = {max_vif:.2f})."
            remedy = "Çoklu bağlantı yok; regresyon katsayıları güvenilir."

        return Check(
            check="multicollinearity",
            status=status,
            evidence={
                "n": n,
                "n_features": p,
                "vif_values": [round(float(v), 4) if v != float("inf") else None for v in vif_values],
                "max_vif": None if max_vif == float("inf") else round(max_vif, 4),
                "max_feature_index": max_idx,
                "n_high": n_high,
                "n_moderate": n_moderate,
                "vif_moderate": vif_moderate,
                "vif_high": vif_high,
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="multicollinearity",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Çoklu bağlantı kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

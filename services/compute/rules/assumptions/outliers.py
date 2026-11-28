"""Aykırı değer (outlier) kontrolü — IQR 1.5x ve modifiye z-skor (3.5).

Kaç gözlem ve hangi indeksler aykırı olarak raporlanır.

Kaynak: Tukey (1977) IQR kuralı; Iglewicz & Hoaglin (1993) modifiye z-skor;
NIST/SEMATECH e-Handbook.
"""

from __future__ import annotations

from typing import Optional

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

IQR_MULT_DEFAULT = 1.5
MODIFIED_Z_DEFAULT = 3.5


def _median_abs_deviation(arr: np.ndarray) -> float:
    """Medyan mutlak sapma (MAD)."""
    med = float(np.median(arr))
    return float(np.median(np.abs(arr - med)))


def check_outliers(
    values,
    iqr_mult: float = IQR_MULT_DEFAULT,
    modified_z_threshold: float = MODIFIED_Z_DEFAULT,
) -> Check:
    """IQR ve modifiye z-skor ile aykırı değerleri tespit eder.

    Parameters
    ----------
    values:
        Sayısal gözlem dizisi (NaN'ler çıkarıldıktan sonra).
    iqr_mult:
        IQR çarpanı (varsayılan 1.5).
    modified_z_threshold:
        Modifiye z-skor eşiği (varsayılan 3.5).

    Returns
    -------
    Check
        evidence içinde ``outlier_indices`` (sıfır tabanlı), ``count``,
        ``method`` içeren kanıt.
    """

    try:
        arr = np.asarray(values, dtype=np.float64)
        mask = np.isfinite(arr)
        arr = arr[mask]
        n = int(arr.shape[0])

        if n < 4:
            return Check(
                check="outliers",
                status=CHECK_STATUS_NA,
                evidence={"test": "IQR + modified z-score", "n": n},
                message_tr=f"Aykırı değer testi için veri çok az (n={n}).",
                remedy_tr="Daha fazla veri toplayın.",
                weight=0,
            )

        # --- IQR yöntemi ---
        q1 = float(np.percentile(arr, 25))
        q3 = float(np.percentile(arr, 75))
        iqr = q3 - q1
        lower_iqr = q1 - iqr_mult * iqr
        upper_iqr = q3 + iqr_mult * iqr
        iqr_indices = [int(i) for i in np.where((arr < lower_iqr) | (arr > upper_iqr))[0]]

        # --- Modifiye z-skor yöntemi ---
        med = float(np.median(arr))
        mad = _median_abs_deviation(arr)
        if mad == 0:
            mod_z = np.zeros_like(arr)
        else:
            mod_z = 0.6745 * (arr - med) / mad
        mod_z_indices = [int(i) for i in np.where(np.abs(mod_z) > modified_z_threshold)[0]]

        # Birleşim: her iki yöntemde de bulunan veya en az birinde bulunan.
        # Karar: union (daha hassas), ama raporta her yöntem ayrı listelenir.
        union_indices = sorted(set(iqr_indices) | set(mod_z_indices))
        count = len(union_indices)

        if count == 0:
            msg = (
                f"Aykırı değer tespit edilmedi (IQR {iqr_mult}× ve modifiye z-skor "
                f"{modified_z_threshold})."
            )
            return Check(
                check="outliers",
                status=CHECK_STATUS_PASS,
                evidence={
                    "test": "IQR + modified z-score",
                    "n": n,
                    "iqr": round(iqr, 4),
                    "lower_bound": round(lower_iqr, 4),
                    "upper_bound": round(upper_iqr, 4),
                    "iqr_count": len(iqr_indices),
                    "modified_z_count": len(mod_z_indices),
                    "outlier_indices": [],
                    "count": 0,
                },
                message_tr=msg,
                remedy_tr="Aykırı değer yok; analiz veride devam edebilir.",
                weight=1,
            )

        # Oran ve ağırlık
        ratio = count / n
        if ratio >= 0.10 or count >= 10:
            status = CHECK_STATUS_FAIL
            weight = 3
        elif ratio >= 0.05:
            status = CHECK_STATUS_WARN
            weight = 2
        else:
            status = CHECK_STATUS_WARN
            weight = 1

        idx_tr = ", ".join(str(i + 1) for i in union_indices[:10])
        more = "" if len(union_indices) <= 10 else f" ve {len(union_indices) - 10} daha"
        msg = (
            f"{count} aykırı gözlem tespit edildi (satır {idx_tr}{more}); "
            f"bu {ratio*100:.1f}% oranındadır."
        )

        return Check(
            check="outliers",
            status=status,
            evidence={
                "test": "IQR + modified z-score",
                "n": n,
                "iqr": round(iqr, 4),
                "lower_bound": round(lower_iqr, 4),
                "upper_bound": round(upper_iqr, 4),
                "iqr_count": len(iqr_indices),
                "modified_z_count": len(mod_z_indices),
                "outlier_indices": union_indices,
                "count": count,
                "ratio": round(ratio, 4),
                "iqr_mult": iqr_mult,
                "modified_z_threshold": modified_z_threshold,
            },
            message_tr=msg,
            remedy_tr=(
                "Aykırı değerleri silmeyin; önce üretim/hata kaynağını araştırın. "
                "Güvenilir değilse analizi aykırı değerler hariç tekrarlayın ve her iki sonucu raporlayın."
            ),
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="outliers",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Aykırı değer kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

"""Beklenen frekans (expected_frequency) kontrolü — ki-kare için < 5 hücre oranı.

Ki-kare uygunluk / bağımsızlık testi öncesi: beklenen frekansın %20'sinden azı
5'ten küçük olmalı ve hiçbiri 1'den küçük olmamalı (Cochran kuralı).

Kaynak: Cochran (1954); Siegel & Castellan (1988);
NIST/SEMATECH e-Handbook, Ch. 6.4.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

EXPECTED_MIN_DEFAULT = 5.0
LOW_EXPECTED_MAX_PCT_DEFAULT = 20.0  # Cochran: %20'den az


def check_expected_frequency(
    observed: Sequence[Sequence[float] | np.ndarray],
    expected: Sequence[Sequence[float] | np.ndarray] | None = None,
    expected_min: float = EXPECTED_MIN_DEFAULT,
    low_expected_max_pct: float = LOW_EXPECTED_MAX_PCT_DEFAULT,
) -> Check:
    """Ki-kare tablosundaki beklenen frekansları kontrol eder.

    Parameters
    ----------
    observed:
        Gözlenen frekans matrisi (2D).
    expected:
        Beklenen frekans matrisi (2D). Verilmezse observed'dan bağımsızlık varsayımıyla
        satır-sütun çarpımıyla beklenen değerler hesaplanır.
    expected_min:
        Kabul edilebilir minimum beklenen frekans (varsayılan 5).
    low_expected_max_pct:
        Bu eşiğin altında kaç % hücre olabileceği üst sınırı (varsayılan %20).

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        obs = np.asarray(observed, dtype=np.float64)
        if obs.ndim != 2:
            return Check(
                check="expected_frequency",
                status=CHECK_STATUS_NA,
                evidence={"shape": obs.shape},
                message_tr="Beklenen frekans testi için 2D (contingency) tablo gerekir.",
                remedy_tr="İki boyutlu gözlenen frekans matrisi girin.",
                weight=0,
            )

        n_rows, n_cols = obs.shape
        total = float(np.sum(obs))
        if total <= 0:
            return Check(
                check="expected_frequency",
                status=CHECK_STATUS_NA,
                evidence={"total": total},
                message_tr="Toplam frekans sıfır; beklenen frekans hesaplanamadı.",
                remedy_tr="Geçerli (pozitif toplam) frekans verisi girin.",
                weight=0,
            )

        # Beklenen matris
        if expected is None:
            row_sums = obs.sum(axis=1, keepdims=True)
            col_sums = obs.sum(axis=0, keepdims=True)
            exp = (row_sums @ col_sums) / total
        else:
            exp = np.asarray(expected, dtype=np.float64)
            if exp.shape != obs.shape:
                return Check(
                    check="expected_frequency",
                    status=CHECK_STATUS_NA,
                        evidence={"obs_shape": obs.shape, "exp_shape": exp.shape},
                    message_tr="Gözlenen ve beklenen tabloların şekilleri eşleşmiyor.",
                    remedy_tr="Aynı boyutlarda iki tablo girin.",
                    weight=0,
                )

        exp_flat = exp.ravel()
        n_cells = int(exp_flat.shape[0])
        n_low = int(np.sum(exp_flat < expected_min))
        pct_low = round(n_low / n_cells * 100.0, 2)
        min_exp = float(np.min(exp_flat))
        n_min_below_one = int(np.sum(exp_flat < 1.0))

        # Karar (Cochran kuralı)
        if pct_low == 0 and n_min_below_one == 0:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = (
                f"Beklenen frekans yeterli (tüm hücre ≥ {expected_min}, min = {min_exp:.2f})."
            )
            remedy = "Ki-kare testi uygulanabilir."
        elif pct_low <= low_expected_max_pct and n_min_below_one == 0:
            status = CHECK_STATUS_WARN
            weight = 2
            msg = (
                f"%{pct_low} hücre ({n_low}/{n_cells}) beklenen frekans {expected_min}'ten "
                "daha küçük; hiçbiri 1'den küçük değil."
            )
            remedy = (
                "Ki-kare testi sınırlı uygulanabilir. Kategorileri birleştirin veya "
                "Fisher kesin testi düşünün."
            )
        else:
            status = CHECK_STATUS_FAIL
            weight = 3
            msg = (
                f"%{pct_low} hücre ({n_low}/{n_cells}) beklenen frekans {expected_min}'ten "
                f"daha küçük; {n_min_below_one} hücre 1'den küçük."
            )
            remedy = (
                "Ki-kare testi uygun DEĞİL. Kategorileri birleştirin, örneklem büyütün veya "
                "Fisher kesin testi / Montr Carlo p-değeri kullanın."
            )

        return Check(
            check="expected_frequency",
            status=status,
            evidence={
                "n_rows": n_rows,
                "n_cols": n_cols,
                "n_cells": n_cells,
                "total": round(total, 4),
                "expected_min_threshold": expected_min,
                "n_low": n_low,
                "pct_low": pct_low,
                "min_expected": round(min_exp, 4),
                "n_below_one": n_min_below_one,
                "expected_matrix": [[round(float(v), 4) for v in row] for row in exp],
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="expected_frequency",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Beklenen frekans kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

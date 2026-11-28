"""Örneklem büyüklüğü (sample_size) kontrolü.

Analiz tipine göre minimum gözlem sayısı kontrol edilir. minimum_n parametre olarak
geçirilir (çağıran modül / analize göre belirler).

Kaynak: AIAG SPC 2nd Ed. Section 1-2; ISO 7870-1; Montgomery Ch. 2;
docs/spec/spc/data-requirements.md.
"""

from __future__ import annotations

import math

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

# Analiz türüne göre önerilen minimum gözlem sayıları (literatür standardı).
DEFAULT_MINIMUMS = {
    "basic": 8,
    "anova": 20,
    "regression": 30,
    "spc": 25,
    "capability": 30,
    "nonparam": 10,
    "table": 20,
    "power": 30,
}


def check_sample_size(values, minimum_n: int | None = None, analysis_type: str | None = None) -> Check:
    """Örneklem büyüklüğünün analiz için yeterli olup olmadığını kontrol eder.

    Parameters
    ----------
    values:
        Sayısal gözlem dizisi (NaN'ler çıkarıldıktan sonra).
    minimum_n:
        Zorunlu minimum gözlem sayısı. Verilmezse ``analysis_type``'e göre
        varsayılan tablo değerini kullanır; sağlanamazsa 30 kullanılır.
    analysis_type:
        Analiz kategorisi ("basic", "anova", "regression", "spc",
        "capability", "nonparam", "table", "power").

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        arr = np.asarray(values, dtype=np.float64)
        arr = arr[np.isfinite(arr)]
        n = int(arr.shape[0])

        if n == 0:
            return Check(
                check="sample_size",
                status=CHECK_STATUS_NA,
                evidence={"n": 0, "minimum_n": 0},
                message_tr="Veri yok; örneklem büyüklüğü kontrol edilemedi.",
                remedy_tr="Geçerli sayısal veri girin.",
                weight=0,
            )

        # minimum_n belirle
        if minimum_n is None:
            if analysis_type and analysis_type in DEFAULT_MINIMUMS:
                minimum_n = DEFAULT_MINIMUMS[analysis_type]
            else:
                minimum_n = 30

        minimum_n = int(minimum_n)

        if n >= minimum_n:
            msg = (
                f"Örneklem büyüklüğü yeterli (n={n}, minimum {minimum_n})."
            )
            return Check(
                check="sample_size",
                status=CHECK_STATUS_PASS,
                evidence={"n": n, "minimum_n": minimum_n, "analysis_type": analysis_type},
                message_tr=msg,
                remedy_tr="Örneklem büyüklüğü yeterli; işleme devam edilebilir.",
                weight=1,
            )

        # n < minimum_n
        if n >= math.ceil(0.5 * minimum_n):
            # Yarısından fazlası varsa warn
            status = CHECK_STATUS_WARN
            weight = 2
            msg = (
                f"Örneklem yetersiz ama kısmen tolerable (n={n}, önerilen minimum {minimum_n})."
            )
            remedy = (
                "Analiz çalıştırılabilir ama sonuçlar dikkatle yorumlanmalı. "
                f"En az {minimum_n} gözlem toplanmasını öneririz."
            )
        else:
            status = CHECK_STATUS_FAIL
            weight = 3
            msg = (
                f"Örneklem çok yetersiz (n={n}, önerilen minimum {minimum_n})."
            )
            remedy = (
                f"En az {minimum_n} gözlem toplanmadan analiz sonuçları güvenilir değildir. "
                "Daha fazla veri toplayın."
            )

        return Check(
            check="sample_size",
            status=status,
            evidence={"n": n, "minimum_n": minimum_n, "analysis_type": analysis_type},
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="sample_size",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Örneklem büyüklüğü kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

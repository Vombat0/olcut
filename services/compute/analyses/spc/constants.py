"""Ölçüt — SPC Sabit Tabloları (n = 2..25).

Kontrol kartı sabitleri d2, d3, c4, A2, A3, B3, B4, D3, D4.
Tüm değerler docs/spec/spc/control-charts.md Bölüm 2'deki tablolardan
**birebir** alınmıştır; formülle hesaplanmaz (doküman kuralı).

Kaynak: AIAG SPC 2nd Ed. Appendix A, Montgomery Table VI-VII,
NIST/SEMATECH e-Handbook Ch. 6.3.2.

I-MR özel durumu (n=1): d2(2)=1.128, D4(2)=3.267, D3(2)=0 kullanılır;
I kartı limitleri X̄ ± 2.66·MR̄ (2.66 = 3/d2(2), doküman değeri).
"""

from __future__ import annotations

from typing import Dict

import numpy as np

# Minimum ve maksimum tablo n değeri.
MIN_N = 2
MAX_N = 25

# I-MR kartı için dokümandaki sabitler (n=1 özel durumu, d2/D4 n=2 değerleri).
IMR_D2 = 1.128          # control-charts.md §3.1
IMR_D3 = 0.0            # D3(2) = 0
IMR_D4 = 3.267          # D4(2)
IMR_E2 = 2.66           # I kartı: UCL/LCL = X̄ ± 2.66·MR̄ (doküman değeri)

# n=2..25 — control-charts.md §2.1 (d2, d3, c4)
_D2 = {
    2: 1.128, 3: 1.693, 4: 2.059, 5: 2.326, 6: 2.534, 7: 2.704,
    8: 2.847, 9: 2.970, 10: 3.078, 11: 3.173, 12: 3.258, 13: 3.336,
    14: 3.407, 15: 3.472, 16: 3.532, 17: 3.588, 18: 3.640, 19: 3.689,
    20: 3.735, 21: 3.778, 22: 3.819, 23: 3.858, 24: 3.895, 25: 3.931,
}

_D3_TBL = {
    2: 0.853, 3: 0.888, 4: 0.880, 5: 0.864, 6: 0.848, 7: 0.833,
    8: 0.820, 9: 0.808, 10: 0.797, 11: 0.787, 12: 0.778, 13: 0.770,
    14: 0.762, 15: 0.755, 16: 0.748, 17: 0.742, 18: 0.736, 19: 0.730,
    20: 0.725, 21: 0.720, 22: 0.715, 23: 0.710, 24: 0.706, 25: 0.702,
}

_C4 = {
    2: 0.7979, 3: 0.8862, 4: 0.9213, 5: 0.9400, 6: 0.9515, 7: 0.9594,
    8: 0.9650, 9: 0.9693, 10: 0.9727, 11: 0.9754, 12: 0.9776,
    13: 0.9794, 14: 0.9810, 15: 0.9823, 16: 0.9835, 17: 0.9845,
    18: 0.9854, 19: 0.9862, 20: 0.9869, 21: 0.9876, 22: 0.9882,
    23: 0.9887, 24: 0.9892, 25: 0.9896,
}

# n=2..25 — control-charts.md §2.2 (X̄-R: A2, D3, D4)
_A2 = {
    2: 1.880, 3: 1.023, 4: 0.729, 5: 0.577, 6: 0.483, 7: 0.419,
    8: 0.373, 9: 0.337, 10: 0.308, 11: 0.285, 12: 0.266, 13: 0.249,
    14: 0.235, 15: 0.223, 16: 0.212, 17: 0.203, 18: 0.194, 19: 0.187,
    20: 0.180, 21: 0.173, 22: 0.167, 23: 0.162, 24: 0.157, 25: 0.153,
}

_D3 = {
    2: 0.000, 3: 0.000, 4: 0.000, 5: 0.000, 6: 0.000, 7: 0.076,
    8: 0.136, 9: 0.184, 10: 0.223, 11: 0.256, 12: 0.283, 13: 0.307,
    14: 0.328, 15: 0.347, 16: 0.363, 17: 0.378, 18: 0.391, 19: 0.403,
    20: 0.415, 21: 0.425, 22: 0.434, 23: 0.443, 24: 0.451, 25: 0.459,
}

_D4 = {
    2: 3.267, 3: 2.574, 4: 2.282, 5: 2.114, 6: 2.004, 7: 1.924,
    8: 1.864, 9: 1.816, 10: 1.777, 11: 1.744, 12: 1.717, 13: 1.693,
    14: 1.672, 15: 1.653, 16: 1.637, 17: 1.622, 18: 1.608, 19: 1.597,
    20: 1.585, 21: 1.575, 22: 1.566, 23: 1.557, 24: 1.548, 25: 1.541,
}

# n=2..25 — control-charts.md §2.3 (X̄-S: A3, B3, B4)
_A3 = {
    2: 2.659, 3: 1.954, 4: 1.628, 5: 1.427, 6: 1.287, 7: 1.182,
    8: 1.099, 9: 1.032, 10: 0.975, 11: 0.927, 12: 0.886, 13: 0.850,
    14: 0.817, 15: 0.789, 16: 0.763, 17: 0.739, 18: 0.718, 19: 0.698,
    20: 0.680, 21: 0.663, 22: 0.647, 23: 0.633, 24: 0.619, 25: 0.606,
}

_B3 = {
    2: 0.000, 3: 0.000, 4: 0.000, 5: 0.000, 6: 0.030, 7: 0.118,
    8: 0.185, 9: 0.239, 10: 0.284, 11: 0.321, 12: 0.354, 13: 0.382,
    14: 0.406, 15: 0.428, 16: 0.448, 17: 0.466, 18: 0.482, 19: 0.497,
    20: 0.510, 21: 0.523, 22: 0.534, 23: 0.545, 24: 0.555, 25: 0.565,
}

_B4 = {
    2: 3.267, 3: 2.568, 4: 2.266, 5: 2.089, 6: 1.970, 7: 1.882,
    8: 1.815, 9: 1.761, 10: 1.716, 11: 1.679, 12: 1.646, 13: 1.618,
    14: 1.594, 15: 1.572, 16: 1.552, 17: 1.534, 18: 1.518, 19: 1.503,
    20: 1.490, 21: 1.477, 22: 1.466, 23: 1.455, 24: 1.445, 25: 1.435,
}

# Dokümandaki teorik ilişkiler (yorum/doğrulama için; limit hesabında
# tablo değerleri kullanılır):
#   A2 = 3 / (d2 * sqrt(n))          (control-charts.md §2.2)
#   D3 = 1 - 3*d3/d2,  D4 = 1 + 3*d3/d2
#   A3 = 3 / (c4 * sqrt(n))          (control-charts.md §2.3)
#   B3 = max(0, 1 - 3*sqrt(1-c4^2)/c4),  B4 = 1 + 3*sqrt(1-c4^2)/c4
# Not: Yuvarlanmış tablo girdileriyle formül birebir tutmayabilir
# (örn. D4(2): formül 3.269, tablo 3.267). Doküman kuralı gereği
# TABLO değeri kullanılır.


def get_constants(n: int) -> Dict[str, float]:
    """Verilen alt grup boyutu n için sabitleri döndürür.

    Parameters
    ----------
    n:
        Alt grup boyutu (2..25). n > 25 ise doküman kuralı gereği
        n=25 sabitleri döndürülür (yaklaşıklama) — uyarı üretme
        sorumluluğu çağırana aittir (bkz. ``is_clamped``).

    Returns
    -------
    dict
        {"d2", "d3", "c4", "A2", "A3", "B3", "B4", "D3", "D4",
         "n_used", "is_clamped"} anahtarları.

    Raises
    ------
    ValueError
        n < 2 ise (I-MR için n=1 özel sabitler yukarıda modül
        seviyesinde tanımlıdır).
    """

    if isinstance(n, bool) or not isinstance(n, (int, np.integer)):
        raise ValueError(
            f"Alt grup boyutu tam sayı olmalıdır, gelen: {n!r}. "
            "I-MR için ayrı sabitler (IMR_D2, IMR_E2, IMR_D4) kullanılır."
        )
    if n < MIN_N:
        raise ValueError(
            f"Alt grup boyutu n >= 2 olmalıdır, gelen: {n}. "
            "n=1 (I-MR) için modül seviyesindeki IMR_* sabitleri kullanılır."
        )
    clamped = n > MAX_N
    n_used = MAX_N if clamped else int(n)
    return {
        "d2": _D2[n_used],
        "d3": _D3_TBL[n_used],
        "c4": _C4[n_used],
        "A2": _A2[n_used],
        "A3": _A3[n_used],
        "B3": _B3[n_used],
        "B4": _B4[n_used],
        "D3": _D3[n_used],
        "D4": _D4[n_used],
        "n_used": n_used,
        "is_clamped": clamped,
    }


def d2(n: int) -> float:
    """R̄/d2 within-sigma tahmini için d2 sabiti (n=2..25)."""
    return get_constants(n)["d2"]


def c4(n: int) -> float:
    """S̄/c4 within-sigma tahmini için c4 sabiti (n=2..25)."""
    return get_constants(n)["c4"]

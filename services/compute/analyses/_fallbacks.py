"""Saf-Python fallback implementations to replace statsmodels dependencies.

This module provides:
1. normal_ad — Anderson-Darling test for normality (exact statsmodels replica)
2. tukey_hsd — Wrapper around scipy.stats.tukey_hsd matching statsmodels pairwise_tukeyhsd output
"""

from __future__ import annotations

import itertools
import math
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
from scipy import stats as sps


# =====================================================================
# 1. Anderson-Darling normallik testi — statsmodels.stats._adnorm birebir
# =====================================================================

def anderson_statistic(x: np.ndarray, dist: str = "norm", fit: bool = True, axis: int = 0) -> float:
    """
    Anderson-Darling A² istatistiği hesapla.

    statsmodels.stats._adnorm.anderson_statistic birebir kopyası.
    """
    x = np.asarray(x)
    if x.ndim != 1:
        raise ValueError("Bu implementasyon yalnızca 1-D diziler için geçerlidir.")

    y = np.sort(x, axis=axis)
    nobs = y.shape[axis]

    if fit:
        if dist == "norm":
            xbar = np.mean(x, axis=axis)
            s = np.std(x, ddof=1, axis=axis)
            w = (y - xbar) / s
            z = sps.norm.cdf(w)
        else:
            raise ValueError("dist must be 'norm' or a Callable")
    else:
        raise ValueError("if fit is false, then dist must be callable")

    i = np.arange(1, nobs + 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        ad_values = (2 * i - 1.0) / nobs * (np.log(z) + np.log1p(-z[::-1]))
    s = np.sum(ad_values, axis=axis)
    a2 = -nobs - s
    return float(a2)


def normal_ad(x: Union[np.ndarray, List[float]]) -> Tuple[float, float]:
    """
    Anderson-Darling normallik testi (bilinmeyen ortalama ve varyans).

    statsmodels.stats.diagnostic.normal_ad (veya statsmodels.stats._adnorm.normal_ad)
    ile **birebir aynı** davranış ve p-değeri formülleri.

    Parameters
    ----------
    x : array_like
        Test edilecek veri dizisi (1-D).

    Returns
    -------
    statistic : float
        A² istatistiği (D'Agostino-DiCecilio düzeltmeli A*²).
    pvalue : float
        p-değeri (0-1 arası).
    """
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 1:
        raise ValueError("normal_ad yalnızca 1-D diziler kabul eder.")
    n = x.size
    if n < 2:
        return float("nan"), float("nan")

    # A² istatistiği
    ad2 = anderson_statistic(x, dist="norm", fit=True)

    # D'Agostino-DiCecilio düzeltmesi: A*² = A² * (1 + 0.75/n + 2.25/n²)
    ad2a = ad2 * (1.0 + 0.75 / n + 2.25 / (n * n))

    # p-değeri — statsmodels'in piecewise formülleri (Stephens 1974 / D'Agostino 1986)
    if ad2a >= 0.00 and ad2a < 0.200:
        pval = 1.0 - np.exp(-13.436 + 101.14 * ad2a - 223.73 * ad2a ** 2)
    elif ad2a < 0.340:
        pval = 1.0 - np.exp(-8.318 + 42.796 * ad2a - 59.938 * ad2a ** 2)
    elif ad2a < 0.600:
        pval = np.exp(0.9177 - 4.279 * ad2a - 1.38 * ad2a ** 2)
    elif ad2a <= 13.0:
        pval = np.exp(1.2937 - 5.709 * ad2a + 0.0186 * ad2a ** 2)
    else:
        pval = 0.0  # < 4.95e-31

    # Clamp to [0, 1]
    pval = float(min(max(pval, 0.0), 1.0))
    return float(ad2), pval


# =====================================================================
# 2. Tukey HSD — scipy.stats.tukey_hsd wrapper (statsmodels uyumlu)
# =====================================================================

class _TukeyHSDResult:
    """
    statsmodels.stats.multicomp.pairwise_tukeyhsd dönüş nesnesini taklit eden sınıf.

    Sağlanan alanlar:
    - meandiffs : np.ndarray — ortalama farkları (grup2 - grup1 sırasıyla)
    - pvalues   : np.ndarray — düzeltilmiş p-değerleri
    - confint   : np.ndarray — güven aralıkları [[low, high], ...]
    - reject    : np.ndarray — bool, anlamlılık kararı
    - std_pairs : np.ndarray — çift standart hataları
    - groupsunique : np.ndarray — benzersiz grup etiketleri
    """

    def __init__(
        self,
        meandiffs: np.ndarray,
        pvalues: np.ndarray,
        confint: np.ndarray,
        reject: np.ndarray,
        std_pairs: np.ndarray,
        groupsunique: np.ndarray,
    ):
        self.meandiffs = meandiffs
        self.pvalues = pvalues
        self.confint = confint
        self.reject = reject
        self.std_pairs = std_pairs
        self.groupsunique = groupsunique


def _tukeyhsd_from_scipy(
    values: np.ndarray,
    labels: np.ndarray,
    alpha: float = 0.05,
) -> _TukeyHSDResult:
    """
    scipy.stats.tukey_hsd kullanarak statsmodels pairwise_tukeyhsd uyumlu sonuç üret.

    Parameters
    ----------
    values : np.ndarray
        Birleştirilmiş ham veriler (endog).
    labels : np.ndarray
        Her gözlem için grup etiketi (groups).
    alpha : float
        Anlamlılık düzeyi.

    Returns
    -------
    _TukeyHSDResult
        statsmodels pairwise_tukeyhsd nesnesini taklit eden sonuç.
    """
    # Grupları benzersiz etiketlere göre ayır
    groups_unique = np.unique(labels)
    k = len(groups_unique)

    if k < 2:
        # Tek grup veya boş — boş sonuç döndür (statsmodels hata verir, ama biz boş döndürürüz)
        return _TukeyHSDResult(
            meandiffs=np.array([], dtype=np.float64),
            pvalues=np.array([], dtype=np.float64),
            confint=np.empty((0, 2), dtype=np.float64),
            reject=np.array([], dtype=bool),
            std_pairs=np.array([], dtype=np.float64),
            groupsunique=groups_unique,
        )

    # Her grup için veri dizisi hazırla
    samples = [values[labels == g] for g in groups_unique]

    # Boş grup kontrolü
    if any(len(s) == 0 for s in samples):
        # Boş grup varsa pairwise_tukeyhsd hata verir; boş dön
        return _TukeyHSDResult(
            meandiffs=np.array([], dtype=np.float64),
            pvalues=np.array([], dtype=np.float64),
            confint=np.empty((0, 2), dtype=np.float64),
            reject=np.array([], dtype=bool),
            std_pairs=np.array([], dtype=np.float64),
            groupsunique=groups_unique,
        )

    # MSW (Mean Square Within) ve dfw hesapla — statsmodels std_pairs formülü için gerekli
    # MSW = SSW / dfw, SSW = sum((x_ij - mean_i)^2), dfw = N - k
    n_total = len(values)
    group_means = {g: float(values[labels == g].mean()) for g in groups_unique}
    grand_mean = float(values.mean())
    ssb = sum(len(values[labels == g]) * (group_means[g] - grand_mean) ** 2 for g in groups_unique)
    ssw = sum(float(((values[labels == g] - group_means[g]) ** 2).sum()) for g in groups_unique)
    dfw = n_total - k
    msw = ssw / dfw if dfw > 0 else float("nan")

    # Grup boyutları
    n_by_group = {g: int((labels == g).sum()) for g in groups_unique}

    # scipy.stats.tukey_hsd çağır (equal_var=True → Tukey-Kramer)
    result = sps.tukey_hsd(*samples, equal_var=True)

    # scipy sonuç matrisleri: (k, k) boyutunda, (i, j) = grup i - grup j
    # statsmodels pairwise_tukeyhsd: gruplar unique sıralı, çiftler itertools.combinations ile
    # (0,1), (0,2), ..., (1,2), (1,3), ... sıralamasıyla
    stat_matrix = result.statistic  # (k, k) — mean_i - mean_j
    pval_matrix = result.pvalue     # (k, k)

    # Güven aralıkları
    ci = result.confidence_interval(confidence_level=1.0 - alpha)
    ci_low = ci.low   # (k, k)
    ci_high = ci.high # (k, k)

    # statsmodels sırasına göre (alt üçgen, i < j) çıkar
    pairs = list(itertools.combinations(range(k), 2))
    n_pairs = len(pairs)

    meandiffs = np.empty(n_pairs, dtype=np.float64)
    pvalues = np.empty(n_pairs, dtype=np.float64)
    confint = np.empty((n_pairs, 2), dtype=np.float64)
    reject = np.empty(n_pairs, dtype=bool)
    std_pairs = np.empty(n_pairs, dtype=np.float64)

    for idx, (i, j) in enumerate(pairs):
        gi, gj = groups_unique[i], groups_unique[j]

        # statsmodels: meandiff = mean_j - mean_i (grup2 - grup1)
        # scipy: statistic[i, j] = mean_i - mean_j
        meandiffs[idx] = float(stat_matrix[j, i])  # mean_j - mean_i
        pvalues[idx] = float(pval_matrix[i, j])    # p-değeri simetrik
        confint[idx, 0] = float(ci_low[j, i])      # low for mean_j - mean_i
        confint[idx, 1] = float(ci_high[j, i])     # high for mean_j - mean_i
        reject[idx] = pvalues[idx] < alpha

        # std_pairs: statsmodels formülü = sqrt(MSW/2 * (1/n_i + 1/n_j))
        # Bu, Tukey HSD'nin standart hatasıdır (eşit varyans varsayımıyla)
        if np.isfinite(msw) and msw > 0:
            ni, nj = n_by_group[gi], n_by_group[gj]
            std_pairs[idx] = math.sqrt(msw / 2.0 * (1.0 / ni + 1.0 / nj))
        else:
            std_pairs[idx] = 0.0

    return _TukeyHSDResult(
        meandiffs=meandiffs,
        pvalues=pvalues,
        confint=confint,
        reject=reject,
        std_pairs=std_pairs,
        groupsunique=groups_unique,
    )


def pairwise_tukeyhsd(
    endog: np.ndarray,
    groups: np.ndarray,
    alpha: float = 0.05,
    use_var: str = "equal",
) -> _TukeyHSDResult:
    """
    statsmodels.stats.multicomp.pairwise_tukeyhsd drop-in replacement.

    scipy.stats.tukey_hsd (>=1.11) kullanır; çıktı formatı birebir statsmodels ile aynı.

    Parameters
    ----------
    endog : array_like
        Bağımlı değişken (ham veriler).
    groups : array_like
        Grup etiketleri (endog ile aynı uzunlukta).
    alpha : float
        Anlamlılık düzeyi (varsayılan 0.05).
    use_var : {"equal", "unequal"}
        "equal" → Tukey-Kramer (varsayılan), "unequal" → Games-Howell.
        NOT: Games-Howell scipy'de equal_var=False ile desteklenir.

    Returns
    -------
    _TukeyHSDResult
        statsmodels pairwise_tukeyhsd uyumlu sonuç nesnesi.
    """
    if use_var != "equal":
        # Games-Howell: scipy 1.11+ equal_var=False destekler
        # Ama mevcut anova.py Games-Howell için kendi implementasyonunu kullanıyor (_games_howell_rows)
        # Bu yüzden use_var="unequal" gelirse hata ver veya fallback yap.
        # Şimdilik sadece "equal" destekleniyor.
        raise NotImplementedError(
            "use_var='unequal' (Games-Howell) henüz desteklenmiyor; "
            "anova.py zaten kendi _games_howell_rows implementasyonunu kullanıyor."
        )

    endog = np.asarray(endog)
    groups = np.asarray(groups)
    return _tukeyhsd_from_scipy(endog, groups, alpha)


# =====================================================================
# 3. Geriye uyumluluk: eski import yollarını destekle
# =====================================================================

# statsmodels.stats.multicomp.pairwise_tukeyhsd olarak import edilebilir
__all__ = [
    "normal_ad",
    "pairwise_tukeyhsd",
    "anderson_statistic",
    "_TukeyHSDResult",
]

"""Ölçüt — Süreç Yeterliliği (Process Capability).

Cp, Cpk, Pp, Ppk, Cpm; PPM/DPMO/verim; normallik akışı
(Anderson-Darling → Box-Cox → Johnson → percentil); Cpk alt güven sınırı
(bootstrap, deterministik seed).

Formüller docs/spec/spc/capability.md'den birebir alınmıştır:
- Cp/Cpk/Cpm → σ_within (R̄/d2 veya S̄/c4)
- Pp/Ppk     → σ_overall (örneklem standart sapması, n-1 paydalı)
- Tek taraflı spec'de Cp/Pp = null; Cpk/Ppk/Cpm tek taraflı formülle.

Kaynaklar: AIAG SPC 2nd Ed. §4, Montgomery Ch. 8, ISO 22514-2/-3.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy import stats

from ..pipeline import attach_checks, narrative_engine
from . import constants as C
from .control_charts import _is_subgroup_rows
from rules.narrative import format_p_tr

# Varsayılan hedefler — capability.md §3, 00-index.md "Varsayılan Eşikler".
CPK_TARGETS = {
    "automotive": 1.67,   # IATF 16949 / AIAG
    "medical": 1.33,      # ISO 13485
    "general": 1.33,      # Genel üretim
}
CPK_MARGINAL_MIN = 1.00
CPK_CAPABLE_MIN = 1.33
CPK_EXCELLENT_MIN = 1.67

# Bootstrap ayarları — capability.md §4.2 (V1: bootstrap zorunlu, sabit seed).
BOOTSTRAP_N_DEFAULT = 2000
BOOTSTRAP_SEED_DEFAULT = 20261128
CONFIDENCE_LEVEL = 0.95

# AD testi için minimum gözlem — data-requirements.md §1.
AD_MIN_N = 8


# --------------------------------------------------------------- #
# Yardımcılar
# --------------------------------------------------------------- #


def _as_float_1d(values, name: str = "data") -> np.ndarray:
    """Girdiyi sonlu float64 dizisine çevirir."""

    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1:
        if arr.ndim == 2 and arr.shape[1] == 1:
            arr = arr.ravel()
        else:
            raise ValueError(
                f"{name} tek boyutlu sayısal dizi olmalıdır, gelen boyut: {arr.ndim}."
            )
    if arr.size == 0:
        raise ValueError(f"{name} boş — yeterlilik analizi için veri gerekir.")
    if not np.all(np.isfinite(arr)):
        raise ValueError(
            f"{name} NaN/Inf içeriyor — önce eksik veya bozuk değerleri temizleyin."
        )
    return arr


def _parse_subgroups_for_sigma(
    data,
    subgroup_size: Optional[int],
) -> Tuple[List[np.ndarray], List[str]]:
    """Yeterlilik için alt grupları ayrıştırır.

    - Düz dizi + subgroup_size=None/1 → her gözlem ayrı (I-MR yolu)
    - Düz dizi + subgroup_size=n≥2 → ardışık n'li parçalar
    - listelerin listesi / 2B dizi → satır bazlı (değişken n)
    """

    warnings: List[str] = []
    if _is_subgroup_rows(data):
        rows = [_as_float_1d(r, name="alt grup") for r in data]
        return rows, warnings
    flat = _as_float_1d(data)
    if subgroup_size is None or int(subgroup_size) == 1:
        return [flat], warnings  # tek "alt grup" = tüm seri (I-MR yolu)
    n = int(subgroup_size)
    if n < 2:
        raise ValueError(f"subgroup_size >= 2 olmalıdır, gelen: {n}.")
    if flat.shape[0] % n != 0:
        warnings.append(
            f"{flat.shape[0]} gözlem {n}'ye tam bölünmüyor — son alt grup "
            "eksik (reduced-n) değerlendirildi."
        )
    rows = [flat[i : i + n] for i in range(0, flat.shape[0], n)]
    return rows, warnings


def _sigma_within_from_subgroups(
    subgroups: List[np.ndarray],
) -> Tuple[float, str, List[str]]:
    """Alt grup yapısından σ_within tahmini.

    - Tek seri (I-MR): MR̄/d2(2) = MR̄/1.128 (capability.md §8 adım 2)
    - n ≤ 10 alt gruplar: R̄/d2(n) (within_method="Rbar_d2")
    - n > 10 alt gruplar: S̄/c4(n) (within_method="Sbar_c4"; Montgomery:
      büyük n'de S tahmini daha verimli)
    - Değişken n: ort. Rᵢ/d2(nᵢ) veya ort. Sᵢ/c4(nᵢ)
    """

    warnings: List[str] = []
    if len(subgroups) == 1:
        arr = subgroups[0]
        if arr.shape[0] < 2:
            return 0.0, "MRbar_d2", warnings
        mr = np.abs(np.diff(arr))
        mr_bar = float(np.mean(mr))
        return mr_bar / C.IMR_D2, "MRbar_d2", warnings

    sizes = np.array([sg.shape[0] for sg in subgroups])
    if np.all(sizes <= 10):
        ranges = np.array([float(np.max(sg) - np.min(sg)) for sg in subgroups])
        per = [
            ranges[j] / C.get_constants(int(sizes[j]))["d2"]
            for j in range(len(subgroups))
        ]
        method = "Rbar_d2"
    else:
        sigmas = np.array([float(np.std(sg, ddof=1)) for sg in subgroups])
        per = [
            sigmas[j] / C.get_constants(int(sizes[j]))["c4"]
            for j in range(len(subgroups))
        ]
        method = "Sbar_c4"
    return float(np.mean(per)), method, warnings


def _ad_test(arr: np.ndarray) -> Tuple[Optional[float], Optional[float]]:
    """Anderson-Darling normallik testi → (istatistik, p-değeri).

    statsmodels ``normal_ad`` (D'Agostino yaklaşımı) kullanılır;
    başarısızlıkta scipy ``anderson`` kritik değerleriyle sınırlandırılmış
    p tahminine düşer (capability.md §2.2). Sabit veride (s=0) test
    tanımsızdır → (None, None).
    """

    if arr.shape[0] < AD_MIN_N:
        return None, None
    if float(np.std(arr, ddof=1)) == 0.0:
        return None, None  # sabit veri — test tanımsız
    try:
        from statsmodels.stats.diagnostic import normal_ad

        stat, p = normal_ad(arr)
        if not np.isfinite(stat) or not np.isfinite(p):
            raise ValueError("normal_ad sonlu olmayan sonuç üretti")
        return float(stat), float(min(max(p, 0.0), 1.0))
    except Exception:
        try:
            result = stats.anderson(arr, dist="norm")
        except Exception:
            return None, None
        stat = float(result.statistic)
        crit = np.asarray(result.critical_values, dtype=np.float64)
        # significance_level azalan sırada: [15, 10, 5, 2.5, 1]
        if stat >= crit[4]:
            p = 0.005
        elif stat >= crit[3]:
            p = 0.02
        elif stat >= crit[2]:
            p = 0.04
        elif stat >= crit[1]:
            p = 0.08
        elif stat >= crit[0]:
            p = 0.14
        else:
            p = 0.20
        return stat, p


def _boxcox_transform(arr: np.ndarray) -> Tuple[Optional[np.ndarray], Optional[float], float]:
    """Box-Cox dönüşümü (capability.md §2.3).

    y(λ) = (x^λ - 1)/λ (λ≠0), ln(x) (λ=0). λ MLE ile bulunur.
    Negatif/sıfır veri varsa kaydırma (shift) uygulanır.

    Returns
    -------
    (dönüşümlü veri, lambda, shift) — başarısızsa (None, None, 0).
    """

    shift = 0.0
    work = arr.copy()
    if np.any(work <= 0):
        span = float(np.max(work) - np.min(work))
        step = 0.01 * span if span > 0 else 1.0
        shift = -float(np.min(work)) + step
        work = work + shift
    try:
        transformed, lam = stats.boxcox(work)
    except Exception:
        return None, None, 0.0
    return np.asarray(transformed, dtype=np.float64), float(lam), shift


def _boxcox_apply(x: np.ndarray, lam: float, shift: float) -> np.ndarray:
    """Aynı Box-Cox dönüşümünü yeni değerlere (spec limitleri) uygular."""

    w = np.asarray(x, dtype=np.float64) + shift
    if abs(lam) < 1e-12:
        return np.log(w)
    return (np.power(w, lam) - 1.0) / lam


def _johnson_transform(arr: np.ndarray) -> Tuple[Optional[np.ndarray], Optional[str], Optional[Dict]]:
    """Johnson dönüşümü (capability.md §2.4): SU, SB, SL sırasıyla denenir.

    z = γ + δ·g(x); g SU: asinh((x-ξ)/λ), SB: ln((x-ξ)/(ξ+λ-x)),
    SL: ln(x-ξ). Parametreler scipy fit (MLE) ile bulunur.

    Returns
    -------
    (z dizisi, tip, parametreler) — hepsi başarısızsa (None, None, None).
    """

    candidates = [
        ("SU", stats.johnsonsu),
        ("SB", stats.johnsonsb),
    ]
    for jtype, dist in candidates:
        try:
            gamma, delta, xi, lam = dist.fit(arr)
            if not np.all(np.isfinite([gamma, delta, xi, lam])) or lam == 0:
                continue
            if jtype == "SU":
                z = gamma + delta * np.arcsinh((arr - xi) / lam)
            else:
                denom = xi + lam - arr
                if np.any(denom <= 0) or np.any(arr <= xi):
                    continue
                z = gamma + delta * np.log((arr - xi) / denom)
            if not np.all(np.isfinite(z)):
                continue
            return np.asarray(z, dtype=np.float64), jtype, {
                "gamma": float(gamma), "delta": float(delta),
                "xi": float(xi), "lambda": float(lam),
            }
        except Exception:
            continue
    # SL (lognormal): z = γ + δ·ln(x - ξ); ξ = min - küçük tolerans.
    try:
        xi = float(np.min(arr)) - 1e-6 * max(1.0, float(np.ptp(arr)))
        if np.any(arr - xi <= 0):
            return None, None, None
        # ln(x-ξ) üzerinde normal fit: z = (ln(x-ξ) - μ)/σ
        lg = np.log(arr - xi)
        mu, sigma = float(np.mean(lg)), float(np.std(lg, ddof=1))
        if sigma <= 0:
            return None, None, None
        z = (lg - mu) / sigma
        return np.asarray(z, dtype=np.float64), "SL", {
            "gamma": -mu / sigma, "delta": 1.0 / sigma,
            "xi": xi, "lambda": 1.0,
        }
    except Exception:
        return None, None, None


def _johnson_apply(x: np.ndarray, jtype: str, params: Dict) -> Optional[np.ndarray]:
    """Johnson dönüşümünü yeni değerlere (spec limitleri) uygular."""

    gamma, delta = params["gamma"], params["delta"]
    xi, lam = params["xi"], params["lambda"]
    arr = np.asarray(x, dtype=np.float64)
    try:
        if jtype == "SU":
            return gamma + delta * np.arcsinh((arr - xi) / lam)
        if jtype == "SB":
            denom = xi + lam - arr
            if np.any(denom <= 0) or np.any(arr <= xi):
                return None
            return gamma + delta * np.log((arr - xi) / denom)
        if jtype == "SL":
            if np.any(arr - xi <= 0):
                return None
            return gamma + delta * np.log(arr - xi)
    except Exception:
        return None
    return None


def _cpk_value(
    mean: float, sigma: float, usl: Optional[float], lsl: Optional[float]
) -> Optional[float]:
    """Cpk/Ppk (tek veya çift taraflı). σ=0 veya tanımsızsa None."""

    if sigma is None or sigma == 0 or not np.isfinite(sigma):
        return None
    if usl is not None and lsl is not None:
        return min((usl - mean) / (3 * sigma), (mean - lsl) / (3 * sigma))
    if usl is not None:
        return (usl - mean) / (3 * sigma)
    if lsl is not None:
        return (mean - lsl) / (3 * sigma)
    return None


def _assess_cpk(cpk: Optional[float]) -> str:
    """Cpk'yı yorum aralığına çevirir (capability.md §3)."""

    if cpk is None:
        return "inadequate"
    if cpk < CPK_MARGINAL_MIN:
        return "inadequate"
    if cpk < CPK_CAPABLE_MIN:
        return "marginal"
    if cpk < CPK_EXCELLENT_MIN:
        return "adequate"
    return "excellent"


# --------------------------------------------------------------- #
# Ana fonksiyon
# --------------------------------------------------------------- #


def capability_analysis(
    data,
    usl: Optional[float] = None,
    lsl: Optional[float] = None,
    target: Optional[float] = None,
    subgroup_size: Optional[int] = None,
    **kw,
) -> Dict:
    """Süreç yeterlilik analizi — capability.md birebir.

    Akış:
    1. Spec doğrulaması (USL > LSL; en az biri verilmiş olmalı).
    2. σ_within (R̄/d2 | S̄/c4 | MR̄/d2) ve σ_overall (n-1 paydalı).
    3. Anderson-Darling → p < 0.05 ise Box-Cox → Johnson → percentil.
    4. İndeksler: Cp, Cpk, Pp, Ppk, Cpm (+ tek taraflı).
    5. PPM beklenen/gözlenen, % verim, DPMO.
    6. Cpk alt %95 güven sınırı (bootstrap 2000, sabit seed).

    Parameters
    ----------
    data:
        Gözlemler. Düz dizi (+ subgroup_size) veya alt grup listeleri.
    usl, lsl:
        Spesifikasyon limitleri. İkisi de verilirse USL > LSL zorunlu.
    target:
        Hedef (T). Çift taraflıda varsayılan (USL+LSL)/2. Cpm için gerekir.
    subgroup_size:
        Alt grup boyutu; None/1 → I-MR (MR̄/d2), n≤10 → R̄/d2,
        n>10 → S̄/c4.
    bootstrap_n, bootstrap_seed:
        kw ile ayarlanabilir (varsayılan 2000 / 20261128).

    Returns
    -------
    dict
        AnalysisResult uyumlu (scalars/tables/graphs/warnings) +
        ``capability`` (capability.md §6 CapabilityOutput yapısı).
    """

    # ---- 1. Spec doğrulama ------------------------------------- #
    if usl is None and lsl is None:
        raise ValueError(
            "USL/LSL belirtilmemiş — yeterlilik analizi için en az bir "
            "spesifikasyon limiti gereklidir."
        )
    usl = None if usl is None else float(usl)
    lsl = None if lsl is None else float(lsl)
    if usl is not None and lsl is not None:
        if not (usl > lsl):
            raise ValueError(
                f"USL, LSL'den büyük olmalıdır (USL must be greater than "
                f"LSL): USL={usl}, LSL={lsl}."
            )
    if usl is None:
        spec_type = "lower_only"
    elif lsl is None:
        spec_type = "upper_only"
    else:
        spec_type = "two_sided"
    if target is not None:
        target = float(target)
    elif spec_type == "two_sided":
        target = (usl + lsl) / 2.0

    subgroups, warnings = _parse_subgroups_for_sigma(data, subgroup_size)
    all_values = (
        subgroups[0]
        if len(subgroups) == 1
        else np.concatenate([np.asarray(sg, dtype=np.float64) for sg in subgroups])
    )
    n_total = int(all_values.shape[0])
    if n_total < 2:
        raise ValueError(
            f"Yeterlilik analizi için en az 2 gözlem gerekir, gelen: {n_total}."
        )

    mean = float(np.mean(all_values))
    sigma_overall = float(np.std(all_values, ddof=1))

    # ---- 2. σ_within ------------------------------------------- #
    sigma_within, within_method, sw_warn = _sigma_within_from_subgroups(subgroups)
    warnings.extend(sw_warn)
    if n_total < 30:
        warnings.append(
            f"Veri yetersiz (N={n_total}), güven sınırı geniş — en az 30 "
            "gözlem önerilir (AIAG: 100+)."
        )

    # Sabit veri (σ=0): normallik akışına girilmez — capability.md §5
    # ("Cp/Cpk/Cpm = null + uyarı, PPM Expected = 0").
    sigma_zero = sigma_within == 0.0 or not np.isfinite(sigma_within)

    # ---- 3. Normallik akışı (ZORUNLU) --------------------------- #
    ad_stat, ad_p = _ad_test(all_values)
    if sigma_zero:
        is_normal = True  # sabit veri — normallik anlamsız, akış atlanır
        warnings.append(
            "Süreç varyansı sıfır — ölçüm sistemi/hassasiyet kontrol "
            "edilmeli. Cp/Cpk/Cpm tanımsız (sonsuz) kabul edildi."
        )
    elif ad_p is None:
        is_normal = True  # test yapılamadı → varsayım + uyarı
        warnings.append(
            f"Normallik testi için yetersiz veri (N={n_total} < {AD_MIN_N}) — "
            "normal dağılım varsayıldı, sonuç dikkatle yorumlanmalı."
        )
    else:
        is_normal = ad_p >= 0.05

    transformation = "none"
    distribution_fit = "normal"
    work_values = all_values
    work_usl, work_lsl = usl, lsl
    boxcox_lambda: Optional[float] = None
    boxcox_shift = 0.0
    johnson_type: Optional[str] = None
    johnson_params: Optional[Dict] = None

    if not is_normal and not sigma_zero:
        # Box-Cox dene (capability.md §2.1 akış).
        transformed, lam, shift = _boxcox_transform(all_values)
        bc_ok = False
        if transformed is not None and lam is not None:
            _, p_t = _ad_test(transformed)
            if p_t is not None and p_t >= 0.05:
                transformation = "boxcox"
                distribution_fit = "boxcox"
                work_values = transformed
                boxcox_lambda, boxcox_shift = lam, shift
                if usl is not None:
                    work_usl = float(_boxcox_apply(np.array([usl]), lam, shift)[0])
                if lsl is not None:
                    work_lsl = float(_boxcox_apply(np.array([lsl]), lam, shift)[0])
                bc_ok = True
        if not bc_ok:
            # Johnson dene.
            z, jtype, jparams = _johnson_transform(all_values)
            if z is not None and jtype is not None:
                _, p_j = _ad_test(z)
                if p_j is not None and p_j >= 0.05:
                    transformation = "johnson"
                    distribution_fit = "johnson"
                    work_values = z
                    johnson_type, johnson_params = jtype, jparams
                    if usl is not None:
                        tu = _johnson_apply(np.array([usl]), jtype, jparams)
                        work_usl = None if tu is None else float(tu[0])
                    if lsl is not None:
                        tl = _johnson_apply(np.array([lsl]), jtype, jparams)
                        work_lsl = None if tl is None else float(tl[0])
        if transformation == "none":
            # Percentil yöntemi (ISO 22514-3) — capability.md §2.5.
            transformation = "none_failed"
            distribution_fit = "non_normal_percentile"
            work_values = all_values
            work_usl, work_lsl = usl, lsl
            warnings.append(
                "Veri normal dağılım göstermiyor ve Box-Cox/Johnson dönüşümleri "
                "başarısız — percentil (non-parametrik) yöntem kullanıldı; "
                "standart Cp/Cpk yorumuna dikkat edin."
            )

    # Spec limitleri dönüşüm ölçeğine taşınamadıysa (örn. Johnson SB sınır
    # dışı spec) percentil yöntemine düş — karışık ölçek indeks üretme.
    if transformation in ("boxcox", "johnson"):
        if (usl is not None and work_usl is None) or (lsl is not None and work_lsl is None):
            transformation = "none_failed"
            distribution_fit = "non_normal_percentile"
            work_values = all_values
            work_usl, work_lsl = usl, lsl
            warnings.append(
                "Spec limitleri dönüşüm ölçeğine taşınamadı — percentil "
                "(non-parametrik) yöntem kullanıldı."
            )

    # Dönüşümlü veride sigma'lar yeniden hesaplanır (capability.md §8 adım 5).
    percentile_mode = distribution_fit == "non_normal_percentile"
    if transformation in ("boxcox", "johnson"):
        if len(subgroups) == 1:
            mr_w = np.abs(np.diff(work_values))
            sigma_within = float(np.mean(mr_w)) / C.IMR_D2 if mr_w.size else 0.0
            within_method = "MRbar_d2_transformed"
        else:
            sizes = [sg.shape[0] for sg in subgroups]
            if len(work_values) != n_total:
                sigma_within = 0.0
            else:
                rows = np.split(work_values, np.cumsum(sizes)[:-1])
                ranges = np.array([float(np.max(r) - np.min(r)) for r in rows])
                per = [ranges[j] / C.get_constants(int(sizes[j]))["d2"] for j in range(len(rows))]
                sigma_within = float(np.mean(per))
                within_method = "Rbar_d2_transformed"
        mean_w = float(np.mean(work_values))
        sigma_overall_w = float(np.std(work_values, ddof=1))
    else:
        mean_w, sigma_overall_w = mean, sigma_overall

    # ---- 4. İndeksler ------------------------------------------ #
    # Dönüşüm aktifse indeksler DÖNÜŞÜM ÖLÇEĞİNDE hesaplanır
    # (capability.md §2.1: "Dönüşümlü veride capability hesapla").
    idx_usl = work_usl if transformation in ("boxcox", "johnson") else usl
    idx_lsl = work_lsl if transformation in ("boxcox", "johnson") else lsl
    idx_target = target
    if transformation in ("boxcox", "johnson") and target is not None:
        if transformation == "boxcox":
            idx_target = float(_boxcox_apply(np.array([target]), boxcox_lambda, boxcox_shift)[0])
        else:
            tt = _johnson_apply(np.array([target]), johnson_type, johnson_params)
            idx_target = None if tt is None else float(tt[0])

    cp = pp = cpk = ppk = cpm = None
    cpu = cpl = None

    if percentile_mode:
        # Percentil yöntemi (capability.md §2.5):
        # Cp = (USL-LSL)/(P99.865 - P0.135)
        # Cpk = min((USL-P50)/(P99.865-P50), (P50-LSL)/(P50-P0.135))
        p0135 = float(np.percentile(all_values, 0.135))
        p50 = float(np.percentile(all_values, 50.0))
        p99865 = float(np.percentile(all_values, 99.865))
        if usl is not None and lsl is not None:
            span = p99865 - p0135
            if span > 0:
                cp = (usl - lsl) / span
                cpk = min(
                    (usl - p50) / (p99865 - p50) if p99865 > p50 else np.inf,
                    (p50 - lsl) / (p50 - p0135) if p50 > p0135 else np.inf,
                )
        elif usl is not None:
            if p99865 > p50:
                cpk = (usl - p50) / (p99865 - p50)
        else:
            if p50 > p0135:
                cpk = (p50 - lsl) / (p50 - p0135)
        pp, ppk = cp, cpk  # percentil yolunda within/overall ayrımı yok
    elif sigma_zero:
        pass  # σ=0: Cp/Cpk/Cpm tanımsız — uyarı yukarıda verildi
    else:
        if spec_type == "two_sided":
            cp = (idx_usl - idx_lsl) / (6.0 * sigma_within)
            cpu = (idx_usl - mean_w) / (3.0 * sigma_within)
            cpl = (mean_w - idx_lsl) / (3.0 * sigma_within)
            cpk = min(cpu, cpl)
            pp = (idx_usl - idx_lsl) / (6.0 * sigma_overall_w)
            ppk = _cpk_value(mean_w, sigma_overall_w, idx_usl, idx_lsl)
            if idx_target is not None:
                denom = 6.0 * np.sqrt(sigma_within**2 + (mean_w - idx_target) ** 2)
                cpm = (idx_usl - idx_lsl) / denom
        elif spec_type == "upper_only":
            cpk = (idx_usl - mean_w) / (3.0 * sigma_within)
            cpu = cpk
            ppk = (idx_usl - mean_w) / (3.0 * sigma_overall_w)
            if idx_target is not None:
                denom = 3.0 * np.sqrt(sigma_within**2 + (mean_w - idx_target) ** 2)
                cpm = (idx_usl - idx_target) / denom
        else:  # lower_only
            cpk = (mean_w - idx_lsl) / (3.0 * sigma_within)
            cpl = cpk
            ppk = (mean_w - idx_lsl) / (3.0 * sigma_overall_w)
            if idx_target is not None:
                denom = 3.0 * np.sqrt(sigma_within**2 + (mean_w - idx_target) ** 2)
                cpm = (idx_target - idx_lsl) / denom
        if sigma_overall_w > 0 and cpk is not None and ppk is not None:
            if ppk > cpk:
                warnings.append(
                    f"Ppk ({ppk:.3f}) > Cpk ({cpk:.3f}) beklenmedik — alt grup "
                    "yapısı / örnekleme stratejisi kontrol edilmeli."
                )
    if target is not None and spec_type == "two_sided" and (
        target < lsl or target > usl
    ):
        warnings.append(
            "Hedef spesifikasyon limitleri dışında — tasarım gözden geçirilmeli."
        )

    # ---- 5. PPM / verim / DPMO --------------------------------- #
    ppm_observed = 0.0
    if lsl is not None:
        ppm_observed += float(np.sum(all_values < lsl))
    if usl is not None:
        ppm_observed += float(np.sum(all_values > usl))
    ppm_observed = ppm_observed / n_total * 1e6

    if percentile_mode:
        # capability.md §8 adım 8: dönüşüm başarısızsa gözlenen sayım.
        ppm_expected = ppm_observed
    elif sigma_zero:
        ppm_expected = 0.0
    else:
        ppm_parts = 0.0
        if lsl is not None and work_lsl is not None:
            ppm_parts += stats.norm.cdf((work_lsl - mean_w) / sigma_within)
        if usl is not None and work_usl is not None:
            ppm_parts += 1.0 - stats.norm.cdf((work_usl - mean_w) / sigma_within)
        ppm_expected = 1e6 * float(ppm_parts)
    yield_percent = (1.0 - ppm_expected / 1e6) * 100.0
    dpmo = ppm_expected  # fırsat sayısı = 1 (capability.md §1.4)

    # ---- 6. Cpk alt güven sınırı (bootstrap) -------------------- #
    bootstrap_n = int(kw.get("bootstrap_n", BOOTSTRAP_N_DEFAULT))
    bootstrap_seed = int(kw.get("bootstrap_seed", BOOTSTRAP_SEED_DEFAULT))
    cpk_lower = None
    if cpk is not None and np.isfinite(cpk) and not sigma_zero and not percentile_mode:
        # Bootstrap, raporlanan Cpk ile AYNI ölçekte (dönüşümlü ise
        # dönüşüm ölçeğinde) çalışır — karışık ölçek CI üretmez.
        if transformation in ("boxcox", "johnson") and work_values.shape[0] == n_total:
            sizes = [sg.shape[0] for sg in subgroups]
            boot_rows = np.split(work_values, np.cumsum(sizes)[:-1])
            boot_usl, boot_lsl = idx_usl, idx_lsl
        else:
            boot_rows = subgroups
            boot_usl, boot_lsl = usl, lsl
        cpk_lower = _bootstrap_cpk_lower(
            boot_rows, boot_usl, boot_lsl, within_method,
            n_boot=bootstrap_n, seed=bootstrap_seed,
        )
        cpk_lower = round(cpk_lower, 2) if cpk_lower is not None else None

    # ---- 7. Değerlendirme --------------------------------------- #
    assessment = {
        "automotive": _assess_cpk(cpk),
        "medical": _assess_cpk(cpk),
        "general": _assess_cpk(cpk),
        "target_used": {"automotive": CPK_TARGETS["automotive"],
                        "medical": CPK_TARGETS["medical"],
                        "general": CPK_TARGETS["general"]},
        "message_tr": _assessment_message_tr(cpk, distribution_fit),
    }

    # ---- 8. AnalysisResult çıktısı ------------------------------ #
    scalars: Dict[str, Dict] = {}
    def _put(key, value, label, fmt="%.4f"):
        if value is not None and np.isfinite(value):
            scalars[key] = {"value": float(value), "label_tr": label, "format": fmt}

    _put("cp", cp, "Cp (potansiyel yeterlilik, within)")
    _put("cpk", cpk, "Cpk (gerçek yeterlilik, within)")
    _put("pp", pp, "Pp (potansiyel performans, overall)")
    _put("ppk", ppk, "Ppk (gerçek performans, overall)")
    _put("cpm", cpm, "Cpm (hedef odaklı, Taguchi)")
    _put("cpu", cpu, "Cpu = (USL-X̄)/(3σ_within)")
    _put("cpl", cpl, "Cpl = (X̄-LSL)/(3σ_within)")
    _put("cpk_lower_confidence", cpk_lower, "Cpk alt %95 güven sınırı (bootstrap)", "%.2f")
    _put("ppm_expected", ppm_expected, "Beklenen PPM (normal varsayımı)", "%.1f")
    _put("ppm_observed", ppm_observed, "Gözlenen PPM (veriden sayım)", "%.1f")
    _put("yield_percent", yield_percent, "Verim (%)", "%.2f")
    _put("dpmo", dpmo, "DPMO", "%.1f")
    _put("sigma_within", sigma_within, "σ_within (alt grup içi)")
    _put("sigma_overall", sigma_overall, "σ_overall (genel)")
    _put("mean", mean, "Ortalama (X̄)")
    if ad_p is not None:
        _put("normality_p_value", ad_p, "Anderson-Darling p-değeri", "%.4f")
    _put("n_total", n_total, "Toplam gözlem sayısı", "%d")
    if target is not None:
        _put("target", target, "Hedef (T)")

    summary_rows = [
        {"metric": "distribution_fit", "label_tr": "Uygun dağılım",
         "value": distribution_fit},
        {"metric": "spec_type", "label_tr": "Spec tipi", "value": spec_type},
        {"metric": "within_method", "label_tr": "σ_within yöntemi",
         "value": within_method},
        {"metric": "transformation", "label_tr": "Dönüşüm", "value": transformation},
        {"metric": "confidence_method", "label_tr": "Güven sınırı yöntemi",
         "value": "bootstrap" if cpk_lower is not None else "na"},
    ]
    tables = [{
        "id": "capability_summary",
        "title_tr": "Yeterlilik özeti (metrikler)",
        "columns": [
            {"key": "metric", "label_tr": "Metrik", "type": "string"},
            {"key": "label_tr", "label_tr": "Açıklama", "type": "string"},
            {"key": "value", "label_tr": "Değer", "type": "string"},
        ],
        "rows": summary_rows,
    }]

    # Histogram grafiği (quality-dashboard.md §3.3 — Sturges bin sayısı).
    n_bins = int(np.ceil(1.0 + np.log2(n_total)))
    counts, bin_edges = np.histogram(all_values, bins=n_bins)
    hist_spec = {
        "bins": [
            {"start": float(bin_edges[i]), "end": float(bin_edges[i + 1]),
             "count": int(counts[i])}
            for i in range(n_bins)
        ],
        "spec_lines": {"usl": usl, "lsl": lsl, "target": target, "mean": mean},
        "normal_curve": bool(is_normal and not sigma_zero),
    }
    graphs = [{"id": "capability_histogram", "type": "histogram", "spec": hist_spec}]

    # capability.md §6 CapabilityOutput yapısı (ek kök anahtar).
    capability_payload = {
        "spec": {"usl": usl, "lsl": lsl, "target": target, "spec_type": spec_type},
        "sigma": {
            "within": sigma_within,
            "overall": sigma_overall,
            "within_method": within_method,
            "n_subgroups": len(subgroups),
            "subgroup_size": subgroup_size,
            "subgroup_sizes": [int(sg.shape[0]) for sg in subgroups],
        },
        "normality": {
            "test": "anderson_darling",
            "statistic": ad_stat,
            "p_value": ad_p,
            "is_normal": is_normal,
            "transformation": transformation,
            "boxcox_lambda": boxcox_lambda,
            "boxcox_shift": boxcox_shift,
            "johnson_type": johnson_type,
            "distribution_fit": distribution_fit,
        },
        "indices": {
            "cp": cp, "cpk": cpk, "pp": pp, "ppk": ppk, "cpm": cpm,
            "cpu": cpu, "cpl": cpl,
            "cpk_lower_confidence": cpk_lower,
            "confidence_level": CONFIDENCE_LEVEL,
            "confidence_method": "bootstrap" if cpk_lower is not None else None,
        },
        "ppm": {
            "expected": ppm_expected,
            "observed": ppm_observed,
            "yield_percent": yield_percent,
            "dpmo": dpmo,
        },
        "assessment": assessment,
        "summary": {
            "n_total": n_total, "mean": mean,
            "min": float(np.min(all_values)),
            "max": float(np.max(all_values)),
        },
    }

    narrative = _capability_narrative(
        cpk, cpk_lower, distribution_fit, is_normal, ad_p, ppm_expected,
        yield_percent, spec_type, usl, lsl, target,
        within_method=within_method,
    )

    result = {
        "scalars": scalars,
        "tables": tables,
        "graphs": graphs,
        "warnings": warnings,
        "capability": capability_payload,
        "distribution_fit": distribution_fit,
        "narrative": narrative,
    }

    # ---- 9. Varsayım kontrolleri + Güven Kartı -------------------- #
    # Hesaplama mantığı yukarıda aynen korundu; burada yalnızca
    # rules.assumptions kontrolleri, Güven Kartı ve yorum eklenir
    # (CHECKS_BY_ANALYSIS["capability_analysis"]).
    return attach_checks(
        result,
        "capability_analysis",
        values=all_values,
        context={
            "subgroup_sizes": [int(sg.shape[0]) for sg in subgroups],
            "n_subgroups": len(subgroups),
            "purpose": "capability",
            "analysis_type": "capability",
        },
    )


def _assessment_message_tr(cpk, distribution_fit) -> str:
    """Assessment.message_tr — capability.md §7 şablonuna uygun özet."""

    if cpk is None or not np.isfinite(cpk):
        return "Cpk hesaplanamadı (varyans sıfır veya tanımsız)."
    if cpk < CPK_MARGINAL_MIN:
        yorum = "YETERSİZ — acil iyileştirme gerekli"
    elif cpk < CPK_CAPABLE_MIN:
        yorum = "MARJİNAL — iyileştirme planı yapılmalı"
    elif cpk < CPK_EXCELLENT_MIN:
        yorum = "YETERLİ — otomotiv hedefi (1.67) için iyileştirme fırsatı var"
    else:
        yorum = "İYİ/ÜSTÜN — otomotiv hedefleri karşılanıyor"
    if distribution_fit not in ("normal",):
        yorum += f" (dağılım: {distribution_fit} — dikkatle yorumlayın)"
    return yorum


# capability_result şablonu slotları (rules/templates/capability_result.json).
_CPK_YORUM_TR = {
    "inadequate": "YETERSİZ",
    "marginal": "MARJİNAL",
    "adequate": "YETERLİ",
    "excellent": "İYİ/ÜSTÜN",
}


def _capability_narrative(
    cpk, cpk_lower, distribution_fit, is_normal, ad_p,
    ppm_expected, yield_percent, spec_type, usl, lsl, target,
    within_method: Optional[str] = None,
) -> Dict:
    """Yorum — NarrativeEngine (capability_result şablonu) ile üretilir.

    Birinci paragraf şablon motorundan (koşullu varyant + slot doldurma);
    ikinci paragraf spec/PPM/verim ayrıntısı (şablon dışı ek bilgi).
    Motor çalışamazsa yalnızca ayrıntı paragrafı döner.
    """

    params = {
        "cpk": cpk if cpk is not None and np.isfinite(cpk) else "N/A",
        "yorum": _CPK_YORUM_TR[_assess_cpk(cpk)],
        "normal": bool(is_normal and distribution_fit == "normal"),
        "p_degeri": format_p_tr(ad_p) if ad_p is not None else "N/A",
        "durum": (
            "hedefi karşılıyor"
            if cpk is not None and np.isfinite(cpk) and cpk >= CPK_CAPABLE_MIN
            else "hedefin altında"
        ),
    }
    paragraphs: List[str] = []
    try:
        rendered = narrative_engine().render("capability_result", params)
        paragraphs.extend(rendered.get("paragraphs_tr") or [])
    except (KeyError, ValueError, OSError):
        paragraphs = []
    paragraphs.append(
        _capability_narrative_tr(
            cpk, cpk_lower, distribution_fit, is_normal, ad_p,
            ppm_expected, yield_percent, spec_type, usl, lsl, target,
        )
    )
    return {
        "template_id": "capability_result",
        "paragraphs_tr": paragraphs,
        "params": {
            "cpk": cpk, "distribution_fit": distribution_fit,
            "spec_type": spec_type, "method": within_method,
            "yorum": params["yorum"], "normal": params["normal"],
            "p_degeri": params["p_degeri"], "durum": params["durum"],
        },
    }


def _capability_narrative_tr(
    cpk, cpk_lower, distribution_fit, is_normal, ad_p,
    ppm_expected, yield_percent, spec_type, usl, lsl, target,
) -> str:
    """capability.md §7 Türkçe yorum şablonu (koşullu varyant)."""

    if spec_type == "two_sided":
        spec_txt = f"LSL={lsl}, USL={usl}, Hedef={target}"
    elif spec_type == "upper_only":
        spec_txt = f"USL={usl} (tek taraflı üst)"
    else:
        spec_txt = f"LSL={lsl} (tek taraflı alt)"
    norm_txt = (
        f"Normal (AD p={ad_p:.4f})" if is_normal and ad_p is not None
        else f"Normal DEĞİL → {distribution_fit}"
    )
    cpk_txt = f"Cpk = {cpk:.3f}" if cpk is not None and np.isfinite(cpk) else "Cpk = N/A"
    if cpk_lower is not None:
        cpk_txt += f" (Alt %95 GS = {cpk_lower:.2f})"
    return (
        f"Süreç Yeterlilik Raporu — Spec: {spec_txt}. {norm_txt}. "
        f"{cpk_txt}. PPM Beklenen: {ppm_expected:.0f}, "
        f"Verim: {yield_percent:.2f}%."
    )


def _bootstrap_cpk_lower(
    subgroups: List[np.ndarray],
    usl: Optional[float],
    lsl: Optional[float],
    within_method: str,
    n_boot: int,
    seed: int,
) -> Optional[float]:
    """Cpk alt güven sınırı — bootstrap (capability.md §4.2, V1 zorunlu).

    Alt grup yapısı korunarak (alt gruplar yeniden örnekleminde) her
    tekrar için Cpk yeniden hesaplanır; %5 percentil alt sınırdır.
    Deterministik: ``np.random.default_rng(seed)``.
    """

    rng = np.random.default_rng(seed)
    m = len(subgroups)
    boot_cpks: List[float] = []
    for _ in range(n_boot):
        if m == 1:
            arr = subgroups[0]
            sample = rng.choice(arr, size=arr.shape[0], replace=True)
            boot_subgroups = [sample]
        else:
            idx = rng.integers(0, m, size=m)
            boot_subgroups = [subgroups[j] for j in idx]
        vals = (
            boot_subgroups[0]
            if m == 1
            else np.concatenate([np.asarray(sg, dtype=np.float64) for sg in boot_subgroups])
        )
        sigma_w, _, _ = _sigma_within_from_subgroups(boot_subgroups)
        if sigma_w == 0 or not np.isfinite(sigma_w):
            continue
        mean_b = float(np.mean(vals))
        cpk_b = _cpk_value(mean_b, sigma_w, usl, lsl)
        if cpk_b is not None and np.isfinite(cpk_b):
            boot_cpks.append(cpk_b)
    if len(boot_cpks) < max(100, n_boot // 20):
        return None
    return float(np.percentile(boot_cpks, 5.0))

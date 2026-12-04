"""Ölçüt — temel istatistik analizleri: ortak yardımcılar.

Bu modül ``basic/`` paketindeki beş analiz için ortak parçaları içerir:

- Listwise NaN/Inf temizliği + ``n_raw`` / ``n_used`` / ``n_dropped`` raporu
- CTRL-NORM kanonik eşikleri (02-normality.md §4):
  ``p >= 0.05`` → pass, ``0.01 <= p < 0.05`` → warn, ``p < 0.01`` → fail
- Normallik bataryası: Anderson-Darling (Stephens 1974 A²* + p formülleri,
  §5.1 birebir), Shapiro-Wilk (scipy/Royston), Ryan-Joiner (normal skorlar
  korelasyonu; p Royston 1993 Shapiro-Francia yaklaşımı — dev-notundaki
  Fisher-z yaklaşımı r≈1'de dejenere p verdiği için sound olanı kullanılır)
- Grubbs aykırı değer testi (manuel; R outliers paketi p-değeri ile aynı)
- AnalysisResult kurucuları (scalars/tables/graphs) ve ``finalize()``:
  pipeline.attach_checks entegrasyonu + özel CTRL kontrolleri + ``assumptions``
  tablosu

Formüller docs/spec/basic/01,02,04,07'den. Türkçe docstring, kod İngilizce.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import stats as sps

from ..pipeline import attach_checks, checks_to_dicts, report_card_to_dict
from rules.check import (
    Check,
    CHECK_STATUS_FAIL,
    CHECK_STATUS_NA,
    CHECK_STATUS_PASS,
    CHECK_STATUS_WARN,
)
from rules.report_card import build_report_card

__all__ = [
    "as_float_1d",
    "clean_1d",
    "finalize",
    "grubbs_test",
    "normality_battery",
    "norm_check",
    "p_display",
    "status_from_p",
    "table",
    "graph",
    "scalar_put",
]

# Check ID → görünen ad (assumptions tablosu için).
CHECK_NAMES_TR: Dict[str, str] = {
    "missing_data": "Eksik veri",
    "sample_size": "Örneklem büyüklüğü",
    "constant_column": "Sabit kolon",
    "outliers": "Aykırı değer",
    "skewness": "Çarpıklık (g₁)",
    "kurtosis": "Basıklık (g₂)",
    "CTRL-MISSING": "Eksik veri",
    "CTRL-MIN-N": "Minimum n",
    "CTRL-NORM": "Normallik (AD/SW/RJ)",
    "CTRL-NORM-CONSISTENCY": "Testler arası tutarlılık",
    "CTRL-EQ-VAR": "Eşit varyans (Levene)",
    "CTRL-OUTLIER": "Aykırı değer (Grubbs)",
    "reg_normallik": "Artık normalliği",
    "reg_baguszluk": "Artık bağımsızlığı",
    "reg_esit_varyans": "Eşit varyans",
    "reg_model_anlami": "Model anlamlılığı",
    "reg_coklu_baginti": "Çoklu bağlantı",
    "reg_veri_hacmi": "Veri hacmi",
}


# --------------------------------------------------------------------------- #
# Girdi temizliği
# --------------------------------------------------------------------------- #


def as_float_1d(values: Any, name: str = "data") -> np.ndarray:
    """Girdiyi 1B float64 dizisine çevirir (NaN/Inf dokunmaz)."""

    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim == 0:
        arr = arr.reshape(1)
    if arr.ndim != 1:
        raise ValueError(f"{name} tek boyutlu sayısal dizi olmalıdır (gelen: {arr.ndim}B).")
    return arr


def clean_1d(values: Any, name: str = "data") -> Tuple[np.ndarray, int, int, int]:
    """Listwise temizlik: NaN/Inf siler; (arr, n_raw, n_used, n_dropped) döner."""

    raw = as_float_1d(values, name)
    arr = raw[np.isfinite(raw)]
    return arr, int(raw.size), int(arr.size), int(raw.size - arr.size)


# --------------------------------------------------------------------------- #
# AnalysisResult kurucuları
# --------------------------------------------------------------------------- #


def scalar_put(scalars: Dict[str, Dict], key: str, value: Any, label_tr: str,
               fmt: str = "%.4f") -> None:
    """Scalar ekle (None/NaN/Inf atlanır; capability deseniyle birebir)."""

    if value is None:
        return
    v = float(value)
    if not np.isfinite(v):
        return
    scalars[key] = {"value": round(v, 6), "label_tr": label_tr, "format": fmt}


def col(key: str, label_tr: str, type_: str = "number", fmt: Optional[str] = None) -> Dict:
    c: Dict[str, Any] = {"key": key, "label_tr": label_tr, "type": type_}
    if fmt:
        c["format"] = fmt
    return c


def table(table_id: str, title_tr: str, columns: List[Dict], rows: List[Dict]) -> Dict:
    return {"id": table_id, "title_tr": title_tr, "columns": columns, "rows": rows}


def graph(graph_id: str, graph_type: str, spec: Dict) -> Dict:
    return {"id": graph_id, "type": graph_type, "spec": spec}


def r6(value: Any, digits: int = 6) -> Optional[float]:
    """Yuvarla; None/NaN/Inf → None (JSON-safe)."""

    if value is None:
        return None
    v = float(value)
    if not np.isfinite(v):
        return None
    return round(v, digits)


def p_display(p: Optional[float]) -> str:
    """p gösterimi (spec ortak kural): p<0.001 → '<0,001'; aksi '0,023'."""

    if p is None or not np.isfinite(p):
        return "-"
    if p < 0.001:
        return "<0,001"
    return f"{p:.3f}".replace(".", ",")


# --------------------------------------------------------------------------- #
# CTRL-NORM kanonik eşikleri
# --------------------------------------------------------------------------- #

_WARN_P = 0.01


def status_from_p(p: Optional[float], alpha: float = 0.05) -> str:
    """Kanok CTRL-NORM/CTRL-EQ-VAR eşikleri: pass / warn / fail / na."""

    if p is None or not np.isfinite(p):
        return CHECK_STATUS_NA
    if p >= alpha:
        return CHECK_STATUS_PASS
    if p >= _WARN_P:
        return CHECK_STATUS_WARN
    return CHECK_STATUS_FAIL


_STATUS_ORDER = {CHECK_STATUS_PASS: 0, CHECK_STATUS_NA: 0,
                 CHECK_STATUS_WARN: 1, CHECK_STATUS_FAIL: 2}


def worst_status(statuses: Sequence[str]) -> str:
    """fail > warn > pass/na — batarya birleşik kararı (02-normality §5.4)."""

    real = [s for s in statuses if s in (CHECK_STATUS_WARN, CHECK_STATUS_FAIL)]
    if not real:
        return CHECK_STATUS_PASS
    return max(real, key=lambda s: _STATUS_ORDER[s])


# --------------------------------------------------------------------------- #
# Normallik bataryası (02-normality.md §5 birebir)
# --------------------------------------------------------------------------- #


def _stephens_ad_p(a2_star: float) -> float:
    """Stephens (1974) parçalı p-değeri formülleri (02-normality §5.1)."""

    if a2_star <= 0.2:
        e = -13.436 + 101.14 * a2_star - 223.73 * a2_star ** 2
        return float(min(1.0, max(0.0, 1.0 - math.exp(-e)))) if e < 700 else 1.0
    if a2_star <= 0.34:
        e = -8.318 + 42.796 * a2_star - 59.938 * a2_star ** 2
        return float(min(1.0, max(0.0, 1.0 - math.exp(-e)))) if e < 700 else 1.0
    if a2_star <= 0.6:
        return float(min(1.0, math.exp(0.9177 - 4.279 * a2_star - 1.38 * a2_star ** 2)))
    return float(min(1.0, math.exp(1.2937 - 5.709 * a2_star + 0.0186 * a2_star ** 2)))


def anderson_darling_star(arr: np.ndarray) -> Tuple[float, float]:
    """Modifiye A²* (Stephens 1974): scipy ham A² + manuel düzeltme + p."""

    n = int(arr.size)
    a2 = float(sps.anderson(arr, dist="norm").statistic)
    a2_star = a2 * (1.0 + 0.75 / n + 2.25 / n ** 2)
    return a2_star, _stephens_ad_p(a2_star)


def ryan_joiner(arr: np.ndarray) -> Tuple[float, float]:
    """Ryan-Joiner r (Blom normal skorları korelasyonu) + p (Royston 1993 SF)."""

    n = int(arr.size)
    x = np.sort(arr)
    m = sps.norm.ppf((np.arange(1, n + 1) - 0.375) / (n + 0.25))
    r = float(np.corrcoef(x, m)[0, 1])
    w = r * r  # Shapiro-Francia W'
    if w >= 1.0:
        return r, 1.0
    u = math.log(n)
    y = math.log(1.0 - w)
    mu = -1.2725 + 1.0521 * (math.log(u) - u)
    sig = 1.0308 - 0.26758 * (math.log(u) + 2.0 / u)
    z = (y - mu) / sig
    return r, float(sps.norm.sf(z))


def normality_battery(arr: np.ndarray, alpha: float = 0.05) -> Dict[str, Any]:
    """AD + SW + RJ bataryası. test sözlükleri, overall_status, primary döner.

    - std = 0 (sabit veri): tüm testler p=0 → fail, ``degenerate=True``
    - AD: n ≥ 3 (n < 8 düşük güç notu); SW: 3 ≤ n ≤ 5000; RJ: 4 ≤ n ≤ 1000
    """

    n = int(arr.size)
    out: Dict[str, Any] = {"n": n, "degenerate": False, "by": {}, "tests": []}
    std = float(np.std(arr, ddof=1)) if n >= 2 else 0.0

    if std <= 0.0:
        out["degenerate"] = True
        for name, label in (("anderson_darling", "Anderson-Darling"),
                            ("shapiro_wilk", "Shapiro-Wilk"),
                            ("ryan_joiner", "Ryan-Joiner")):
            t = {"test": name, "label": label, "statistic": None, "p": 0.0,
                 "status": CHECK_STATUS_FAIL, "available": True,
                 "note": "sıfır varyans: normallik tanımsız"}
            out["tests"].append(t)
            out["by"][name] = t
        out["overall_status"] = CHECK_STATUS_FAIL
        out["primary"] = "anderson_darling"
        out["consistent"] = True
        return out

    def _add(name: str, label: str, stat: Optional[float], p: Optional[float],
             available: bool, note: str = "") -> None:
        status = status_from_p(p, alpha) if available else CHECK_STATUS_NA
        t = {"test": name, "label": label, "statistic": stat, "p": p,
             "status": status, "available": available, "note": note}
        out["tests"].append(t)
        out["by"][name] = t

    if n >= 3:
        ad_stat, ad_p = anderson_darling_star(arr)
        _add("anderson_darling", "Anderson-Darling", ad_stat, ad_p, True,
             "düşük güç: n < 8" if n < 8 else "")
    else:
        _add("anderson_darling", "Anderson-Darling", None, None, False, "n < 3")

    if 3 <= n <= 5000:
        sw_stat, sw_p = (float(v) for v in sps.shapiro(arr))
        _add("shapiro_wilk", "Shapiro-Wilk", sw_stat, sw_p, True, "")
    else:
        _add("shapiro_wilk", "Shapiro-Wilk", None, None, False,
             "n < 3 veya n > 5000")

    if 4 <= n <= 1000:
        rj_stat, rj_p = ryan_joiner(arr)
        _add("ryan_joiner", "Ryan-Joiner", rj_stat, rj_p, True, "")
    else:
        _add("ryan_joiner", "Ryan-Joiner", None, None, False, "n < 4 veya n > 1000")

    statuses = [t["status"] for t in out["tests"] if t["available"]]
    out["overall_status"] = worst_status(statuses) if statuses else CHECK_STATUS_NA
    # Birincil: n ≥ 8 → AD; değilse SW (02-normality §4 kuralı)
    primary = "anderson_darling" if n >= 8 else "shapiro_wilk"
    if not out["by"][primary]["available"]:
        primary = next((t["test"] for t in out["tests"] if t["available"]),
                       "anderson_darling")
    out["primary"] = primary
    uniq = {t["status"] for t in out["tests"] if t["available"]}
    out["consistent"] = len(uniq) <= 1
    return out


_STATUS_WEIGHT = {CHECK_STATUS_PASS: 1, CHECK_STATUS_WARN: 2,
                  CHECK_STATUS_FAIL: 3, CHECK_STATUS_NA: 0}

_STATUS_TR = {CHECK_STATUS_PASS: "sağlanıyor", CHECK_STATUS_WARN: "şüpheli (sınırda)",
              CHECK_STATUS_FAIL: "reddediliyor", CHECK_STATUS_NA: "değerlendirilemedi"}


def norm_check(values: Any, alpha: float = 0.05, group: Optional[str] = None,
               force_na_below8: bool = False) -> Check:
    """CTRL-NORM kontrolü: bir grubun normallik bataryası (kanonik eşikler).

    force_na_below8=True iken 3 ≤ n < 8 → durum ``na`` (02-normality: AD
    gücü düşük; sonuçlara göre karar verilmez, açıklama message_tr'de).
    """

    arr, _n_raw, n, _d = clean_1d(values)
    prefix = f"Grup {group}: " if group else ""
    if n < 3:
        return Check(
            check="CTRL-NORM", status=CHECK_STATUS_NA,
            evidence={"n": n, "reason": "n < 3"},
            message_tr=f"{prefix}Gözlem sayısı n={n} < 3; normallik testi yapılamaz.",
            remedy_tr="En az 3 gözlem toplayın; n ≥ 8 önerilir (AD gücü için).",
            weight=0,
        )

    b = normality_battery(arr, alpha)
    by = b["by"]
    evidence = {
        "n": n, "primary": b["primary"], "degenerate": b["degenerate"],
        "ad_star": r6(by["anderson_darling"]["statistic"]), "ad_p": r6(by["anderson_darling"]["p"]),
        "sw_stat": r6(by["shapiro_wilk"]["statistic"]), "sw_p": r6(by["shapiro_wilk"]["p"]),
        "rj_stat": r6(by["ryan_joiner"]["statistic"]), "rj_p": r6(by["ryan_joiner"]["p"]),
        "alpha": alpha,
    }
    status = b["overall_status"]
    low_power = n < 8
    if low_power and force_na_below8:
        status = CHECK_STATUS_NA
    prim = by[b["primary"]]
    stat_v, p_v = prim["statistic"], prim["p"]

    if b["degenerate"]:
        msg = f"{prefix}Sıfır varyans: normallik tanımsızdır."
    elif status == CHECK_STATUS_NA:
        msg = (f"{prefix}n={n} < 8: Anderson-Darling gücü düşük; normallik "
               "sonucu 'na' kabul edilir (Shapiro-Wilk referans: "
               f"p={p_display(p_v)}).")
    else:
        msg = (f"{prefix}{prim['label']}: istatistik="
               f"{'-' if stat_v is None else f'{stat_v:.4f}'}, "
               f"p={p_display(p_v)} → normallik {_STATUS_TR[status]}.")

    remedy = {
        CHECK_STATUS_PASS: "Normallik sağlanıyor; parametrik yöntemler uygundur.",
        CHECK_STATUS_WARN: ("Parametrik testlerde dikkat; robust/nonparametrik "
                            "alternatif değerlendirin."),
        CHECK_STATUS_FAIL: ("Veri dönüşümü (log, sqrt, Box-Cox) deneyin veya "
                            "nonparametrik yöntemlere geçin."),
        CHECK_STATUS_NA: "Mümkünse n ≥ 8 gözlem toplayın (AD gücü için).",
    }[status]
    return Check(check="CTRL-NORM", status=status, evidence=evidence,
                 message_tr=msg, remedy_tr=remedy,
                 weight=_STATUS_WEIGHT[status])


# --------------------------------------------------------------------------- #
# Grubbs aykırı değer testi (manuel; spec 01 dev-notu)
# --------------------------------------------------------------------------- #


def grubbs_test(arr: np.ndarray) -> Tuple[Optional[float], Optional[float]]:
    """Çift yönlü Grubbs: (G_max, p). n < 3 veya std = 0 → (None, None)."""

    n = int(arr.size)
    if n < 3:
        return None, None
    s = float(np.std(arr, ddof=1))
    if s <= 0.0:
        return 0.0, 1.0
    g = float(np.max(np.abs(arr - arr.mean())) / s)
    denom = (n - 1) - g * g
    if denom <= 0.0:
        return g, 0.0
    t_obs = (n - 2) * math.sqrt(g * g / denom)
    p = min(1.0, 2.0 * float(sps.t.sf(t_obs, n - 2)))
    return g, p


def fence_outliers(arr: np.ndarray, iqr_mult: float = 1.5) -> List[float]:
    """Tukey 1.5×IQR çitleri dışındaki değerler (raporlama amaçlı)."""

    if arr.size < 2:
        return []
    q1, q3 = np.percentile(arr, [25.0, 75.0])
    iqr = q3 - q1
    lo, hi = q1 - iqr_mult * iqr, q3 + iqr_mult * iqr
    return [float(v) for v in arr[(arr < lo) | (arr > hi)]]


# --------------------------------------------------------------------------- #
# Ortak CTRL kontrolleri (CTRL-MISSING / CTRL-MIN-N / CTRL-OUTLIER)
# --------------------------------------------------------------------------- #


def missing_check(n_raw: int, n_used: int, alpha: float = 0.05) -> Check:
    """CTRL-MISSING: listwise silme raporu; >%50 oran → fail."""

    dropped = n_raw - n_used
    ratio = dropped / n_raw if n_raw else 0.0
    if dropped == 0:
        return Check(check="CTRL-MISSING", status=CHECK_STATUS_PASS,
                     evidence={"n_raw": n_raw, "n_used": n_used, "n_dropped": 0},
                     message_tr="Eksik veri yok.",
                     remedy_tr="Gerek yok.", weight=1)
    status = CHECK_STATUS_FAIL if ratio > 0.5 else CHECK_STATUS_WARN
    return Check(
        check="CTRL-MISSING", status=status,
        evidence={"n_raw": n_raw, "n_used": n_used, "n_dropped": dropped,
                  "drop_ratio": round(ratio, 4)},
        message_tr=f"{dropped} satır eksik veri nedeniyle çıkarıldı (listwise).",
        remedy_tr=("Eksik veri oranı >%50: örneklem yetersiz; sonuçlar yalnızca "
                   "referans. Mekanizmayı (MCAR/MAR/MNAR) inceleyin."
                   if status == CHECK_STATUS_FAIL else
                   "Eksik veri mekanizmasını inceleyin; gerekiyorsa çoklu dolgu uygulayın."),
        weight=2 if status == CHECK_STATUS_FAIL else 1,
    )


# --------------------------------------------------------------------------- #
# Sonuç birleştirme (attach_checks entegrasyonu)
# --------------------------------------------------------------------------- #


def finalize(result: Dict[str, Any], analysis_id: str, values: Any,
             checks: List[Check], narrative: Dict[str, Any],
             context: Optional[Dict] = None) -> Dict[str, Any]:
    """Sonuca kontroller + Güven Kartı + yorum ekler (attach_checks deseni).

    ``checks`` kanonik CTRL bataryası (spec eşikleriyle) üretilmiştir;
    ``attach_checks`` zarf/yorum üretimini üstlenir, kart bu listeyle
    yeniden kurulur. ``assumptions`` tablosu kontrollerden türetilir.
    """

    result = attach_checks(
        result, analysis_id, values,
        context=context, checks_spec=[], narrative=narrative,
    )
    result["checks"] = checks_to_dicts(checks)
    result["report_card"] = report_card_to_dict(build_report_card(checks))
    result["narrative"] = narrative  # TR şablon metinleri korunur

    rows = [{
        "id": c["check"],
        "name_tr": CHECK_NAMES_TR.get(c["check"], c["check"]),
        "status": c["status"],
        "evidence": c["evidence"],
        "message_tr": c["message_tr"],
        "solution_tr": c["remedy_tr"],
    } for c in result["checks"]]
    if rows:
        result["tables"].append(table(
            "assumptions", "Varsayım Kontrolleri (Güven Kartı)",
            [col("id", "ID", "text"), col("name_tr", "Adı", "text"),
             col("status", "Durum", "text"), col("evidence", "Kanıt", "object"),
             col("message_tr", "Açıklama", "text"),
             col("solution_tr", "Çözüm Önerisi", "text")],
            rows,
        ))
    return result


def simple_narrative(template_id: str, paragraphs: List[str],
                     params: Dict[str, Any]) -> Dict[str, Any]:
    """NarrativeEngine-uyumlu yorum sözlüğü üretir."""

    return {"template_id": template_id, "paragraphs_tr": paragraphs,
            "params": params}

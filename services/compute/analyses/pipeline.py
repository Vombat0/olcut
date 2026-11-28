"""Ölçüt — Analiz orkestrasyon katmanı (pipeline).

İki katmanı birleştirir:

1. ``analyses`` paketindeki saf hesaplama fonksiyonları (SPC, yeterlilik, pano)
2. ``rules`` paketindeki varsayım kontrolleri, Güven Kartı ve yorum şablonları

``run_with_checks`` herhangi bir analiz fonksiyonunu sarar:

1. ``compute_fn(...)`` ile ham sonucu üretir,
2. ``checks_spec``'teki kontrolleri (``rules.assumptions``) hata izolasyonlu
   çalıştırır — bir kontrol çökerse ``status="na"`` döner, analiz devam eder,
3. ``build_report_card(checks)`` ile Güven Kartı üretir,
4. ``NarrativeEngine`` ile sade dil yorumu üretir,
5. hepsini tek ``AnalysisResult`` sözlüğünde birleştirir.

Sözleşme: ``packages/contracts/AnalysisResult.json`` — ``checks`` ve
``report_card`` alanları opsiyonel tanımlıdır; bu katman analiz sonuçlarına
doldurur. Eski alanlar (``scalars``, ``tables``, ``graphs``, ...) aynen korunur.

Deterministiktir: LLM / API çağrısı yoktur.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

import numpy as np

from rules.assumptions import (
    check_capability_normality,
    check_constant_column,
    check_missing_data,
    check_outliers,
    check_process_stability,
    check_sample_size,
    check_subgroup_size,
)
from rules.check import CHECK_STATUS_FAIL, CHECK_STATUS_NA, Check
from rules.narrative import NarrativeEngine
from rules.report_card import ReportCard, build_report_card

__all__ = [
    "AVAILABLE_CHECKS",
    "CHECKS_BY_ANALYSIS",
    "attach_checks",
    "build_report_card_dict",
    "checks_to_dicts",
    "narrative_engine",
    "report_card_to_dict",
    "resolve_checks_spec",
    "run_checks",
    "run_with_checks",
]

# --------------------------------------------------------------------------- #
# Analiz → kontrol eşlemesi
# --------------------------------------------------------------------------- #

# Kontrol kartları (değişkenler ve nitelikler) — ortak kontrol seti.
CHART_CHECKS: List[str] = [
    "process_stability",
    "subgroup_size",
    "sample_size",
    "missing_data",
    "constant_column",
]

# Yeterlilik analizi — capability.md §2 (normallik ön kontrolü) ve
# data-requirements.md (örneklem, aykırı değer, eksik veri).
CAPABILITY_CHECKS: List[str] = [
    "capability_normality",
    "process_stability",
    "sample_size",
    "outliers",
    "missing_data",
]

# Kalite panosu — her iki setin birleşimi (quality-dashboard.md §3.6.1).
ALL_CHECKS: List[str] = sorted(set(CHART_CHECKS) | set(CAPABILITY_CHECKS))

CHECKS_BY_ANALYSIS: Dict[str, List[str]] = {
    "imr_chart": list(CHART_CHECKS),
    "xbar_r_chart": list(CHART_CHECKS),
    "xbar_s_chart": list(CHART_CHECKS),
    "p_chart": list(CHART_CHECKS),
    "np_chart": list(CHART_CHECKS),
    "c_chart": list(CHART_CHECKS),
    "u_chart": list(CHART_CHECKS),
    "capability_analysis": list(CAPABILITY_CHECKS),
    "quality_dashboard": list(ALL_CHECKS),
}

# Kayıtlı kontrol fonksiyonları (bilgi amaçlı; çağrı _invoke_check içinde).
_CHECK_FUNCS: Dict[str, Callable[..., Check]] = {
    "capability_normality": check_capability_normality,
    "constant_column": check_constant_column,
    "missing_data": check_missing_data,
    "outliers": check_outliers,
    "process_stability": check_process_stability,
    "sample_size": check_sample_size,
    "subgroup_size": check_subgroup_size,
}
AVAILABLE_CHECKS: List[str] = sorted(_CHECK_FUNCS)

# Bu anahtarlar kontrollerin parametreleridir; compute_fn'e geçirilmez.
_CHECK_ONLY_KEYS = frozenset({
    "analysis_id",
    "cl", "ucl", "lcl", "sigma_within",
    "n_subgroups", "subgroup_sizes", "purpose",
    "minimum_n", "analysis_type",
    "alpha", "allow_clt", "n_threshold",
    "iqr_mult", "modified_z_threshold",
})

# attach_checks'te stability_values="otomatik" anlamına gelen işaretçi.
_AUTO = object()


# --------------------------------------------------------------------------- #
# JSON güvenli dönüştürme (AnalysisResult sözleşmesi: allow_nan=False)
# --------------------------------------------------------------------------- #


def _json_safe(obj: Any) -> Any:
    """Numpy türlerini yerel Python türlerine; NaN/Inf'i None'a çevirir.

    ``json.dumps(..., allow_nan=False)`` sözleşmesini garanti eder.
    """

    if obj is None or isinstance(obj, (str, bool)):
        return obj
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        f = float(obj)
        return f if np.isfinite(f) else None
    if isinstance(obj, int):
        return obj
    if isinstance(obj, np.ndarray):
        return _json_safe(obj.tolist())
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, Check):
        return check_to_dict(obj)
    if isinstance(obj, ReportCard):
        return report_card_to_dict(obj)
    return str(obj)


def check_to_dict(check: Check) -> Dict[str, Any]:
    """``Check`` nesnesini AnalysisResult.checks şemasına uygun sözlüğe çevirir."""

    return {
        "check": str(check.check),
        "status": str(check.status),
        "evidence": _json_safe(check.evidence),
        "message_tr": str(check.message_tr),
        "remedy_tr": str(check.remedy_tr),
        "weight": int(check.weight),
    }


def checks_to_dicts(checks: List[Check]) -> List[Dict[str, Any]]:
    """Kontrol listesini JSON-güvenli sözlük listesine çevirir."""

    return [check_to_dict(c) for c in checks]


def report_card_to_dict(card: ReportCard) -> Dict[str, Any]:
    """Güven Kartını AnalysisResult.report_card şemasına uygun sözlüğe çevirir."""

    result = {
        "status": str(card.status),
        "score": _json_safe(card.score),
        "summary_tr": str(card.summary_tr),
        "details": _json_safe(card.details),
    }
    # Üst düzey counts, applicable_checks, skipped_checks ekle (KUSUR 2 düzeltmesi)
    if hasattr(card, "counts") and card.counts:
        result["counts"] = _json_safe(card.counts)
    if hasattr(card, "applicable_checks"):
        result["applicable_checks"] = _json_safe(card.applicable_checks)
    if hasattr(card, "skipped_checks"):
        result["skipped_checks"] = _json_safe(card.skipped_checks)
    return result


def build_report_card_dict(checks: List[Check]) -> Dict[str, Any]:
    """Kontrol listesinden doğrudan JSON-güvenli Güven Kartı sözlüğü üretir."""

    return report_card_to_dict(build_report_card(checks))


# --------------------------------------------------------------------------- #
# Girdi yardımcıları
# --------------------------------------------------------------------------- #


def _flatten_values(data: Any) -> np.ndarray:
    """Düz dizi veya alt grup satırlarından tek boyutlu dizi üretir.

    - ``[1, 2, 3]`` / 1B dizi → olduğu gibi
    - ``[[10, 12], [11, 13]]`` / 2B dizi → satırlar birleştirilerek düzleştirilir
    """

    if isinstance(data, np.ndarray):
        arr = data
    elif (
        isinstance(data, (list, tuple))
        and len(data) > 0
        and all(isinstance(r, (list, tuple, np.ndarray)) for r in data)
    ):
        parts = [np.asarray(r, dtype=np.float64).ravel() for r in data]
        return np.concatenate(parts) if parts else np.array([], dtype=np.float64)
    else:
        arr = np.asarray(data)
    if arr.ndim == 0:
        arr = arr.reshape(1)
    return arr.ravel()


def _plotted_values(result: Dict[str, Any]) -> Optional[np.ndarray]:
    """Kontrol kartı sonucundan çizilen noktaları çıkarır (varsa).

    Kart analizlerinde ``process_stability`` kontrolü, ham veri değil
    kart ÜZERİNDEKİ noktalar ve kartın kendi limitleriyle değerlendirilir
    (Nelson ihlalleri kart hesabıyla tutarlı olur).
    """

    chart = result.get("chart") if isinstance(result, dict) else None
    tables = result.get("tables") if isinstance(result, dict) else None
    if not isinstance(chart, dict) or not isinstance(tables, list) or not tables:
        return None
    first = tables[0]
    if not isinstance(first, dict) or first.get("id") != "chart_points":
        return None
    rows = first.get("rows") or []
    vals = [row.get("value") for row in rows if isinstance(row, dict)]
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    try:
        return np.asarray(vals, dtype=np.float64)
    except (TypeError, ValueError):
        return None


def _chart_context(result: Dict[str, Any], context: Optional[Dict]) -> Dict[str, Any]:
    """Kart sonucundan limit / alt grup kanıtını çıkarıp bağlamı zenginleştirir."""

    ctx = dict(context or {})
    chart = result.get("chart") if isinstance(result, dict) else None
    overall = chart.get("overall") if isinstance(chart, dict) else None
    if isinstance(overall, dict):
        for key in ("cl", "ucl", "lcl", "sigma_within"):
            if overall.get(key) is not None and ctx.get(key) is None:
                ctx[key] = overall[key]
        if ctx.get("n_subgroups") is None and overall.get("n_subgroups") is not None:
            ctx["n_subgroups"] = overall["n_subgroups"]
        if not ctx.get("subgroup_sizes") and overall.get("subgroup_sizes"):
            ctx["subgroup_sizes"] = list(overall["subgroup_sizes"])
    return ctx


# --------------------------------------------------------------------------- #
# Kontrol çalıştırma (hata izolasyonlu)
# --------------------------------------------------------------------------- #


def _invoke_check(check_id: str, values: Any, context: Optional[Dict]) -> Check:
    """Tek kontrolü, imzasına uygun parametrelerle çalıştırır.

    Her kontrolün ``rules.assumptions`` içindeki kendi imzası vardır; burada
    tekdüze ``(check_id, values, context)`` arayüzünü imzalara çevirir.
    Bilinmeyen kontrol kimlikleri ``na`` döner (izolasyon).
    """

    ctx = context or {}

    if check_id == "process_stability":
        # Nelson ihlalleri kart hesabıyla aynı limitlerde değerlendirilir;
        # limitler verilmezse kontrol kendi limitlerini veriden türetir.
        # violations_override varsa (örn. quality_dashboard'tan), yeniden hesaplama atlanır.
        return check_process_stability(
            values,
            cl=ctx.get("cl"),
            ucl=ctx.get("ucl"),
            lcl=ctx.get("lcl"),
            sigma_within=ctx.get("sigma_within"),
            rules=ctx.get("rules"),
            violations_override=ctx.get("violations_override"),
        )
    if check_id == "subgroup_size":
        return check_subgroup_size(
            subgroup_sizes=ctx.get("subgroup_sizes"),
            n_subgroups=ctx.get("n_subgroups"),
            subgroup_size=ctx.get("subgroup_size"),
            purpose=ctx.get("purpose", "limits"),
        )
    if check_id == "sample_size":
        return check_sample_size(
            values,
            minimum_n=ctx.get("minimum_n"),
            analysis_type=ctx.get("analysis_type"),
        )
    if check_id == "capability_normality":
        return check_capability_normality(
            values,
            alpha=ctx.get("alpha", 0.05),
            allow_clt=ctx.get("allow_clt", False),
            n_threshold=ctx.get("n_threshold", 30),
        )
    if check_id == "outliers":
        return check_outliers(
            values,
            iqr_mult=ctx.get("iqr_mult", 1.5),
            modified_z_threshold=ctx.get("modified_z_threshold", 3.5),
        )
    if check_id == "missing_data":
        return check_missing_data(values)
    if check_id == "constant_column":
        return check_constant_column(values)

    return Check(
        check=check_id,
        status=CHECK_STATUS_NA,
        evidence={"error": "unknown_check"},
        message_tr=f"Kontrol '{check_id}' tanımlı değil, atlandı.",
        remedy_tr="Geçerli kontrol kimlikleri: " + ", ".join(AVAILABLE_CHECKS),
        weight=0,
    )


def run_checks(
    check_ids: List[str],
    values: Any,
    context: Optional[Dict] = None,
    stability_values: Optional[np.ndarray] = None,
) -> List[Check]:
    """Kontrol listesini hata izolasyonuyla çalıştırır.

    Bir kontrol çökerse ``status="na"`` + hata notu içeren bir ``Check``
    üretilir ve sıradaki kontrole geçilir; analiz asla durmaz.
    """

    checks: List[Check] = []
    for check_id in check_ids:
        vals = values
        if check_id == "process_stability" and stability_values is not None:
            vals = stability_values
        try:
            check = _invoke_check(str(check_id), vals, context)
            if not isinstance(check, Check):
                raise TypeError(
                    f"Kontrol '{check_id}' Check döndürmedi "
                    f"(gelen tür: {type(check).__name__})."
                )
        except Exception as exc:  # noqa: BLE001 — bilinçli hata izolasyonu
            check = Check(
                check=str(check_id),
                status=CHECK_STATUS_NA,
                evidence={"error": type(exc).__name__, "message": str(exc)},
                message_tr=(
                    f"Kontrol '{check_id}' çalıştırılırken hata oluştu; "
                    "sonuç değerlendirilemedi."
                ),
                remedy_tr="Girdi verisini ve analiz parametrelerini kontrol edin.",
                weight=0,
            )
        checks.append(check)
    return checks


# --------------------------------------------------------------------------- #
# checks_spec çözümleme
# --------------------------------------------------------------------------- #


def resolve_checks_spec(
    checks_spec: Any,
    analysis_id: Optional[str] = None,
) -> List[str]:
    """``checks_spec``'i kontrol kimliği listesine çözümler.

    Kabul edilen biçimler:

    - ``None`` → ``analysis_id`` ``CHECKS_BY_ANALYSIS``'te varsa onun seti,
      yoksa tüm kontroller (ALL_CHECKS)
    - ``"capability_analysis"`` (str) → ``CHECKS_BY_ANALYSIS`` anahtarı
    - ``["outliers", "missing_data"]`` (liste) → olduğu gibi
    - ``{"checks": [...], "params": {...}}`` → ``checks`` alt listesi
      (``params`` bağlama ``run_with_checks`` içinde eklenir)
    """

    if checks_spec is None:
        if analysis_id is not None and analysis_id in CHECKS_BY_ANALYSIS:
            return list(CHECKS_BY_ANALYSIS[analysis_id])
        return list(ALL_CHECKS)
    if isinstance(checks_spec, str):
        if checks_spec not in CHECKS_BY_ANALYSIS:
            raise KeyError(
                f"Analiz '{checks_spec}' CHECKS_BY_ANALYSIS içinde tanımlı değil. "
                f"Geçerli anahtarlar: {sorted(CHECKS_BY_ANALYSIS)}"
            )
        return list(CHECKS_BY_ANALYSIS[checks_spec])
    if isinstance(checks_spec, dict):
        inner = checks_spec.get("checks", [])
        if not isinstance(inner, (list, tuple)):
            raise TypeError("checks_spec['checks'] bir liste olmalıdır.")
        return [str(c) for c in inner]
    if isinstance(checks_spec, (list, tuple, set)):
        return [str(c) for c in checks_spec]
    raise TypeError(
        f"checks_spec anlaşılamadı, gelen tür: {type(checks_spec).__name__}. "
        "None, str, liste veya {'checks': [...], 'params': {...}} bekleniyor."
    )


def _spec_params(checks_spec: Any) -> Dict[str, Any]:
    """Dict biçimli checks_spec'in 'params' alt sözlüğünü döndürür."""

    if isinstance(checks_spec, dict):
        params = checks_spec.get("params") or {}
        if not isinstance(params, dict):
            raise TypeError("checks_spec['params'] bir sözlük olmalıdır.")
        return dict(params)
    return {}


# --------------------------------------------------------------------------- #
# Yorum (narrative) üretimi
# --------------------------------------------------------------------------- #

_ENGINE: Optional[NarrativeEngine] = None


def narrative_engine() -> NarrativeEngine:
    """NarrativeEngine tekil örneği (şablonlar bir kez yüklenir).

    Analiz modülleri bu örnek üzerinden şablon render eder; her çağrıda
    şablon dosyaları yeniden okunmaz.
    """

    global _ENGINE
    if _ENGINE is None:
        _ENGINE = NarrativeEngine()
    return _ENGINE


def _engine() -> NarrativeEngine:
    return narrative_engine()


def _stability_check(checks: List[Check]) -> Optional[Check]:
    for c in checks:
        if c.check == "process_stability":
            return c
    return None


def _extract_cpk(result: Dict[str, Any]) -> Optional[float]:
    """Sonuçtan Cpk değerini çıkarır (capability / dashboard sonuçları)."""

    if not isinstance(result, dict):
        return None
    cap = result.get("capability")
    if isinstance(cap, dict):
        idx = cap.get("indices")
        if isinstance(idx, dict) and isinstance(idx.get("cpk"), (int, float)):
            return float(idx["cpk"])
    scalars = result.get("scalars")
    if isinstance(scalars, dict) and "cpk" in scalars:
        v = scalars["cpk"]
        if isinstance(v, dict) and isinstance(v.get("value"), (int, float)):
            return float(v["value"])
    return None


def _default_narrative(
    analysis_id: str,
    result: Dict[str, Any],
    checks: List[Check],
    card: ReportCard,
) -> Dict[str, Any]:
    """Güven Kartı ve karar bilgisinden şablon tabanlı yorum üretir.

    Karar türetilebiliyorsa ``spc_stability`` şablonu (rules/templates)
    render edilir; her durumda Güven Kartı özeti paragraf olarak eklenir.
    Şablon bulunamazsa motor hata fırlatabilir — bu durumda yalnızca kart
    özeti kullanılır (analiz asla yorum üretimi yüzünden durmaz).
    """

    params: Dict[str, Any] = {
        "analysis_id": analysis_id,
        "report_card_status": card.status,
        "report_card_score": card.score,
    }
    paragraphs: List[str] = []
    template_id = "report_card_summary"

    stab = _stability_check(checks)
    stable: Optional[bool] = None
    if stab is not None:
        ev = stab.evidence or {}
        if isinstance(ev.get("process_stable"), bool):
            stable = bool(ev["process_stable"])
        elif stab.status == CHECK_STATUS_FAIL:
            stable = False
    cpk = _extract_cpk(result)

    karar: Optional[str] = None
    durum_tr = ""
    if stable is False:
        karar = "UNSTABLE"
        durum_tr = "kritik Nelson ihlali var"
    elif stable is True and cpk is not None:
        karar = "STABLE_CAPABLE" if cpk >= 1.33 else "STABLE_NOT_CAPABLE"
        durum_tr = f"Cpk = {cpk:.2f}"

    template_rendered = False
    if karar is not None:
        try:
            rendered = _engine().render(
                "spc_stability", {"karar": karar, "durum_tr": durum_tr}
            )
            paragraphs.extend(rendered.get("paragraphs_tr") or [])
            template_rendered = True
            params["karar"] = karar
        except (KeyError, ValueError, OSError):
            # Şablon yüklenemezse yorum yalnızca Güven Kartı özetinden
            # üretilir; analiz yorum üretimi yüzünden asla durmaz.
            template_rendered = False
    if template_rendered:
        template_id = "spc_stability"

    if card.summary_tr:
        paragraphs.append(card.summary_tr)
    if not paragraphs:
        paragraphs.append("Analiz tamamlandı; varsayım kontrolü yapılamadı.")

    return {
        "template_id": template_id,
        "paragraphs_tr": paragraphs,
        "params": params,
    }


# --------------------------------------------------------------------------- #
# Ana giriş noktaları
# --------------------------------------------------------------------------- #


def attach_checks(
    result: Dict[str, Any],
    analysis_id: str,
    values: Any,
    context: Optional[Dict] = None,
    checks_spec: Any = None,
    narrative: Optional[Dict[str, Any]] = None,
    stability_values: Any = _AUTO,
) -> Dict[str, Any]:
    """Hesaplanmış analiz sonucuna kontrolleri ve Güven Kartını ekler.

    Mevcut anahtarlar korunur; yalnızca ``checks``, ``report_card`` ve
    ``narrative`` eklenir. Geriye dönük uyumludur: eski alanlar aynen kalır.

    Parameters
    ----------
    result:
        Analiz fonksiyonunun döndürdüğü AnalysisResult sözlüğü (yerinde güncellenir).
    analysis_id:
        Analiz kimliği (``CHECKS_BY_ANALYSIS`` anahtarı).
    values:
        Ham gözlemler (düz dizi veya alt grup satırları).
    context:
        Analize özel bağlam: ``usl``, ``lsl``, ``subgroup_size``, kart
        limitleri (``cl``/``ucl``/``lcl``), alt grup bilgisi vb.
    checks_spec:
        ``resolve_checks_spec``'in kabul ettiği biçimlerden biri; None ise
        ``analysis_id``'den çözümlenir.
    narrative:
        Hazır yorum sözlüğü; None ise şablon motoruyla üretilir.
    stability_values:
        ``process_stability`` kontrolünün değerlendireceği seri. Varsayılan
        (``_AUTO``) kart sonuçlarındaki ``chart_points`` tablosundan çıkarılır;
        X̄ kartları gibi limitleri alt grup istatistiklerine göre olan
        analizlerde çizilen noktalar açıkça verilmelidir.
    """

    if not isinstance(result, dict):
        raise TypeError(
            f"attach_checks: result bir sözlük olmalıdır, gelen tür: "
            f"{type(result).__name__}."
        )

    ctx = _chart_context(result, context)
    check_ids = resolve_checks_spec(checks_spec, analysis_id)

    # Analiz tipine göre varsayılanlar (check_sample_size / check_subgroup_size).
    is_capability = "capability" in (analysis_id or "")
    ctx.setdefault("analysis_type", "capability" if is_capability else "spc")
    ctx.setdefault("purpose", "capability" if is_capability else "limits")

    if stability_values is _AUTO:
        stability_values = _plotted_values(result)
    flat = _flatten_values(values)
    checks = run_checks(check_ids, flat, ctx, stability_values=stability_values)
    card = build_report_card(checks)

    result["checks"] = checks_to_dicts(checks)
    result["report_card"] = report_card_to_dict(card)
    if narrative is None:
        # Hazır narrative varsa (örn. capability_result şablonu) korunur.
        existing = result.get("narrative")
        narrative = (
            existing if isinstance(existing, dict)
            else _default_narrative(analysis_id, result, checks, card)
        )
    result["narrative"] = _json_safe(narrative)
    return result


def run_with_checks(
    compute_fn: Callable[..., Dict[str, Any]],
    data: Any,
    checks_spec: Any = None,
    context: Optional[Dict] = None,
) -> Dict[str, Any]:
    """Bir analiz fonksiyonunu varsayım kontrolleriyle birlikte çalıştırır.

    Akış:

    1. ``compute_fn(data, **analiz_parametreleri)`` → ham AnalysisResult
    2. ``checks_spec``'teki kontroller (hata izolasyonlu)
    3. ``build_report_card(checks)`` → Güven Kartı
    4. ``NarrativeEngine`` → sade dil yorumu
    5. Tek sözlükte birleştir ve döndür

    Parameters
    ----------
    compute_fn:
        AnalysisResult sözlüğü döndüren saf hesaplama fonksiyonu
        (örn. ``capability_analysis``, ``imr_chart``).
    data:
        Analiz girdisi (compute_fn'in beklediği biçimde).
    checks_spec:
        Hangi kontrollerin çalışacağı: ``None`` (analysis_id'den),
        analiz kimliği (str), kontrol listesi veya
        ``{"checks": [...], "params": {...}}``.
    context:
        Analize özel parametreler: ``{"usl":..., "lsl":...,
        "subgroup_size":..., "analysis_id":...}``. ``analysis_id`` ve
        ``_CHECK_ONLY_KEYS`` dışındaki anahtarlar compute_fn'e de
        geçirilir; hepsi kontrol bağlamına girer.

    Returns
    -------
    dict
        Ham analiz sonucu + ``checks`` + ``report_card`` + ``narrative``.
    """

    context = dict(context or {})
    analysis_id = context.pop("analysis_id", None) or getattr(
        compute_fn, "__name__", "analysis"
    )
    spec_params = _spec_params(checks_spec)

    # 1. Ham sonucu üret — yalnızca analiz parametrelerini geçir.
    compute_kwargs = {k: v for k, v in context.items() if k not in _CHECK_ONLY_KEYS}
    result = compute_fn(data, **compute_kwargs)
    if not isinstance(result, dict):
        raise TypeError(
            f"compute_fn bir sözlük (AnalysisResult) döndürmelidir, gelen tür: "
            f"{type(result).__name__}."
        )

    # 2-5. Kontroller + Güven Kartı + yorum; birleştir.
    check_ctx = dict(spec_params)
    check_ctx.update(context)
    check_ctx["analysis_id"] = analysis_id
    values = _flatten_values(data)

    return attach_checks(
        result,
        analysis_id,
        values,
        context=check_ctx,
        checks_spec=checks_spec,
    )

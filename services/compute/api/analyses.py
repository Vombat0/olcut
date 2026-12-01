"""Ölçüt — Analiz API uçları (sözleşme v1 §2 ve §3).

- ``GET  /api/analyses/catalog`` — analiz kataloğu (3 kategori, 5 analiz)
- ``POST /api/analyses``         — analiz çalıştır (AnalysisResult + UI grafikleri)
- ``GET  /api/analyses/{run_id}`` — saklanmış sonucu geri getir

Motor fonksiyonları (``analyses.spc``) ``checks`` + ``report_card`` ile birlikte
zaten hazır döner; buradaki iş: veri çekme, parametre doğrulama, grafikleri
``to_ui_graph`` ile UI biçimine çevirme ve sonucu ``store``'a yazma.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from analyses.pipeline import attach_checks
from analyses.spc.capability import capability_analysis
from analyses.spc.control_charts import imr_chart, xbar_r_chart
from analyses.spc.quality_dashboard import quality_dashboard
from analyses.basic import two_sample_t, one_way_anova

from api.graphs import to_ui_graph
from api.storage import store

router = APIRouter(prefix="/analyses", tags=["analyses"])

# --------------------------------------------------------------------------- #
# Katalog (sözleşme §3)
# --------------------------------------------------------------------------- #

ANALYSIS_META: Dict[str, Dict[str, Any]] = {
    "imr_chart": {
        "name_tr": "I-MR Kontrol Kartı",
        "description_tr": "Tek ölçümlü süreçlerde kararlılık takibi (bireysel değerler + hareketli aralık)",
        "requires": ["value_column"],
        "optional": ["usl", "lsl", "target", "rules"],
    },
    "xbar_r_chart": {
        "name_tr": "X̄-R Kontrol Kartı",
        "description_tr": "Alt gruplu ölçümlerde ortalama ve açıklık ile kararlılık takibi",
        "requires": ["value_column", "subgroup_size"],
        "optional": ["usl", "lsl", "target"],
    },
    "quality_dashboard": {
        "name_tr": "Kalite Panosu",
        "description_tr": "Kontrol kartı + yeterlilik + histogram ve otomatik karar kutusu",
        "requires": ["value_column", "subgroup_size"],
        "optional": ["usl", "lsl", "target"],
        "needs_spec_limits": True,
    },
    "capability": {
        "name_tr": "Süreç Yeterliliği",
        "description_tr": "Cp, Cpk, Pp, Ppk indeksleri ve beklenen hata oranı (PPM)",
        "requires": ["value_column"],
        "optional": ["usl", "lsl", "target", "subgroup_size"],
        "needs_spec_limits": True,
    },
    "descriptive": {
        "name_tr": "Tanımlayıcı İstatistik",
        "description_tr": "Ortalama, standart sapma, medyan, çeyrekler ve histogram",
        "requires": ["value_column"],
        "optional": ["usl", "lsl", "target"],
    },
    "normality": {
        "name_tr": "Normallik Testi",
        "description_tr": "Anderson-Darling, Shapiro-Wilk, Ryan-Joiner normallik bataryası",
        "requires": ["value_column"],
        "optional": ["method", "alpha"],
    },
    "two_sample_t": {
        "name_tr": "İki Örneklem t Testi",
        "description_tr": "Welch/pooled iki örneklem t testi (varsayılan Welch)",
        "requires": ["value_column", "group_column"],
        "optional": ["equal_var", "alpha", "alternative"],
    },
    "one_way_anova": {
        "name_tr": "Tek Yönlü ANOVA",
        "description_tr": "Tek yönlü ANOVA + Tukey HSD / Games-Howell",
        "requires": ["value_column", "group_column"],
        "optional": ["alpha", "posthoc", "ci_level"],
    },
}

_CATEGORIES = [
    ("spc", "Süreç Kontrolü", ["imr_chart", "xbar_r_chart", "quality_dashboard"]),
    ("capability", "Süreç Yeterliliği", ["capability"]),
    ("basic", "Temel İstatistik", ["descriptive", "normality", "two_sample_t", "one_way_anova"]),
]

# quality_dashboard.decision'dan dışarı çıkacak 5 alan (sözleşme §2).
_DECISION_KEYS = ("decision", "decision_tr", "icon", "color", "recommended_actions")


class RunRequest(BaseModel):
    """POST /api/analyses gövdesi (sözleşme §2)."""

    dataset_id: str = ""
    analysis_id: str = ""
    params: Dict[str, Any] = Field(default_factory=dict)


def _error(status_code: int, code: str, message_tr: str) -> JSONResponse:
    """Sözleşme biçiminde hata yanıtı: {"error": {"code", "message_tr"}}."""

    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message_tr": message_tr}},
    )


# --------------------------------------------------------------------------- #
# Veri çekme
# --------------------------------------------------------------------------- #


def _column_values(dataset: Any, name: str) -> np.ndarray:
    """Dataset'ten adla kolon çeker → NaN'leri atılmış float64 dizi.

    ``data.dataset.Dataset`` (``.columns[].values``), dict payload ve
    ``.df`` tutan sarmalayıcıları kabul eder. Kolon yoksa/sayısal değilse
    Türkçe mesajlı ``ValueError``.
    """

    raw = None
    df = getattr(dataset, "df", None)
    if df is not None and hasattr(df, "columns") and name in df.columns:
        raw = df[name]
    else:
        columns = getattr(dataset, "columns", None)
        if columns is None and isinstance(dataset, dict):
            columns = dataset.get("columns")
        if columns is None:
            raise ValueError(
                f"'{name}' kolonu bulunamadı — veri setinde okunabilir kolon yok."
            )
        for col in columns:
            cname = col.get("name") if isinstance(col, dict) else getattr(col, "name", None)
            if cname == name:
                raw = col.get("values") if isinstance(col, dict) else getattr(col, "values", None)
                break
        if raw is None:
            raise ValueError(
                f"'{name}' kolonu veri setinde bulunamadı — lütfen kolon adını "
                "kontrol edin."
            )

    try:
        arr = np.asarray(raw, dtype=np.float64).ravel()
    except (TypeError, ValueError):
        raise ValueError(
            f"'{name}' kolonu sayısal değil — analiz için sayısal bir kolon seçin."
        ) from None
    arr = arr[~np.isnan(arr)]
    if arr.size == 0:
        raise ValueError(f"'{name}' kolonunda kullanılabilir sayısal gözlem yok.")
    return arr


# --------------------------------------------------------------------------- #
# Motor yönlendirme
# --------------------------------------------------------------------------- #


def _descriptive_compute(values: np.ndarray) -> Dict[str, Any]:
    """Küçük tanımlayıcı analiz: 7 istatistik + n + histogram (Sturges)."""

    arr = np.asarray(values, dtype=np.float64)
    arr = arr[~np.isnan(arr)]
    if arr.size == 0:
        raise ValueError("veri boş — analiz için en az bir gözlem gerekir.")
    n = int(arr.size)
    q1, median, q3 = (float(v) for v in np.percentile(arr, [25, 50, 75]))
    n_bins = int(np.ceil(1.0 + np.log2(max(n, 2))))  # motorla aynı Sturges kuralı
    counts, edges = np.histogram(arr, bins=n_bins)
    bins = [
        {"start": float(edges[i]), "end": float(edges[i + 1]), "count": int(counts[i])}
        for i in range(n_bins)
    ]
    return {
        "scalars": {
            "n": n,
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr, ddof=1)) if n > 1 else 0.0,
            "min": float(np.min(arr)),
            "max": float(np.max(arr)),
            "median": median,
            "q1": q1,
            "q3": q3,
        },
        "tables": [],
        "graphs": [{
            "id": "histogram",
            "type": "histogram",
            "title_tr": "Histogram",
            "spec": {"bins": bins},
        }],
        "warnings": [],
    }


def _subgroup(params: Dict[str, Any]) -> int:
    return int(params.get("subgroup_size", 5))


def _run_engine(analysis_id: str, values: np.ndarray, params: Dict[str, Any]) -> Dict[str, Any]:
    if analysis_id == "imr_chart":
        return imr_chart(values)
    if analysis_id == "xbar_r_chart":
        return xbar_r_chart(values, subgroup_size=_subgroup(params))
    if analysis_id == "capability":
        return capability_analysis(
            values,
            usl=params.get("usl"),
            lsl=params.get("lsl"),
            target=params.get("target"),
        )
    if analysis_id == "quality_dashboard":
        return quality_dashboard(
            values,
            usl=params.get("usl"),
            lsl=params.get("lsl"),
            target=params.get("target"),
            subgroup_size=_subgroup(params),
        )
    # descriptive — checks + report_card pipeline üzerinden (diğerleri motorda hazır).
    return attach_checks(_descriptive_compute(values), "descriptive", values)


# --------------------------------------------------------------------------- #
# Yanıt derleme
# --------------------------------------------------------------------------- #


def _ui_graphs(engine_result: Dict[str, Any], params: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Motor grafiklerini UI'ye çevirir; spec_limits params'tan enjekte eder (öncelikli)."""

    spec_limits = {
        k: params[k] for k in ("usl", "lsl", "target") if params.get(k) is not None
    }
    graphs = []
    for g in engine_result.get("graphs") or []:
        ui = to_ui_graph(g)
        spec = ui.get("spec") if isinstance(ui, dict) else None
        if isinstance(spec, dict) and spec_limits:
            # params'tan gelen spec_limits her zaman öncelikli; motor/önceki değerleri ezer
            spec["spec_limits"] = dict(spec_limits)
        graphs.append(ui)
    return graphs


def _decision(engine_result: Dict[str, Any], analysis_id: str) -> Optional[Dict[str, Any]]:
    if analysis_id != "quality_dashboard":
        return None
    raw = engine_result.get("decision")
    if not isinstance(raw, dict):
        return None
    return {k: raw.get(k) for k in _DECISION_KEYS}


# --------------------------------------------------------------------------- #
# Uçlar
# --------------------------------------------------------------------------- #


@router.get("/catalog")
def get_catalog() -> Dict[str, Any]:
    """Analiz kataloğu — /{run_id} ile çakışmamak için önce tanımlı."""

    return {
        "categories": [
            {
                "id": cat_id,
                "name_tr": cat_name,
                "analyses": [
                    {
                        "id": aid,
                        "name_tr": meta["name_tr"],
                        "description_tr": meta["description_tr"],
                        "requires": list(meta["requires"]),
                        "optional": list(meta["optional"]),
                    }
                    for aid, meta in ((a, ANALYSIS_META[a]) for a in analysis_ids)
                ],
            }
            for cat_id, cat_name, analysis_ids in _CATEGORIES
        ]
    }


@router.post("")
def run_analysis(body: RunRequest):
    """Analiz çalıştır: veri seti kolonu → motor → UI sonucu + kayıt."""

    meta = ANALYSIS_META.get(body.analysis_id)
    if meta is None:
        return _error(
            400, "MISSING_PARAM",
            f"Geçersiz veya eksik analiz kimliği: '{body.analysis_id}'. "
            "Desteklenenler: " + ", ".join(ANALYSIS_META) + ".",
        )
    missing = [k for k in meta["requires"] if body.params.get(k) is None]
    if missing:
        return _error(
            400, "MISSING_PARAM",
            f"Eksik zorunlu parametre: {', '.join(missing)}. "
            f"'{meta['name_tr']}' analizi için gereklidir.",
        )
    if meta.get("needs_spec_limits") and body.params.get("usl") is None \
            and body.params.get("lsl") is None:
        return _error(
            400, "MISSING_PARAM",
            "'usl' veya 'lsl' parametrelerinden en az biri zorunludur: "
            "spesifikasyon limiti olmadan yeterlilik hesaplanamaz.",
        )

    dataset = store.get_dataset(body.dataset_id)
    if dataset is None:
        return _error(
            404, "DATASET_NOT_FOUND",
            f"'{body.dataset_id}' kimlikli veri seti bulunamadı — "
            "önce veri yükleyin (sonuçlar 1 saat saklanır).",
        )

    # Grup sütunları ile iki örneklem t testi ve tek yönlü ANOVA için
    # veri setinden grupları çıkar
    groups = None
    if body.analysis_id == "two_sample_t" and body.params.get("group_column"):
        gc = body.params["group_column"]
        vc = body.params["value_column"]
        # Veriyi çıkar: hem df hem de Dataset.columns destekle
        raw_vals = None
        raw_grps = None
        df = getattr(dataset, "df", None)
        if df is not None and hasattr(df, "columns") and gc in df.columns and vc in df.columns:
            raw_vals = df[vc].values.astype(float)
            raw_grps = df[gc].values
        else:
            # Dataset.columns veya dict payload
            cols = getattr(dataset, "columns", None)
            if cols is not None and isinstance(cols, list):
                gc_col = next((c for c in cols if getattr(c, "name", None) == gc), None)
                vc_col = next((c for c in cols if getattr(c, "name", None) == vc), None)
                if gc_col and vc_col:
                    raw_vals = np.array([float(v) for v in vc_col.values], dtype=float)
                    raw_grps = gc_col.values
            elif isinstance(dataset, dict):
                columns = dataset.get("columns", [])
                gc_col = next((c for c in columns if c.get("name") == gc), None)
                vc_col = next((c for c in columns if c.get("name") == vc), None)
                if gc_col and vc_col:
                    raw_vals = np.array([float(v) for v in vc_col.get("values", [])], dtype=float)
                    raw_grps = np.array([float(v) for v in gc_col.get("values", [])], dtype=float)
                else:
                    return _error(400, "MISSING_PARAM",
                                  f"'{gc}' veya '{vc}' kolonu veri setinde bulunamadı.")
            else:
                return _error(400, "MISSING_PARAM",
                              "Veri setinden grup sütunu alınamadı.")

        if raw_vals is not None and raw_grps is not None:
            mask = ~np.isnan(raw_vals)
            if raw_grps.dtype == object or raw_grps.dtype == str or \
               (hasattr(raw_grps, 'dtype') and raw_grps.dtype == object):
                # String group values - convert mask safely
                try:
                    mask = mask & ~np.isnan(raw_grps.astype(float))
                except (ValueError, TypeError):
                    # If conversion fails, just use original mask
                    pass
            else:
                mask = mask & ~np.isnan(raw_grps.astype(float))
            vals = raw_vals[mask]
            grps = raw_grps[mask]
            groups = {}
            for val, grp in zip(vals, grps):
                groups.setdefault(str(grp), []).append(float(val))
        else:
            return _error(400, "MISSING_PARAM",
                          "Veri setinden grup sütunu veya değer sütunu alınamadı.")

        if len(groups) != 2:
            return _error(400, "INVALID_GROUPS",
                          "t testi için grup sayısı tam 2 olmalı.")
        keys = list(groups.keys())
        x = np.array(groups[keys[0]])
        y = np.array(groups[keys[1]])
        equal_var = body.params.get("equal_var", False)
        engine_result = two_sample_t(x, y, equal_var=equal_var,
                                     alpha=body.params.get("alpha", 0.05))
    elif body.analysis_id == "one_way_anova" and body.params.get("group_column"):
        gc = body.params["group_column"]
        vc = body.params["value_column"]
        # Veriyi çıkar: hem df hem de Dataset.columns destekle
        raw_vals = None
        raw_grps = None
        df = getattr(dataset, "df", None)
        if df is not None and hasattr(df, "columns") and gc in df.columns and vc in df.columns:
            raw_vals = df[vc].values.astype(float)
            raw_grps = df[gc].values
        else:
            # Dataset.columns veya dict payload
            cols = getattr(dataset, "columns", None)
            if cols is not None and isinstance(cols, list):
                gc_col = next((c for c in cols if getattr(c, "name", None) == gc), None)
                vc_col = next((c for c in cols if getattr(c, "name", None) == vc), None)
                if gc_col and vc_col:
                    raw_vals = np.array([float(v) for v in vc_col.values], dtype=float)
                    raw_grps = gc_col.values
                else:
                    return _error(400, "MISSING_PARAM",
                                  f"'{gc}' veya '{vc}' kolonu veri setinde bulunamadı.")
                # Veri setinden grup sütunu alınamadı.
            elif isinstance(dataset, dict):
                columns = dataset.get("columns", [])
                gc_col = next((c for c in columns if c.get("name") == gc), None)
                vc_col = next((c for c in columns if c.get("name") == vc), None)
                if gc_col and vc_col:
                    raw_vals = np.array([float(v) for v in vc_col.get("values", [])], dtype=float)
                    raw_grps = np.array([float(v) for v in gc_col.get("values", [])], dtype=float)
                else:
                    return _error(400, "MISSING_PARAM",
                                  f"'{gc}' veya '{vc}' kolonu veri setinde bulunamadı.")
            else:
                return _error(400, "MISSING_PARAM",
                              "Veri setinden grup sütunu alınamadı.")

        if raw_vals is not None and raw_grps is not None:
            mask = ~np.isnan(raw_vals)
            if raw_grps.dtype == object or raw_grps.dtype == str or \
               (hasattr(raw_grps, 'dtype') and raw_grps.dtype == object):
                try:
                    mask = mask & ~np.isnan(raw_grps.astype(float))
                except (ValueError, TypeError):
                    pass
            else:
                mask = mask & ~np.isnan(raw_grps.astype(float))
            vals = raw_vals[mask]
            grps = raw_grps[mask]
            groups = {}
            for val, grp in zip(vals, grps):
                groups.setdefault(str(grp), []).append(float(val))
        else:
            return _error(400, "MISSING_PARAM",
                          "Veri setinden grup sütunu veya değer sütunu alınamadı.")

        if len(groups) < 2:
            return _error(400, "INVALID_GROUPS",
                          "ANOVA için en az 2 grup olmalı.")
        engine_result = one_way_anova(groups, alpha=body.params.get("alpha", 0.05),
                                      posthoc=body.params.get("posthoc", "tukey"))
    else:
        # normality, descriptive ve diğer tek değerli analizler
        try:
            values = _column_values(dataset, body.params["value_column"])
            engine_result = _run_engine(body.analysis_id, values, body.params)
        except ValueError as exc:
            return _error(422, "ANALYSIS_FAILED", str(exc))

    result = {
        "run_id": None,
        "analysis_id": body.analysis_id,
        "status": "ok",
        "executed_at": datetime.now(timezone.utc).isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
        "scalars": engine_result.get("scalars") or {},
        "tables": engine_result.get("tables") or [],
        "warnings": engine_result.get("warnings") or [],
        "graphs": _ui_graphs(engine_result, body.params),
        "checks": engine_result.get("checks") or [],
        "report_card": engine_result.get("report_card") or {},
        "decision": _decision(engine_result, body.analysis_id),
    }
    result["run_id"] = store.put_result(result)
    return result


@router.get("/{run_id}")
def get_run(run_id: str):
    """Saklanmış analiz sonucunu döndürür (1 saat süreyle)."""

    result = store.get_result(run_id)
    if result is None:
        return _error(
            404, "RUN_NOT_FOUND",
            f"'{run_id}' kimlikli analiz sonucu bulunamadı — "
            "sonuçlar süreç belleğinde 1 saat tutulur.",
        )
    return result

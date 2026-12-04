"""Ölçüt — Framework-free Çekirdek İş Mantığı

FastAPI/Pydantic bağımlılığı olmayan saf Python fonksiyonları.
HTTP katmanı (status code) yok — hata durumları ValueError/RuntimeError(code, message) ile.
Tarayıcı (Pyodide) facade'i bu modülü import eder.
"""

from __future__ import annotations

import os
import tempfile
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from data.ingest import read_file
from data.dataset import from_pandas_df, Dataset, Column
from analyses.pipeline import attach_checks
from analyses.spc.capability import capability_analysis
from analyses.spc.control_charts import imr_chart, xbar_r_chart, xbar_s_chart, p_chart, np_chart, c_chart, u_chart
from analyses.spc.quality_dashboard import quality_dashboard
from analyses.spc.pareto import pareto_analysis
from analyses.basic import two_sample_t, one_way_anova, regression_analysis
from analyses.msa import gage_rr


# --------------------------------------------------------------------------- #
# Hata Sınıfları
# --------------------------------------------------------------------------- #

class CoreError(ValueError):
    """Çekirdek hatası: kod ve Türkçe mesaj taşır."""
    def __init__(self, code: str, message_tr: str):
        self.code = code
        self.message_tr = message_tr
        super().__init__(f"[{code}] {message_tr}")


def _code_to_status(code: str) -> int:
    """Hata kodunu HTTP status'a çevir (facade kullanır)."""
    mapping = {
        "INVALID_FILE": 400,
        "FILE_TOO_LARGE": 413,
        "UNPARSEABLE": 422,
        "DATASET_NOT_FOUND": 404,
        "RUN_NOT_FOUND": 404,
        "MISSING_PARAM": 400,
        "INVALID_GROUPS": 400,
        "ANALYSIS_FAILED": 422,
    }
    return mapping.get(code, 500)


# --------------------------------------------------------------------------- #
# Bellek İçi Depo (Store) — api/storage.py'den taşındı, aynen korundu
# --------------------------------------------------------------------------- #

@dataclass
class _StoredItem:
    value: Any
    last_accessed: float = field(default_factory=time.time)


class Store:
    TTL_SECONDS = 3600

    def __init__(self):
        self._datasets: Dict[str, _StoredItem] = {}
        self._results: Dict[str, _StoredItem] = {}
        self._lock = threading.Lock()

    def _cleanup_expired(self, store: Dict[str, _StoredItem]) -> None:
        now = time.time()
        expired_keys = [
            key for key, item in store.items()
            if now - item.last_accessed > self.TTL_SECONDS
        ]
        for key in expired_keys:
            del store[key]

    def _generate_dataset_id(self) -> str:
        return "ds_" + secrets.token_hex(4)

    def _generate_run_id(self) -> str:
        return "run_" + secrets.token_hex(4)

    # --- Dataset methods ---
    def put_dataset(self, ds: Any) -> str:
        dataset_id = self._generate_dataset_id()
        with self._lock:
            self._cleanup_expired(self._datasets)
            self._datasets[dataset_id] = _StoredItem(value=ds)
        return dataset_id

    def get_dataset(self, dataset_id: str) -> Optional[Any]:
        with self._lock:
            self._cleanup_expired(self._datasets)
            item = self._datasets.get(dataset_id)
            if item is not None:
                item.last_accessed = time.time()
                return item.value
            return None

    def delete_dataset(self, dataset_id: str) -> bool:
        with self._lock:
            self._cleanup_expired(self._datasets)
            if dataset_id in self._datasets:
                del self._datasets[dataset_id]
                return True
            return False

    # --- Result methods ---
    def put_result(self, result: dict) -> str:
        run_id = self._generate_run_id()
        with self._lock:
            self._cleanup_expired(self._results)
            self._results[run_id] = _StoredItem(value=result)
        return run_id

    def get_result(self, run_id: str) -> Optional[dict]:
        with self._lock:
            self._cleanup_expired(self._results)
            item = self._results.get(run_id)
            if item is not None:
                item.last_accessed = time.time()
                return item.value
            return None


# Tekil depo örneği
store = Store()


# --------------------------------------------------------------------------- #
# Sabitler ve Meta Veri
# --------------------------------------------------------------------------- #

ALLOWED_EXTENSIONS = {".csv", ".tsv", ".xlsx", ".xls"}
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB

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
    "regression": {
        "name_tr": "Regresyon Analizi",
        "description_tr": "Çoklu doğrusal regresyon (OLS): katsayılar, ANOVA, R²/öngörü R² ve artık tanıları",
        "requires": ["response_column", "predictor_columns"],
        "optional": [],
    },
    "gage_rr": {
        "name_tr": "Gage R&R (Çapraz)",
        "description_tr": "Çapraz Gage R&R analizi (ANOVA ve Xbar-R yöntemleri, AIAG MSA 4. Baskı)",
        "requires": ["part_column", "operator_column", "value_column"],
        "optional": ["method", "tolerance", "process_variation"],
    },
    "xbar_s_chart": {
        "name_tr": "X̄-S Kontrol Kartı",
        "description_tr": "Alt gruplu ölçümlerde ortalama ve standart sapma ile kararlılık takibi",
        "requires": ["value_column", "subgroup_size"],
        "optional": ["usl", "lsl", "target", "stage", "rules"],
    },
    "p_chart": {
        "name_tr": "P Kartı (Hatalı Birim Oranı)",
        "description_tr": "Değişken alt grup boyutunda hatalı birim oranı kontrol kartı",
        "requires": ["defectives_column", "sample_sizes_column"],
        "optional": ["stage", "rules"],
    },
    "np_chart": {
        "name_tr": "NP Kartı (Hatalı Birim Sayısı)",
        "description_tr": "Sabit alt grup boyutunda hatalı birim sayısı kontrol kartı",
        "requires": ["defectives_column", "sample_sizes_column"],
        "optional": ["stage", "rules"],
    },
    "c_chart": {
        "name_tr": "C Kartı (Hata Sayısı)",
        "description_tr": "Sabit fırsat alanında kusur sayısı kontrol kartı",
        "requires": ["defects_column"],
        "optional": ["stage", "rules"],
    },
    "u_chart": {
        "name_tr": "U Kartı (Birim Başına Hata)",
        "description_tr": "Değişken fırsat alanında birim başına kusur sayısı kontrol kartı",
        "requires": ["defects_column", "sample_sizes_column"],
        "optional": ["stage", "rules"],
    },
    "pareto": {
        "name_tr": "Pareto Analizi",
        "description_tr": "Kategorileri sıklığa göre sıralama, kümülatif %80 eşiği ve 'Diğer' birleştirme",
        "requires": ["category_column", "value_column"],
        "optional": ["pareto_threshold", "combine_others_threshold", "value_field"],
    },
}

_CATEGORIES = [
    ("spc", "Süreç Kontrolü", [
        "imr_chart", "xbar_r_chart", "xbar_s_chart",
        "p_chart", "np_chart", "c_chart", "u_chart",
        "quality_dashboard", "pareto",
    ]),
    ("capability", "Süreç Yeterliliği", ["capability"]),
    ("basic", "Temel İstatistik", ["descriptive", "normality", "two_sample_t", "one_way_anova", "regression"]),
    ("msa", "Ölçüm Sistemleri Analizi", ["gage_rr"]),
]

# core.py'de yeni bağlanan analizler (X̄-S, nitelik kartları, Pareto).
_NEW_SPC_ANALYSES = ("xbar_s_chart", "p_chart", "np_chart", "c_chart", "u_chart", "pareto")

_DECISION_KEYS = ("decision", "decision_tr", "icon", "color", "recommended_actions")


# --------------------------------------------------------------------------- #
# Yardımcı Fonksiyonlar
# --------------------------------------------------------------------------- #

def _validate_file_extension(filename: str) -> bool:
    ext = os.path.splitext(filename.lower())[1]
    return ext in ALLOWED_EXTENSIONS


def _build_column_response(col: Column, index: int) -> Dict[str, Any]:
    stats = col.stats or {}
    formatted_stats = {}
    if col.dtype == "numeric" and stats:
        formatted_stats = {
            "min": stats.get("min"),
            "max": stats.get("max"),
            "mean": stats.get("mean"),
            "std": stats.get("std"),
        }
        formatted_stats = {k: v for k, v in formatted_stats.items() if v is not None}
    elif col.dtype == "categorical" and stats and "levels" in stats:
        formatted_stats = {"levels": stats["levels"][:20]}
    elif col.dtype == "datetime" and stats:
        formatted_stats = {
            "min": str(stats.get("min")) if stats.get("min") else None,
            "max": str(stats.get("max")) if stats.get("max") else None,
        }
        formatted_stats = {k: v for k, v in formatted_stats.items() if v is not None}
    else:
        formatted_stats = {}

    return {
        "name": col.name,
        "dtype": col.dtype,
        "index": index,
        "missing_count": col.missing_count,
        "unique_count": col.unique_count,
        "confidence": round(col.confidence, 3),
        "stats": formatted_stats,
    }


def _build_preview(ds: Dataset, max_rows: int = 20) -> Dict[str, Any]:
    if ds.row_count == 0 or not ds.columns:
        return {"rows": [], "truncated": False}

    n_rows = min(max_rows, ds.row_count)
    rows = []

    for i in range(n_rows):
        row = []
        for col in ds.columns:
            if i < len(col.values):
                val = col.values[i]
                if val is None or (isinstance(val, float) and (val != val)):  # NaN check
                    row.append("")
                elif col.dtype == "numeric":
                    row.append(str(val))
                else:
                    row.append(str(val))
            else:
                row.append("")
        rows.append(row)

    return {"rows": rows, "truncated": ds.row_count > max_rows}


def _build_response(ds: Dataset, dataset_id: str) -> Dict[str, Any]:
    columns = [_build_column_response(col, i) for i, col in enumerate(ds.columns)]
    preview = _build_preview(ds)
    warnings = ds.warnings or []

    return {
        "dataset_id": dataset_id,
        "source_name": ds.source_name,
        "row_count": ds.row_count,
        "column_count": len(ds.columns),
        "columns": columns,
        "preview": preview,
        "warnings": warnings,
    }


def _column_values(dataset: Any, name: str) -> np.ndarray:
    raw = None
    df = getattr(dataset, "df", None)
    if df is not None and hasattr(df, "columns") and name in df.columns:
        raw = df[name]
    else:
        columns = getattr(dataset, "columns", None)
        if columns is None and isinstance(dataset, dict):
            columns = dataset.get("columns")
        if columns is None:
            raise CoreError(
                "MISSING_PARAM",
                f"'{name}' kolonu bulunamadı — veri setinde okunabilir kolon yok."
            )
        for col in columns:
            cname = col.get("name") if isinstance(col, dict) else getattr(col, "name", None)
            if cname == name:
                raw = col.get("values") if isinstance(col, dict) else getattr(col, "values", None)
                break
        if raw is None:
            raise CoreError(
                "MISSING_PARAM",
                f"'{name}' kolonu veri setinde bulunamadı — lütfen kolon adını kontrol edin."
            )

    try:
        arr = np.asarray(raw, dtype=np.float64).ravel()
    except (TypeError, ValueError):
        raise CoreError(
            "ANALYSIS_FAILED",
            f"'{name}' kolonu sayısal değil — analiz için sayısal bir kolon seçin."
        ) from None
    arr = arr[~np.isnan(arr)]
    if arr.size == 0:
        raise CoreError("ANALYSIS_FAILED", f"'{name}' kolonunda kullanılabilir sayısal gözlem yok.")
    return arr


def _subgroup(params: Dict[str, Any]) -> int:
    return int(params.get("subgroup_size", 5))


def _raw_series(dataset: Any, name: str) -> Any:
    """Ham kolon verisini (tip dönüşümsüz) döndürür; kolon yoksa CoreError."""
    df = getattr(dataset, "df", None)
    if df is not None and hasattr(df, "columns") and name in df.columns:
        return df[name]
    columns = getattr(dataset, "columns", None)
    if columns is None and isinstance(dataset, dict):
        columns = dataset.get("columns")
    if columns is not None:
        for col in columns:
            cname = col.get("name") if isinstance(col, dict) else getattr(col, "name", None)
            if cname == name:
                return col.get("values") if isinstance(col, dict) else getattr(col, "values", None)
    raise CoreError(
        "MISSING_PARAM",
        f"'{name}' kolonu veri setinde bulunamadı — lütfen kolon adını kontrol edin."
    )


def _numeric_pairs(dataset: Any, name_a: str, name_b: str):
    """İki sayısal kolonu SATIR BAZLI eşleştirerek çeker.

    p/np/u kartlarında hatalı sayısı ile örneklem boyutu (fırsat alanı) aynı
    satıra ait olmalıdır; tek kolonda eksik/NaN olan satır ikisinden de düşer.
    """
    raw_a = _raw_series(dataset, name_a)
    raw_b = _raw_series(dataset, name_b)
    try:
        arr_a = np.asarray(raw_a, dtype=np.float64).ravel()
        arr_b = np.asarray(raw_b, dtype=np.float64).ravel()
    except (TypeError, ValueError):
        raise CoreError(
            "ANALYSIS_FAILED",
            f"'{name_a}' ve '{name_b}' kolonları sayısal değil — nitel kontrol "
            "kartları için iki sayısal kolon seçin."
        ) from None
    if arr_a.shape[0] != arr_b.shape[0]:
        raise CoreError(
            "ANALYSIS_FAILED",
            f"'{name_a}' ({arr_a.shape[0]}) ve '{name_b}' ({arr_b.shape[0]}) "
            "kolon uzunlukları eşit olmalıdır."
        )
    mask = ~(np.isnan(arr_a) | np.isnan(arr_b))
    arr_a, arr_b = arr_a[mask], arr_b[mask]
    if arr_a.size == 0:
        raise CoreError(
            "ANALYSIS_FAILED",
            f"'{name_a}' / '{name_b}' kolonlarında eşleşen kullanılabilir "
            "sayısal gözlem yok."
        )
    return arr_a, arr_b


def _category_value_pairs(dataset: Any, category_column: str, value_column: str):
    """Kategori kolonu + sayısal değer kolonunu satır bazlı eşleştirir.

    Pareto girdisi için: kategori eksik veya değer NaN/Inf olan satırlar düşer.
    """
    raw_cat = _raw_series(dataset, category_column)
    raw_val = _raw_series(dataset, value_column)
    try:
        arr_v = np.asarray(raw_val, dtype=np.float64).ravel()
    except (TypeError, ValueError):
        raise CoreError(
            "ANALYSIS_FAILED",
            f"'{value_column}' kolonu sayısal değil — Pareto için frekans "
            "(veya maliyet) değerleri sayısal bir kolonda olmalıdır."
        ) from None
    try:
        cats = list(raw_cat)
    except TypeError:
        cats = [raw_cat]
    if len(cats) != arr_v.shape[0]:
        raise CoreError(
            "ANALYSIS_FAILED",
            f"'{category_column}' ({len(cats)}) ve '{value_column}' "
            f"({arr_v.shape[0]}) kolon uzunlukları eşit olmalıdır."
        )
    pairs = []
    for c, v in zip(cats, arr_v):
        if c is None or (isinstance(c, float) and c != c):
            continue
        if not np.isfinite(v):
            continue
        pairs.append((str(c), float(v)))
    if not pairs:
        raise CoreError(
            "ANALYSIS_FAILED",
            "Pareto için kullanılabilir kategori/değer çifti yok — kolonları "
            "kontrol edin."
        )
    return pairs


def _stage_labels(dataset: Any, params: Dict[str, Any]) -> Optional[List[str]]:
    """``stage`` parametresini çözer.

    - ``None`` → None (tek aşama)
    - liste → etiket listesi olduğu gibi
    - metin → veri setindeki kolon adı; değerleri aşama etiketi olarak kullanılır
    """
    stage = params.get("stage")
    if stage is None:
        return None
    if isinstance(stage, (list, tuple)):
        return [str(s) for s in stage]
    if isinstance(stage, str):
        raw = _raw_series(dataset, stage)
        try:
            vals = list(raw)
        except TypeError:
            vals = [raw]
        if any(v is None or (isinstance(v, float) and v != v) for v in vals):
            raise CoreError(
                "ANALYSIS_FAILED",
                f"'{stage}' aşama kolonunda eksik değer var — aşama etiketleri "
                "tam olmalıdır."
            )
        return [str(v) for v in vals]
    return None


def _run_spc_analysis(dataset: Any, analysis_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """X̄-S, nitelik kartları (P/NP/C/U) ve Pareto motor çağrıları.

    Kayıt kalıbı ``imr_chart``/``xbar_r_chart`` ile birebir aynı: kolon çekme +
    sayısal doğrulama → motor fonksiyonu. p/np için negatif veya tamsayı
    olmayan hatalı birim sayıları burada CoreError'a çevrilir; motorun kendi
    doğrulamaları (d > n, n < 1, ...) ValueError olarak fırlar ve çağıran
    tarafta CoreError('ANALYSIS_FAILED') sarılır.
    """
    stage = _stage_labels(dataset, params)
    rules = params.get("rules")

    if analysis_id == "xbar_s_chart":
        values = _column_values(dataset, params["value_column"])
        return xbar_s_chart(values, subgroup_size=_subgroup(params), stage=stage, rules=rules)

    if analysis_id in ("p_chart", "np_chart"):
        d, n = _numeric_pairs(dataset, params["defectives_column"], params["sample_sizes_column"])
        d_name = params["defectives_column"]
        if np.any(d < 0) or np.any(d != np.round(d)):
            raise CoreError(
                "ANALYSIS_FAILED",
                f"'{d_name}' kolonu negatif veya tamsayı olmayan hatalı birim "
                "sayıları içeriyor — P/NP kartı için 0 ile örneklem boyutu "
                "arasında tam sayı değerler gerekir."
            )
        if analysis_id == "p_chart":
            return p_chart(d, n, stage=stage, rules=rules)
        return np_chart(d, n, stage=stage, rules=rules)

    if analysis_id == "c_chart":
        defects = _column_values(dataset, params["defects_column"])
        return c_chart(defects, stage=stage, rules=rules)

    if analysis_id == "u_chart":
        d, a = _numeric_pairs(dataset, params["defects_column"], params["sample_sizes_column"])
        return u_chart(d, a, stage=stage, rules=rules)

    # pareto — motor {'category', value_field} kayıt listesi bekler.
    pairs = _category_value_pairs(dataset, params["category_column"], params["value_column"])
    value_field = params.get("value_field") or "count"
    rows = [{"category": c, value_field: v} for c, v in pairs]
    return pareto_analysis(
        rows,
        combine_others_threshold=params.get("combine_others_threshold", 5.0),
        value_field=value_field,
        pareto_threshold=params.get("pareto_threshold", 80.0),
    )


def _descriptive_compute(values: np.ndarray) -> Dict[str, Any]:
    arr = np.asarray(values, dtype=np.float64)
    arr = arr[~np.isnan(arr)]
    if arr.size == 0:
        raise CoreError("ANALYSIS_FAILED", "veri boş — analiz için en az bir gözlem gerekir.")
    n = int(arr.size)
    q1, median, q3 = (float(v) for v in np.percentile(arr, [25, 50, 75]))
    n_bins = int(np.ceil(1.0 + np.log2(max(n, 2))))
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
    return attach_checks(_descriptive_compute(values), "descriptive", values)


# --------------------------------------------------------------------------- #
# Grafik Adaptörü (api/graphs.py'den taşındı, aynen korundu)
# --------------------------------------------------------------------------- #

TITLE_BY_ID = {
    "control_chart": "Kontrol Kartı",
    "i_chart": "Bireysel Değerler (I) Kartı",
    "mr_chart": "Hareketli Aralık (MR) Kartı",
    "xbar_chart": "X̄ (Ortalama) Kartı",
    "r_chart": "R (Açıklık) Kartı",
    "xbar_s_chart": "X̄-S Kontrol Kartı",
    "p_chart": "P (Hatalı Birim Oranı) Kartı",
    "np_chart": "NP (Hatalı Birim Sayısı) Kartı",
    "c_chart": "C (Hata Sayısı) Kartı",
    "u_chart": "U (Birim Başına Hata) Kartı",
    "histogram": "Dağılım Histogramı",
    "qq_plot": "Normal Olasılık Grafiği",
    "residual_fitted": "Artık vs Uygun Değer",
    "residual_order": "Artıkların Sıra Diyagramı",
    "trend": "Zaman Trendi",
    "pareto": "Pareto Grafiği",
    "gage_components": "Gage Bileşenleri",
    "gage_interaction": "Operatör × Parça Etkileşimi",
    "gage_operator_xbar": "Operatör Başına Ortalama (X̄)",
    "gage_operator_r": "Operatör Başına Açıklık (R)",
}


def _limit_rows(spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows = spec.get("limits")
    if isinstance(rows, list) and rows:
        return [r for r in rows if isinstance(r, dict)]
    rows = []
    for stage in spec.get("stages") or []:
        if isinstance(stage, dict):
            rows.extend(r for r in (stage.get("limits") or []) if isinstance(r, dict))
    return rows


def _flatten_violations(limit_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for row in limit_rows:
        for v in row.get("violations") or []:
            if not isinstance(v, dict):
                continue
            out.append({
                "index": v.get("index", row.get("index")),
                "rule": v.get("rule"),
                "label_tr": (
                    v.get("label_tr")
                    or v.get("message_tr")
                    or f"Kural {v.get('rule')} ihlali"
                ),
            })
    return out


def _varies(values: List[Any]) -> bool:
    """Değer listesi gerçekten değişiyor mu (None güvenli)?"""
    return any(v != values[0] for v in values[1:]) if values else False


def _control_chart_ui_spec(spec: Dict[str, Any]) -> Dict[str, Any]:
    limit_rows = _limit_rows(spec)
    series = spec.get("values")
    if series is None:
        series = spec.get("series")
    if series is None and limit_rows:
        series = [r.get("value") for r in limit_rows]

    first = limit_rows[0] if limit_rows else {}
    overall = spec.get("overall") if isinstance(spec.get("overall"), dict) else {}
    stages = spec.get("stages") or []
    stage0 = stages[0] if stages and isinstance(stages[0], dict) else {}

    sigma = first.get("sigma_within")
    if sigma is None:
        sigma = overall.get("sigma_within", stage0.get("sigma_within"))

    n = len(series) if isinstance(series, (list, tuple)) else 0
    ui: Dict[str, Any] = {
        "series": list(series) if isinstance(series, (list, tuple)) else series,
        "x_labels": [str(i) for i in range(1, n + 1)],
        "center": first.get("cl", overall.get("cl")),
        "ucl": first.get("ucl", overall.get("ucl")),
        "lcl": first.get("lcl", overall.get("lcl")),
        "sigma": sigma,
        "violations": _flatten_violations(limit_rows),
    }
    # Değişken alt grup boyutlu kartlar (P/U; değişken n'de NP/X̄): her noktanın
    # kendi kontrol limiti vardır. Sabit ucl/lcl skalerleri sözleşmede korunur;
    # nokta bazlı limitler EK alan olarak taşınır (sözleşmeye ekleme, kırma değil).
    ucl_series = [r.get("ucl") for r in limit_rows]
    lcl_series = [r.get("lcl") for r in limit_rows]
    if _varies(ucl_series) or _varies(lcl_series):
        ui["ucl_series"] = ucl_series
        ui["lcl_series"] = lcl_series
        ui["cl_series"] = [r.get("cl") for r in limit_rows]
    for extra in ("spec_limits", "zones"):
        if spec.get(extra) is not None:
            ui[extra] = spec[extra]
    return ui


def to_ui_graph(motor_graph: dict) -> dict:
    if not isinstance(motor_graph, dict):
        return motor_graph
    graph_type = motor_graph.get("type")
    spec = motor_graph.get("spec")
    if not isinstance(spec, dict):
        return dict(motor_graph)

    title_tr = motor_graph.get("title_tr") or TITLE_BY_ID.get(motor_graph.get("id")) or TITLE_BY_ID.get(graph_type)

    if graph_type == "control_chart":
        ui_spec = _control_chart_ui_spec(spec)
    elif graph_type == "histogram":
        ui_spec = dict(spec)
        raw_bins = ui_spec.get("bins") or []
        ui_spec["bins"] = [
            {
                "x0": b.get("x0", b.get("start")),
                "x1": b.get("x1", b.get("end")),
                "count": b.get("count", 0),
            }
            for b in raw_bins
            if isinstance(b, dict)
        ]
        nc = ui_spec.get("normal_curve")
        if nc is None:
            ui_spec.pop("normal_curve", None)
        elif not isinstance(nc, list):
            ui_spec["normal_curve"] = None
        if "spec_lines" in ui_spec:
            sl = ui_spec.pop("spec_lines")
            if isinstance(sl, dict):
                ui_spec["spec_limits"] = sl
    elif graph_type == "qq_plot":
        points = spec.get("points") or []
        theoretical = [p.get("theoretical") for p in points if p.get("theoretical") is not None]
        sample = [p.get("observed") for p in points if p.get("observed") is not None]
        ui_spec = {"theoretical": theoretical, "sample": sample}
    elif graph_type == "trend":
        points = spec.get("points") or []
        ui_spec = {
            "points": [{"x": p.get("index", i), "y": p.get("value")} for i, p in enumerate(points)],
            "center_line": spec.get("center_line"),
            "trend_line": spec.get("trend_line"),
        }
    elif graph_type == "group_boxplots":
        groups = spec.get("groups") or []
        renamed = []
        for g in groups:
            gg = dict(g)
            gg["name"] = gg.pop("group", gg.get("name"))
            renamed.append(gg)
        ui_spec = {"groups": renamed}
    elif graph_type in ("gage_components", "gage_interaction", "gage_operator_xbar", "gage_operator_r"):
        # Gage R&R grafikleri: spec'i olduğu gibi geçir, title_tr ekle
        ui_spec = dict(spec)
    else:
        # Bilinmeyen tip: olduğu gibi geçir ama title_tr ekle
        ui_spec = dict(spec)

    ui = {k: v for k, v in motor_graph.items() if k != "spec"}
    ui["spec"] = ui_spec
    if title_tr:
        ui["title_tr"] = title_tr
    return ui


def _ui_graphs(engine_result: Dict[str, Any], params: Dict[str, Any]) -> List[Dict[str, Any]]:
    spec_limits = {
        k: params[k] for k in ("usl", "lsl", "target") if params.get(k) is not None
    }
    graphs = []
    for g in engine_result.get("graphs") or []:
        ui = to_ui_graph(g)
        spec = ui.get("spec") if isinstance(ui, dict) else None
        if isinstance(spec, dict) and spec_limits:
            spec["spec_limits"] = dict(spec_limits)
        graphs.append(ui)
    return graphs


def _decision(engine_result: Dict[str, Any], analysis_id: str) -> Optional[Dict[str, Any]]:
    raw = engine_result.get("decision")
    if not isinstance(raw, dict):
        return None
    # Sözleşme: engine_result['decision'] dict ise _DECISION_KEYS ile geçir
    # (hangi analiz olursa olsun). Değilse None.
    # motorsuz analizler null kalmaya devam etmeli
    has_keys = all(k in raw for k in _DECISION_KEYS)
    if not has_keys:
        return None
    return {k: raw.get(k) for k in _DECISION_KEYS}


# --------------------------------------------------------------------------- #
# Dış API — Core Fonksiyonları
# --------------------------------------------------------------------------- #

def upload_dataset(filename: str, content: bytes) -> Dict[str, Any]:
    """Dosya içeriğini (bytes) al, veri seti oluştur ve metadata dict döndür."""
    if not filename or not _validate_file_extension(filename):
        raise CoreError(
            "INVALID_FILE",
            "Desteklenmeyen dosya formatı. İzin verilenler: .csv, .tsv, .xlsx, .xls"
        )

    if len(content) > MAX_FILE_SIZE:
        raise CoreError(
            "FILE_TOO_LARGE",
            f"Dosya çok büyük. Maksimum {MAX_FILE_SIZE // (1024*1024)} MB izin verilir."
        )

    suffix = os.path.splitext(filename)[1]
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        df, info = read_file(tmp_path)
    except ValueError as e:
        raise CoreError("UNPARSEABLE", f"Dosya okunamadı: {str(e)}")
    except Exception as e:
        raise CoreError("UNPARSEABLE", f"Dosya işlenirken hata: {str(e)}")
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    ds = from_pandas_df(df, source_name=filename)

    if "warnings" in info:
        ds.warnings.extend(info["warnings"])

    dataset_id = store.put_dataset(ds)
    return _build_response(ds, dataset_id)


def get_dataset(dataset_id: str) -> Dict[str, Any]:
    """Depolanan veri setini getir."""
    ds = store.get_dataset(dataset_id)
    if ds is None:
        raise CoreError("DATASET_NOT_FOUND", "Veri seti bulunamadı veya süresi dolmuş.")
    return _build_response(ds, dataset_id)


def delete_dataset(dataset_id: str) -> bool:
    """Veri setini sil."""
    return store.delete_dataset(dataset_id)


def get_catalog() -> Dict[str, Any]:
    """Analiz kataloğu."""
    return {
        "categories": [
            {
                "id": cat_id,
                "name_tr": cat_name,
                "analyses": [
                    {
                        "id": aid,
                        "name_tr": ANALYSIS_META[aid]["name_tr"],
                        "description_tr": ANALYSIS_META[aid]["description_tr"],
                        "requires": list(ANALYSIS_META[aid]["requires"]),
                        "optional": list(ANALYSIS_META[aid]["optional"]),
                    }
                    for aid in analysis_ids
                ],
            }
            for cat_id, cat_name, analysis_ids in _CATEGORIES
        ]
    }


def run_analysis(dataset_id: str, analysis_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Analiz çalıştır: veri seti kolonu → motor → UI sonucu + kayıt."""
    from datetime import datetime, timezone

    meta = ANALYSIS_META.get(analysis_id)
    if meta is None:
        raise CoreError(
            "MISSING_PARAM",
            f"Geçersiz veya eksik analiz kimliği: '{analysis_id}'. "
            f"Desteklenenler: {', '.join(ANALYSIS_META)}."
        )

    missing = [k for k in meta["requires"] if params.get(k) is None]
    if missing:
        raise CoreError(
            "MISSING_PARAM",
            f"Eksik zorunlu parametre: {', '.join(missing)}. "
            f"'{meta['name_tr']}' analizi için gereklidir."
        )

    if meta.get("needs_spec_limits") and params.get("usl") is None and params.get("lsl") is None:
        raise CoreError(
            "MISSING_PARAM",
            "'usl' veya 'lsl' parametrelerinden en az biri zorunludur: "
            "spesifikasyon limiti olmadan yeterlilik hesaplanamaz."
        )

    dataset = store.get_dataset(dataset_id)
    if dataset is None:
        raise CoreError(
            "DATASET_NOT_FOUND",
            f"'{dataset_id}' kimlikli veri seti bulunamadı — önce veri yükleyin (sonuçlar 1 saat saklanır)."
        )

    groups = None
    if analysis_id == "two_sample_t" and params.get("group_column"):
        gc = params["group_column"]
        vc = params["value_column"]
        raw_vals = None
        raw_grps = None
        df = getattr(dataset, "df", None)
        if df is not None and hasattr(df, "columns") and gc in df.columns and vc in df.columns:
            raw_vals = df[vc].values.astype(float)
            raw_grps = df[gc].values
        else:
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
                    raise CoreError("MISSING_PARAM", f"'{gc}' veya '{vc}' kolonu veri setinde bulunamadı.")
            else:
                raise CoreError("MISSING_PARAM", "Veri setinden grup sütunu alınamadı.")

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
            raise CoreError("MISSING_PARAM", "Veri setinden grup sütunu veya değer sütunu alınamadı.")

        if len(groups) != 2:
            raise CoreError("INVALID_GROUPS", "t testi için grup sayısı tam 2 olmalı.")
        keys = list(groups.keys())
        x = np.array(groups[keys[0]])
        y = np.array(groups[keys[1]])
        equal_var = params.get("equal_var", False)
        engine_result = two_sample_t(x, y, equal_var=equal_var, alpha=params.get("alpha", 0.05))

    elif analysis_id == "one_way_anova" and params.get("group_column"):
        gc = params["group_column"]
        vc = params["value_column"]
        raw_vals = None
        raw_grps = None
        df = getattr(dataset, "df", None)
        if df is not None and hasattr(df, "columns") and gc in df.columns and vc in df.columns:
            raw_vals = df[vc].values.astype(float)
            raw_grps = df[gc].values
        else:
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
                    raise CoreError("MISSING_PARAM", f"'{gc}' veya '{vc}' kolonu veri setinde bulunamadı.")
            else:
                raise CoreError("MISSING_PARAM", "Veri setinden grup sütunu alınamadı.")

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
            raise CoreError("MISSING_PARAM", "Veri setinden grup sütunu veya değer sütunu alınamadı.")

        if len(groups) < 2:
            raise CoreError("INVALID_GROUPS", "ANOVA için en az 2 grup olmalı.")
        engine_result = one_way_anova(groups, alpha=params.get("alpha", 0.05), posthoc=params.get("posthoc", "tukey"))

    elif analysis_id == "gage_rr":
        pc = params["part_column"]
        oc = params["operator_column"]
        vc = params["value_column"]
        method = params.get("method", "anova")
        tolerance = params.get("tolerance")
        process_variation = params.get("process_variation")

        # Veri setini motor fonksiyonuna doğrudan geçir (motor içindeki _clean_gage_data halleder)
        engine_result = gage_rr(
            dataset,
            part_column=pc,
            operator_column=oc,
            value_column=vc,
            method=method,
            tolerance=tolerance,
            process_variation=process_variation,
        )

    elif analysis_id in _NEW_SPC_ANALYSES:
        # X̄-S, P/NP/C/U nitel kartları ve Pareto — imr/xbar_r kalıbıyla aynı
        # akış: kolon çekme + doğrulama motor içinde/yardımcıda, ValueError → CoreError.
        try:
            engine_result = _run_spc_analysis(dataset, analysis_id, params)
        except CoreError:
            raise
        except ValueError as exc:
            raise CoreError("ANALYSIS_FAILED", str(exc))

    elif analysis_id == "regression":
        # Form-dostu girdi: predictor_columns virgülle ayrılmış kolon adları
        # ("gerilim,sicaklik"). Olmayan kolon → _raw_series CoreError (TR);
        # motorun ValueError'ları (sabit predikör, yetersiz n, ...) sarılır.
        response_name = str(params["response_column"])
        raw_predictors = params["predictor_columns"]
        if isinstance(raw_predictors, str):
            predictor_names = [name.strip() for name in raw_predictors.split(",") if name.strip()]
        elif isinstance(raw_predictors, (list, tuple)):
            predictor_names = [str(name).strip() for name in raw_predictors if str(name).strip()]
        else:
            raise CoreError(
                "MISSING_PARAM",
                "'predictor_columns' virgülle ayrılmış kolon adları olmalıdır "
                "(örn. \"gerilim,sicaklik\").",
            )
        if not predictor_names:
            raise CoreError(
                "MISSING_PARAM",
                "'predictor_columns' boş — regresyon için en az bir predikör kolonu gerekir.",
            )
        try:
            y = np.asarray(_raw_series(dataset, response_name), dtype=np.float64).ravel()
        except CoreError:
            raise
        except (TypeError, ValueError):
            raise CoreError(
                "ANALYSIS_FAILED",
                f"'{response_name}' kolonu sayısal değil — regresyon için yanıt "
                "kolonu sayısal olmalıdır.",
            ) from None
        predictor_cols = []
        for name in predictor_names:
            try:
                predictor_cols.append(
                    np.asarray(_raw_series(dataset, name), dtype=np.float64).ravel()
                )
            except CoreError:
                raise
            except (TypeError, ValueError):
                raise CoreError(
                    "ANALYSIS_FAILED",
                    f"'{name}' kolonu sayısal değil — regresyon predikörleri "
                    "sayısal kolonlar olmalıdır.",
                ) from None
        x = np.column_stack(predictor_cols)
        try:
            engine_result = regression_analysis(y, x, predictor_names)
        except ValueError as exc:
            raise CoreError("ANALYSIS_FAILED", str(exc))

    else:
        try:
            values = _column_values(dataset, params["value_column"])
            engine_result = _run_engine(analysis_id, values, params)
        except CoreError:
            raise
        except ValueError as exc:
            raise CoreError("ANALYSIS_FAILED", str(exc))

    result = {
        "run_id": None,
        "analysis_id": analysis_id,
        "status": "ok",
        "executed_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "scalars": engine_result.get("scalars") or {},
        "tables": engine_result.get("tables") or [],
        "warnings": engine_result.get("warnings") or [],
        "graphs": _ui_graphs(engine_result, params),
        "checks": engine_result.get("checks") or [],
        "report_card": engine_result.get("report_card") or {},
        "decision": _decision(engine_result, analysis_id),
    }
    result["run_id"] = store.put_result(result)
    return result


def get_run(run_id: str) -> Dict[str, Any]:
    """Saklanmış analiz sonucunu döndürür (1 saat süreyle)."""
    result = store.get_result(run_id)
    if result is None:
        raise CoreError(
            "RUN_NOT_FOUND",
            f"'{run_id}' kimlikli analiz sonucu bulunamadı — sonuçlar süreç belleğinde 1 saat tutulur."
        )
    return result


# --------------------------------------------------------------------------- #
# Modül Dışa Aktarımları
# --------------------------------------------------------------------------- #

__all__ = [
    "CoreError",
    "_code_to_status",
    "store",
    "upload_dataset",
    "get_dataset",
    "delete_dataset",
    "get_catalog",
    "run_analysis",
    "get_run",
    "to_ui_graph",
    "ANALYSIS_META",
    "_CATEGORIES",
]
"""Ölçüt — Veri Katmanı: Veri Seti Modeli

Column ve Dataset dataclass'ları.
Eksik veri temsili, payload oluşturma, özet ve parmak iz (hash).
types.modülden clean_turkish_number içe aktarılır.
"""
from dataclasses import dataclass

import hashlib
from typing import Optional, List, Dict, Any

import numpy as np
import pandas as pd

from .types import clean_turkish_number, _looks_like_code


# ------------------------------------------------------------
# Column Dataclass
# ------------------------------------------------------------


@dataclass
class Column:
    """Tek bir kolonun veri seti tanımı."""

    name: str
    dtype: str  # "numeric", "categorical", "datetime", "boolean", "empty"
    values: np.ndarray  # numpy dizesi veya sayılar
    missing_count: int  # Eksik/NaN sayısı
    unique_count: int  # Benzersiz değer sayısı
    stats: Optional[Dict[str, Any]] = None  # İstatistik özetleri
    confidence: float = 1.0  # Tip çıkarımı güveni

    def get_summary(self) -> Dict[str, Any]:
        """Kolon özetini döndür (UI için)."""
        total = len(self.values)
        missing_pct = round(self.missing_count / max(1, total) * 100, 2) if total > 0 else 0.0
        return {
            "name": self.name,
            "dtype": self.dtype,
            "missing_count": self.missing_count,
            "missing_pct": missing_pct,
            "unique_count": self.unique_count,
            "confidence": round(self.confidence, 3),
        }

    @property
    def missing_pct(self) -> float:
        """Eksik değer oranı (%)."""
        total = len(self.values)
        return round(self.missing_count / max(1, total) * 100, 2) if total > 0 else 0.0


# ------------------------------------------------------------
# Dataset Dataclass
# ------------------------------------------------------------


@dataclass
class Dataset:
    """Tamsayı/ondalıklı verisetini temsil eder."""

    columns: List[Column]
    row_count: int
    source_name: str
    warnings: List[str] = None  # type: ignore

    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []
        if not self.columns:
            self.columns = []
        if self.row_count <= 0 and len(self.columns) > 0:
            # values uzunluğundan türeltilebilir
            first_vals = self.columns[0].values
            first_len = len(first_vals) if first_vals is not None and getattr(first_vals, 'size', 0) > 0 else 0
            self.row_count = first_len

    def to_analysis_payload(self, column_names: Optional[List[str]] = None) -> Dict[str, Any]:
        """Analiz motoruna gidecek numpy dizileri dict'i.

        column_names belirtilirse sadece bu sütunlar gönderilir.
        """
        result: Dict[str, Any] = {
            "row_count": self.row_count,
            "columns": [],
        }

        target_cols = (
            [c for c in self.columns if c.name in column_names]
            if column_names
            else self.columns
        )

        for col in target_cols:
            # NaN'leri None'a çevir (JSON uyumlu)
            vals = col.values.tolist()
            # NaN'leri None yap (numpy float NaN -> None)
            vals = [
                v if v is not None and not (isinstance(v, float) and np.isnan(v)) else None
                for v in vals
            ]
            result["columns"].append(
                {
                    "name": col.name,
                    "dtype": col.dtype,
                    "values": vals,
                    "missing_count": col.missing_count,
                    "unique_count": col.unique_count,
                    "confidence": col.confidence,
                }
            )

        return result

    def summary(self) -> Dict[str, Any]:
        """Kolon bazlı özet (UI'ın veri ekranı bunu gösterecek)."""
        cols_summary = {c.name: c.get_summary() for c in self.columns}
        total_cells = max(1, self.row_count * len(self.columns))
        total_missing = sum(c.missing_count for c in self.columns)

        return {
            "row_count": self.row_count,
            "column_count": len(self.columns),
            "total_cells": total_cells,
            "total_missing": total_missing,
            "missing_pct": round(total_missing / total_cells * 100, 2),
            "columns": cols_summary,
            "warnings": self.warnings,
        }

    def hash(self) -> str:
        """Veri seti parmak izi (AnalysisResult.provenance.inputs_hash için).

        Sadece meta bilgelere (isim, dtype) dayanarak hızlı ve tutarlı hash.
        """
        hasher = hashlib.sha256()
        for c in self.columns:
            hasher.update(c.name.encode("utf-8"))
            hasher.update(c.dtype.encode("utf-8"))
            # Values hash'i (sadece şekil + değer örneği)
            v_sample = c.values[:min(10, len(c.values))]
            if len(v_sample) > 0:
                hasher.update(v_sample.tobytes())
        hasher.update(self.source_name.encode("utf-8"))
        hasher.update(str(self.row_count).encode("utf-8"))
        return hasher.hexdigest()


# ------------------------------------------------------------
# Factory function: Pandas DataFrame'den Dataset oluştur
# ------------------------------------------------------------


def from_pandas_df(df: "pd.DataFrame", source_name: str = "unknown") -> Dataset:
    """Pandas DataFrame'ten Dataset oluştur.

    Dtype inference -> Column objelerine çeviri.
    """
    columns = []
    row_count = len(df)

    for col_name in df.columns:
        col_series = df[col_name]

        # Eksik değer sayısı
        missing_count = int(col_series.isna().sum())

        # Benzersiz değer sayısı (NaN hariç)
        non_null = col_series.dropna()
        unique_count = int(non_null.nunique()) if len(non_null) > 0 else 0

        # Tip çıkarımı serisi
        # Tüm değerler mı boş?
        if len(non_null) == 0:
            dtype = "empty"
            confidence = 1.0
            values = np.array([], dtype=object)
            stats = None
            columns.append(Column(
                name=str(col_name), dtype=dtype, values=values,
                missing_count=missing_count, unique_count=unique_count,
                stats=stats, confidence=confidence,
            ))
            continue

        # 1) Boolean kontrolü
        str_vals = non_null.astype(str)
        e_count = sum(1 for v in str_vals if v.lower() in {"e", "evet", "yes", "true", "1"})
        h_count = sum(1 for v in str_vals if v.lower() in {"h", "hayır", "no", "false", "0"})

        if e_count / len(non_null) > 0.6 or h_count / len(non_null) > 0.6:
            # Boolean: mapped values to 0.0 and 1.0
            value_map = {}
            for v in non_null:
                vl = str(v).lower()
                if vl in {"e", "evet", "yes", "true", "1"}:
                    value_map[str(v)] = 1.0
                elif vl in {"h", "hayır", "no", "false", "0"}:
                    value_map[str(v)] = 0.0
                else:
                    # Karışık verilerde fallback
                    value_map[str(v)] = 0.0

            values = np.array([value_map[str(v)] for v in non_null], dtype=float)
            confidence = min(1.0, (e_count + h_count) / len(non_null) + 0.1)
            dtype = "boolean"
            stats = None
            columns.append(Column(
                name=str(col_name), dtype=dtype, values=values,
                missing_count=missing_count, unique_count=unique_count,
                stats=stats, confidence=confidence,
            ))
            continue

        # 2) Datetime kontrolü
        if _is_datetime_series(col_series):
            dtype = "datetime"
            confidence = 0.85
            try:
                dt_series = pd.to_datetime(col_series, errors="coerce")
                values = dt_series.values.astype(float)  # timestamp float'lar
                # FIX: missing_count'ı pandas isna'ından değil, np.isnan'ından hesapla
                missing_count = int(dt_series.isna().sum())
                stats = {"min": dt_series.min(), "max": dt_series.max(),
                         "has_nan": int(dt_series.isna().sum())}
            except Exception:
                values = col_series.astype(str).values
                dtype = "categorical"
                confidence = 0.3
            columns.append(Column(
                name=str(col_name), dtype=dtype, values=values,
                missing_count=missing_count, unique_count=unique_count,
                stats=stats, confidence=confidence,
            ))
            continue

        # 3) Numeric kontrolü (Türkçe/İngilizce formatları dahil)
        # Pandas to_numeric alone Turkish formatı handle edemez!
        # Önce clean_turkish_number ile dene, baştaki başarısızlıkla ratio 0 olmaktan kaçın
        
        raw_values = col_series.astype(str).tolist()
        parsed_vals = []
        turkish_detected = 0
        numeric_via_turkish = 0
        numeric_via_english = 0

        for rv in raw_values:
            parsed = _parse_value_for_type(rv)
            if parsed is not None:
                parsed_vals.append(parsed["value"])
                if parsed.get("was_turkish", False):
                    turkish_detected += 1
                    numeric_via_turkish += 1
                else:
                    numeric_via_english += 1
            else:
                parsed_vals.append(np.nan)

        # Tüm değerlerden kaçınının sayısı
        all_parsed_finite = sum(1 for v in parsed_vals if v is not None and not (isinstance(v, float) and np.isnan(v)))
        parse_ratio = all_parsed_finite / len(non_null) if len(non_null) > 0 else 0

        # Eğer %50 moreiyu parse edilebiliyorsa → numeric
        if parse_ratio > 0.5:
            arr = np.array(parsed_vals, dtype=np.float64)
            mask = ~np.isfinite(arr)
            arr[mask] = np.nan
            # FIX: numeric dallarda missing_count'ı ham seriden değil, ayrıştırılmış dizinden hesapla
            missing_count = int(np.isnan(arr).sum())

            confidence = min(1.0, parse_ratio + 0.1)

            valid_count = sum(1 for v in parsed_vals if v is not None and not np.isnan(v))

            # Parça kodu sezgiseli: baştaki sıfır sinyali ("0012").
            # Yüksek benzersizlik (unique_ratio) sinyal olarak KULLANILMAZ —
            # sürekli ölçüm verisi doğası gereği yüksek benzersizliğe sahiptir.
            if _looks_like_code(raw_values):
                dtype = "categorical"
                confidence = 0.6
                values = np.array(
                    [str(v) if v is not None and not np.isnan(v) else "" for v in parsed_vals],
                    dtype=object,
                )
                stats = None
            else:
                dtype = "numeric"
                confidence = confidence
                values = arr
                # Stats
                # unique_count: finiti (finite = NaN olmayan) değerlerden hesapla
                unique_count = int(len(np.unique(arr[np.isfinite(arr)])))
                valid = arr[np.isfinite(arr)]
                stats = {}
                if len(valid) > 0:
                    stats["mean"] = float(valid.mean())
                    stats["std"] = float(valid.std())
                    stats["min"] = float(valid.min())
                    stats["max"] = float(valid.max())
                # Turkish format uyarısı
                if turkish_detected / valid_count > 0.5 if valid_count > 0 else False:
                    if stats is None:
                        stats = {}
                    stats["turkish_format_detected"] = turkish_detected > 0
            
            # Numeric branch'e continue ekle - fall-through "empty" bloklaması
            columns.append(Column(
                name=str(col_name), dtype=dtype, values=values,
                missing_count=missing_count, unique_count=unique_count,
                stats=stats, confidence=confidence,
            ))
            continue
        else:
            # Çok az sayısal → categorical
            dtype = "categorical"
            confidence = 0.4
            values = non_null.astype(str).values
            stats = None

            columns.append(Column(
            name=str(col_name), dtype=dtype, values=values,
            missing_count=missing_count, unique_count=unique_count,
            stats=stats, confidence=confidence,
            ))
            continue

        # 4) Empty veya fallback - bu blok parse_ratio <= 0.5 olduğunda 도달maz
        # çünkü yukarıdaki continue'lar her iki case'de de çalışır.
        # Ancak dışarıdaki yapı korunur.

    return Dataset(columns=columns, row_count=row_count, source_name=source_name)


def _is_datetime_series(series: "pd.Series") -> bool:
    """Bir pandas series'in tarih olup olmadığını kontrol et."""
    try:
        sample = series.head(50)
        if len(sample) == 0:
            return False

        converted = pd.to_datetime(sample, errors="coerce")
        # %50 moreiya tarih ise → true
        return converted.notna().sum() / len(sample) > 0.5
    except Exception:
        return False


def _parse_value_for_type(val: str) -> Optional[Dict[str, Any]]:
    """Bir değerden numeric çıkar, Türkçe formatı ile."""
    v = val.strip()

    # Yüzde
    if v.startswith("%"):
        try:
            pct = float(v[1:]) / 100.0
            return {"value": pct, "was_turkish": False}
        except ValueError:
            return None

    # Türkçe/İngilizce sayı
    result = clean_turkish_number(v)
    if result is not None:
        # Turkish miydi kontrol et (virgül varsa Türkçe-olabilir)
        # Eğer girişte virgül varsa ve nokta yoksa → Türkçe ihtimali yüksek
        has_comma = "," in v
        has_dot = "." in v
        if has_comma and not has_dot:
            return {"value": result, "was_turkish": True}
        # Eğer hem varsa, son karakterleri kontrol et
        elif has_comma and has_dot:
            last_comma = v.rfind(",")
            last_dot = v.rfind(".")
            if last_comma > last_dot:
                return {"value": result, "was_turkish": True}
        return {"value": result, "was_turkish": False}

    return None
"""Ölçüt — Veri Katmanı: Tip Çıkarımı Modülü

Her kolon için numeric, categorical, datetime, boolean, empty sınıflandırması.
Türkçe sayı formatı destekli: "1.234,56" → 1234.56
Tarih formatları: ISO, dd.MM.yyyy, dd/MM/yyyy, MM/dd/yyyy
Yüzde: "%12,5" → 0.125
Sayısal görünen ama kategori olması gereken durumlar (ör. parça kodu "0012")
Her kolon için confidence skoru
"""
from typing import Dict, Optional, Any, List, Tuple
import re
import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


# ------------------------------------------------------------
# Helper: Turkish number parsing
# ------------------------------------------------------------


def clean_turkish_number(val: str) -> Optional[float]:
    """Türkçe sayı formatını temizle ve float'a çevir.

    "1.234,56" → 1234.56
    "1,234.56" → 1234.56 (belirsizlik, uyarı)
    "%12,5" → 0.125
    """
    val = val.strip()

    # Boşsa None
    if not val or val.lower() in ("nan", "n/a", "-", ""):
        return None

    # Yüzde işaretini kaldır
    is_percentage = val.startswith("%")
    if is_percentage:
        val = val[1:]

    # Boşta kalmışsa None
    if not val or val.lower() in ("nan", "n/a", "-", ""):
        return None

    # Yüzde kontrolü - sıfırsa None döndür
    if not val:
        return None

    has_dot = "." in val
    has_comma = "," in val

    if has_dot and has_comma:
        # Belirsizlik: Türkçe'de "1.234,56" (virgül sonadır)
        # İngilizcede "1,234.56" (nokta sonadır)
        last_comma = val.rfind(",")
        last_dot = val.rfind(".")

        # Virgül noktadan sonrasa ve daha sonradaysa → Türkçe ondalık
        if last_comma > last_dot:
            # Türkçe format: noktaları (binlerler) kaldır, virgülü ondalık yap
            val = val.replace(".", "")
            # Birden fazla virgül varsa, sonuncisini ondalık yap, diğerlerini kaldır
            comma_count = val.count(",")
            if comma_count > 0:
                val = val.replace(",", "", comma_count - 1)  # Kaldır: tüm virgüller psonuncusu hariç
                val = val.replace(",", ".", 1)  # Sadece sonuncusunu noktaya çevir
        elif last_dot > last_comma:
            # İngilizce format: virgülleri (binlerler) kaldır, noktayı ondalık tut
            val = val.replace(",", "")
            # Birden fazla nokta varsa, sonuncusünü hariç bırak, diğerlerini kaldır
            dot_count = val.count(".")
            if dot_count > 1:
                val = val.replace(".", "", dot_count - 1)  # Kaldır: tüm noktaların psonuncusu hariç
        else:
            # Aynı pozisyon - varsayılan Türkçe yap
            val = val.replace(".", "")
            comma_count = val.count(",")
            if comma_count > 0:
                val = val.replace(",", "", comma_count - 1)
                val = val.replace(",", ".", 1)
    elif has_dot:
        # Sadece nokta (virgül yok)
        if val.count(".") > 1:
            # Birden fazla nokta → hepsi binlik ayırıcı ("1.234.567" → 1234567)
            val = val.replace(".", "")
        else:
            # Tek nokta: işareti ayırıp gövdeyi incele ("-10.5" → "10.5")
            sign = ""
            body = val
            if body and body[0] in "+-":
                sign = body[0]
                body = body[1:]
            int_part, _, frac_part = body.partition(".")
            if (not int_part) or int_part == "0" or len(frac_part) != 3:
                # Tam kısım "0" ("0.001") veya hane sayısı 3 değil ("10.5",
                # "1.25") → nokta ondalık ayırıcı; float() doğrudan çözer.
                pass
            else:
                # Tek nokta + tam kısım "0" değil + tam 3 hane → belirsiz
                # ("1.234" binlik de olabilir ondalık da). Binlik varsay ve
                # uyarı üret.
                logger.warning(
                    "Belirsiz sayı formatı: %r — nokta binlik ayırıcı varsayıldı "
                    "('1.234' → 1234). Ondalık kasıtlıysa veride '1,234' ya da "
                    "'1.2340' biçimi kullanın.",
                    val,
                )
                val = sign + int_part + frac_part
    elif has_comma:
        # Sadece virgül: ondalık ayırıcı yap
        val = val.replace(",", ".")

    try:
        result = float(val)
        if is_percentage:
            result = result / 100.0
        return result
    except ValueError:
        return None


# ------------------------------------------------------------
# Helper: Parça kodu sezgiseli
# ------------------------------------------------------------


def _looks_like_code(raw_values: list[str]) -> bool:
    """Parça kodu sezgiseli: ham değer baştaki sıfır içeriyorsa kod'dur ("0012").

    Sürekli ölçüm verisi doğası gereği yüksek benzersizliğe sahip olabilir;
    bu yüzden benzersizlik oranı (unique_ratio) tip belirlemede sinyal
    olarak kullanılmaz — yalnızca baştaki sıfır deseni kullanılır.
    """
    digit_like = 0
    leading_zero = 0
    for rv in raw_values:
        s = rv.strip()
        if not s:
            continue
        # yalnızca rakam + tek ayırıcı içeren değerler
        if not all(ch.isdigit() or ch in ".,-" for ch in s):
            continue
        digit_like += 1
        if len(s) > 1 and s[0] == "0" and s[1].isdigit():
            leading_zero += 1
    return digit_like > 0 and leading_zero / digit_like > 0.8


# ------------------------------------------------------------
# Type Inference
# ------------------------------------------------------------


def infer_type_from_values(
    values: List[str],
) -> Tuple[str, float, Optional[np.ndarray], List[str]]:
    """Bir kolon değerlerinden tip, confidence ve parsed değerleri çıkar.

    Returns:
        (tip, confidence, parsed_array, warnings)
    tip: "numeric" | "categorical" | "datetime" | "boolean" | "empty"
    confidence: 0.0 ile 1.0 arası
    parsed_array: None veya numpy dizisi
    warnings: Kullanıcıya gösterilecek uyarı listesi
    """
    warnings: List[str] = []

    # Boş kolon kontrolü
    if not values or all(v.strip() == "" for v in values):
        return "empty", 1.0, None, warnings

    # Boş olmayan değerleri filtrele
    non_empty = [v.strip() for v in values if v.strip() != ""]

    if not non_empty:
        return "empty", 1.0, None, warnings

    n_total = len(values)
    n_non_empty = len(non_empty)

    # ---------- Boolean ----------
    # "E/H", "Yes/No", "True/False", "1/0" gibi Türkçe ve İngilizce
    bool_patterns_e = {"e", "evet", "yes", "true", "1"}
    bool_patterns_h = {"h", "hayır", "no", "false", "0"}

    n_bool_e = sum(1 for v in non_empty if v.lower() in bool_patterns_e)
    n_bool_h = sum(1 for v in non_empty if v.lower() in bool_patterns_h)

    ratio_bool_e = n_bool_e / n_non_empty if n_non_empty > 0 else 0.0
    ratio_bool_h = n_bool_h / n_non_empty if n_non_empty > 0 else 0.0
    is_bool_main = ratio_bool_e >= 0.6 or ratio_bool_h >= 0.6

    if is_bool_main:
        # Eğer %90'un fazlası boolean patternse → boolean
        if ratio_bool_e > 0.9 or ratio_bool_h > 0.9:
            parsed_vals = []
            for v in non_empty:
                if v.lower() in bool_patterns_e:
                    parsed_vals.append(1.0)
                elif v.lower() in bool_patterns_h:
                    parsed_vals.append(0.0)
                else:
                    parsed_vals.append(np.nan)
        else:
            # %60-%90 arasında eşleşmeyse yine boolean kabul et
            parsed_vals = []
            for v in non_empty:
                if v.lower() in bool_patterns_e:
                    parsed_vals.append(1.0)
                elif v.lower() in bool_patterns_h:
                    parsed_vals.append(0.0)
                else:
                    parsed_vals.append(np.nan)
        confidence = min(1.0, (n_bool_e + n_bool_h) / n_non_empty + 0.1)
        warnings.append(
            f"Boolean algılandı: {n_bool_e + n_bool_h}/{n_non_empty} değer eşleşti."
        )
        return "boolean", confidence, np.array(parsed_vals, dtype=np.float64), warnings

    # ---------- Percentage ----------
    has_percent_any = any(v.startswith("%") for v in non_empty)
    n_percent = sum(1 for v in non_empty if v.startswith("%"))

    if has_percent_any and n_percent / n_non_empty > 0.5:
        # Yüzde majority vars → numeric olarak işle
        parsed_vals = []
        for v in non_empty:
            p = clean_turkish_number(v)
            if p is not None:
                parsed_vals.append(p)
            else:
                parsed_vals.append(np.nan)
        # Eğer çoğu başarılı olacaksa numeric kabul et
        n_parsed = sum(1 for p in parsed_vals if p is not None and not (isinstance(p, (float, np.floating)) and np.isnan(p)))
        if n_parsed / n_non_empty > 0.5:
            arr = np.array(parsed_vals, dtype=np.float64)
            mask = ~np.isfinite(arr)
            arr[mask] = np.nan
            confidence = min(1.0, n_percent / n_non_empty + 0.2)
            warnings.append(
                f"Yüzde formatı algılandı: {n_percent}/{n_non_empty} değer % ile başlıyor."
            )
            return "numeric", confidence, arr, warnings

    # ---------- Datetime ----------
    # Tarih formatları: ISO (YYYY-MM-DD), dd.MM.yyyy, dd/MM/yyyy, MM/dd/yyyy
    n_datetime = 0
    datetime_formats = ["%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%m/%d/%Y"]

    # Önceki 30 değerle dene (performans)
    sample_size = min(30, n_non_empty)
    for v in non_empty[:sample_size]:
        for fmt in datetime_formats:
            try:
                pd.to_datetime(v, format=fmt)
                n_datetime += 1
                break
            except (ValueError, TypeError):
                continue

    # %50 moreiya tarih formatı isomorphicse → datetime
    if n_non_empty > 0 and n_datetime / n_non_empty > 0.5:
        parsed_vals = []
        parse_warnings = []
        for v in non_empty:
            dt = pd.to_datetime(v, errors="coerce")
            if pd.isna(dt):
                # Format tam eşleşmiyor, sayısal mı kontrol et
                num = clean_turkish_number(v)
                if num is not None:
                    parsed_vals.append(num)
                else:
                    parsed_vals.append(np.nan)
                parse_warnings.append(
                    f"Tarih formatı çözümlenemedi, sayısal olarak işlendi: '{v}'"
                )
            else:
                parsed_vals.append(dt.timestamp())
        arr = np.array(parsed_vals, dtype=np.float64)
        confidence = min(1.0, n_datetime / n_non_empty + 0.1)
        warnings.extend(parse_warnings)
        return "datetime", confidence, arr, warnings

    # ---------- Numeric ----------
    # Sayı formatlarını dene (Türkçe ve İngilizce)
    numeric_vals = []
    numeric_count = 0
    turkish_style_count = 0
    english_style_count = 0
    parse_failures = 0

    for v in non_empty:
        # clean_turkish_number dene
        f = clean_turkish_number(v)
        if f is not None:
            numeric_vals.append(f)
            numeric_count += 1
            # Turkish style mı tespit et?
            # "1.234,56" -> has comma, has dot, last_comma > last_dot -> Turkish
            # "1,234.56" -> has comma, has dot, last_dot > last_comma -> English
            if "," in v and "." in v:
                last_comma = v.rfind(",")
                last_dot = v.rfind(".")
                if last_comma > last_dot:
                    turkish_style_count += 1
                else:
                    english_style_count += 1
            continue

        # Sadece nokta veya ayraçsız dene: virgülle ondalık yap
        try:
            # Önce virgülle dene (Türkçe etkisi)
            f2 = float(v.replace(",", "."))
            numeric_vals.append(f2)
            numeric_count += 1
            # Eğer virgül varsa ve nokta yoksa → Türkçe olasılığı yüksek
            if "," in v and "." not in v:
                turkish_style_count += 1
            elif "," in v and "." in v:
                # Belirsizlik - daha sonra kontrol edilecek
                pass
            continue
        except ValueError:
            parse_failures += 1

    if numeric_count / n_non_empty > 0.6:
        # Çoğu sayısal → numeric
        arr = np.array(numeric_vals, dtype=np.float64)
        # NaN'leri işaretle
        mask = ~np.isfinite(arr)
        arr[mask] = np.nan

        # Confidence
        confidence = min(1.0, numeric_count / n_non_empty + 0.1)

        # Eğer Türkçe format çoksa (virgül ile), uyarı ver
        if turkish_style_count > 0 and turkish_style_count / numeric_count > 0.5:
            warnings.append(
                "Sayısal format Türkçe (virgül ondalık) algılandı. Analiz sırasında dönüşüm yapıldı."
            )
            confidence *= 0.95  # Biraz confidence azalt

        # Sayısal görünen değerler arasında parça kodu sezgiseli:
        # baştaki sıfır deseni ("0012"). Yüksek benzersizlik sinyali
        # KULLANILMAZ — sürekli ölçüm verisi de yüksek benzersizliğe sahiptir.
        if _looks_like_code(non_empty):
            warnings.append(
                "Değerlerin çoğu sayısal görünüyor ancak baştaki sıfır deseni "
                "parça koduna işaret ediyor; kategorik olarak işleniyor."
            )
            return "categorical", 0.6, np.array(non_empty, dtype=object), warnings

        warnings.append(
            f"Numeric tip algılandı: {numeric_count}/{n_non_empty} değer sayı olarak parse edildi."
        )
        return "numeric", confidence, arr, warnings

    # ---------- Categorical ----------
    # Sayısal görünen ama kategori (parça kodu "0012", telefon no vb.)
    unique_ratio = len(set(non_empty)) / n_non_empty if n_non_empty > 0 else 0

    # Parça kodu sezgiseli: baştaki sıfır deseni + kısmen sayısal parse.
    # Yüksek benzersizlik (unique_ratio) tek başına sınıflandırma sebebi
    # DEĞİLDİR — sürekli ölçüm verisi de yüksek benzersizliğe sahiptir.
    if _looks_like_code(non_empty) and numeric_count / n_non_empty > 0.3:
        arr = np.array(non_empty, dtype=object)
        warnings.append(
            "Baştaki sıfır deseni parça koduna işaret ediyor; "
            "kategorik olarak işleniyor."
        )
        return "categorical", 0.6, arr, warnings

    # Sadece kategorik - çok unique
    if unique_ratio > 0.9:
        arr = np.array(non_empty, dtype=object)
        confidence = min(1.0, unique_ratio * 0.7 + 0.3)
        warnings.append(
            "Çok fazla farklı değer, kategorik tip olarak işleniyor."
        )
        return "categorical", confidence, arr, warnings

    # Küçük benzersiz oranlı ama sayısal değilse → categorical
    if unique_ratio > 0.5:
        arr = np.array(non_empty, dtype=object)
        confidence = min(1.0, unique_ratio * 0.6 + 0.4)
        warnings.append(
            "Benzersiz oran orta, kategorik olarak işleniyor."
        )
        return "categorical", confidence, arr, warnings

    # Hiçbirşey yapamadıysa numeric fallback
    try:
        arr = np.array(numeric_vals[:n_non_empty], dtype=np.float64)
        mask = ~np.isfinite(arr)
        arr[mask] = np.nan
        confidence = 0.5
        warnings.append("Tip belirleme zorlandığı için numeric fallback kullanıldı.")
        return "numeric", confidence, arr, warnings
    except Exception:
        arr = np.array(non_empty, dtype=object)
        confidence = 0.3
        warnings.append("Tip belirlenemedi, categorical fallback kullanıldı.")
        return "categorical", confidence, arr, warnings


# ------------------------------------------------------------
# Column Dataclass
# ------------------------------------------------------------


from dataclasses import dataclass, field


@dataclass
class Column:
    """Tek bir kolonun veri seti tanımı."""

    name: str
    dtype: str  # "numeric", "categorical", "datetime", "boolean", "empty"
    values: np.ndarray  # numpy dizesi veya sayılar
    missing_count: int  # Eksik/NaN sayısı
    unique_count: int  # Benzersiz değer sayısı
    stats: Optional[Dict[str, Any]] = field(default=None)  # İstatistik özetleri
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
    warnings: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.columns:
            self.columns = []
        if self.row_count <= 0 and len(self.columns) > 0:
            # values uzunluğundan türeltilebilir
            first_len = len(self.columns[0].values) if self.columns[0].values else 0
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
# Handy factory function: Pandas DataFrame'den Dataset oluştur
# ------------------------------------------------------------


def from_pandas_df(df: "pd.DataFrame", source_name: str = "unknown") -> Dataset:
    """Pandas DataFrame'ten Dataset oluştur.

    Dtype inference -> Column objelerine çeviri.
    """
    import pandas as pd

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
            # Boolean
            values = np.array(non_null.values, dtype=float)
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
        # Pandas to_numeric with coerce
        numeric_series = pd.to_numeric(col_series, errors="coerce")

        non_null_count = len(non_null)
        if non_null_count > 0:
            numeric_convertible = numeric_series.notna().sum()
            ratio = numeric_convertible / non_null_count

            if ratio > 0.7:
                # %70 moreiya sayısal → numeric
                raw_values = col_series.astype(str).tolist()
                parsed_vals = []
                turkish_detected = 0

                for rv in raw_values:
                    parsed = _parse_value_for_type(rv)
                    if parsed is not None:
                        parsed_vals.append(parsed["value"])
                        if parsed.get("was_turkish", False):
                            turkish_detected += 1
                    else:
                        parsed_vals.append(np.nan)

                arr = np.array(parsed_vals, dtype=np.float64)
                mask = ~np.isfinite(arr)
                arr[mask] = np.nan

                # Confidence
                confidence = min(1.0, ratio + 0.1)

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
                else:
                    dtype = "numeric"
                    confidence = confidence
                    values = arr
                    # Stats
                    valid = arr[np.isfinite(arr)]
                    stats = {}
                    if len(valid) > 0:
                        stats["mean"] = float(valid.mean())
                        stats["std"] = float(valid.std())
                        stats["min"] = float(valid.min())
                        stats["max"] = float(valid.max())
            else:
                # Çok az sayısal → categorical
                dtype = "categorical"
                confidence = 0.4
                values = non_null.astype(str).values

            columns.append(Column(
                name=str(col_name), dtype=dtype, values=values,
                missing_count=missing_count, unique_count=unique_count,
                stats=stats, confidence=confidence,
            ))
            continue

        # 4) Empty veya fallback
        dtype = "empty"
        confidence = 1.0
        values = np.array([], dtype=object)

        columns.append(Column(
            name=str(col_name), dtype=dtype, values=values,
            missing_count=missing_count, unique_count=unique_count,
            stats=None, confidence=confidence,
        ))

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
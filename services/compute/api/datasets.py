"""Ölçüt — API: Dataset Endpoint'leri

Veri yükleme, listeleme ve silme uçları.
Sözleşme: docs/api-contract-v1.md §1
"""
import io
import tempfile
import os
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from data.ingest import read_file
from data.dataset import from_pandas_df, Dataset, Column
from api.storage import store


router = APIRouter(prefix="/datasets", tags=["datasets"])

# Desteklenen dosya uzantıları
ALLOWED_EXTENSIONS = {".csv", ".tsv", ".xlsx", ".xls"}
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB


class DatasetColumnResponse(BaseModel):
    """API yanıt kolonu modeli."""
    name: str
    dtype: str
    index: int
    missing_count: int
    unique_count: int
    confidence: float
    stats: Dict[str, Any] = Field(default_factory=dict)


class PreviewResponse(BaseModel):
    """Önizleme yanıtı."""
    rows: List[List[str]]
    truncated: bool


class DatasetUploadResponse(BaseModel):
    """Yükleme yanıtı modeli."""
    dataset_id: str
    source_name: str
    row_count: int
    column_count: int
    columns: List[DatasetColumnResponse]
    preview: PreviewResponse
    warnings: List[str] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    """Hata yanıtı modeli."""
    error: Dict[str, str]


def _format_error(code: str, message_tr: str) -> JSONResponse:
    """Standart hata yanıtı oluştur."""
    return JSONResponse(
        status_code=_code_to_status(code),
        content={"error": {"code": code, "message_tr": message_tr}},
    )


def _code_to_status(code: str) -> int:
    """Hata kodunu HTTP status'a çevir."""
    mapping = {
        "INVALID_FILE": 400,
        "FILE_TOO_LARGE": 413,
        "UNPARSEABLE": 422,
        "DATASET_NOT_FOUND": 404,
    }
    return mapping.get(code, 500)


def _validate_file_extension(filename: str) -> bool:
    """Dosya uzantısını kontrol et."""
    ext = os.path.splitext(filename.lower())[1]
    return ext in ALLOWED_EXTENSIONS


def _build_column_response(col: Column, index: int) -> DatasetColumnResponse:
    """Column objesini API yanıt modeline çevir."""
    stats = col.stats or {}
    # stats formatını sözleşmeye göre düzenle
    formatted_stats = {}
    if col.dtype == "numeric" and stats:
        formatted_stats = {
            "min": stats.get("min"),
            "max": stats.get("max"),
            "mean": stats.get("mean"),
            "std": stats.get("std"),
        }
        # None değerleri filtrele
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

    return DatasetColumnResponse(
        name=col.name,
        dtype=col.dtype,
        index=index,
        missing_count=col.missing_count,
        unique_count=col.unique_count,
        confidence=round(col.confidence, 3),
        stats=formatted_stats,
    )


def _build_preview(ds: Dataset, max_rows: int = 20) -> PreviewResponse:
    """Dataset'ten string değerlerle önizleme oluştur."""
    if ds.row_count == 0 or not ds.columns:
        return PreviewResponse(rows=[], truncated=False)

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
                    # Sayısal değerleri string'e çevir (kayıpsız)
                    row.append(str(val))
                else:
                    row.append(str(val))
            else:
                row.append("")
        rows.append(row)

    return PreviewResponse(rows=rows, truncated=ds.row_count > max_rows)


def _build_response(ds: Dataset, dataset_id: str) -> DatasetUploadResponse:
    """Dataset'ten tam API yanıtı oluştur."""
    columns = [_build_column_response(col, i) for i, col in enumerate(ds.columns)]
    preview = _build_preview(ds)
    warnings = ds.warnings or []

    return DatasetUploadResponse(
        dataset_id=dataset_id,
        source_name=ds.source_name,
        row_count=ds.row_count,
        column_count=len(ds.columns),
        columns=columns,
        preview=preview,
        warnings=warnings,
    )


@router.post("", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(file: UploadFile = File(...)):
    """Dosya yükle, veri seti oluştur ve metadata döndür."""
    # Uzantı kontrolü
    if not file.filename or not _validate_file_extension(file.filename):
        return _format_error(
            "INVALID_FILE",
            "Desteklenmeyen dosya formatı. İzin verilenler: .csv, .tsv, .xlsx, .xls",
        )

    # İçeriği oku ve boyut kontrolü
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        return _format_error(
            "FILE_TOO_LARGE",
            f"Dosya çok büyük. Maksimum {MAX_FILE_SIZE // (1024*1024)} MB izin verilir.",
        )

    # Geçici dosyaya yaz
    suffix = os.path.splitext(file.filename)[1]
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # Dosyayı oku
        df, info = read_file(tmp_path)
    except ValueError as e:
        return _format_error("UNPARSEABLE", f"Dosya okunamadı: {str(e)}")
    except Exception as e:
        return _format_error("UNPARSEABLE", f"Dosya işlenirken hata: {str(e)}")
    finally:
        # Geçici dosyayı sil
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    # Dataset oluştur
    ds = from_pandas_df(df, source_name=file.filename)

    # Info'daki uyarıları da ekle (encoding, delimiter vb.)
    if "warnings" in info:
        ds.warnings.extend(info["warnings"])

    # Depola
    dataset_id = store.put_dataset(ds)

    # Yanıt oluştur
    response = _build_response(ds, dataset_id)
    return response


@router.get("/{dataset_id}", response_model=DatasetUploadResponse)
async def get_dataset(dataset_id: str):
    """Depolanan veri setini getir."""
    ds = store.get_dataset(dataset_id)
    if ds is None:
        return _format_error("DATASET_NOT_FOUND", "Veri seti bulunamadı veya süresi dolmuş.")
    return _build_response(ds, dataset_id)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(dataset_id: str):
    """Veri setini sil."""
    deleted = store.delete_dataset(dataset_id)
    if not deleted:
        return _format_error("DATASET_NOT_FOUND", "Veri seti bulunamadı veya zaten silinmiş.")
    return JSONResponse(status_code=status.HTTP_204_NO_CONTENT, content=None)
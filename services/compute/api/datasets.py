"""Ölçüt — API: Dataset Endpoint'leri (İnce FastAPI Wrapper)

İş mantığı api/core.py'de; bu dosya sadece HTTP katmanı.
Mevcut 30+ testin birebir aynı davranmasını korur.
"""

import io
import tempfile
import os
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, UploadFile, File, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from api.core import (
    CoreError,
    _code_to_status,
    upload_dataset,
    get_dataset,
    delete_dataset,
    store,
    _validate_file_extension,
    MAX_FILE_SIZE,
    ALLOWED_EXTENSIONS,
)

router = APIRouter(prefix="/datasets", tags=["datasets"])


class DatasetColumnResponse(BaseModel):
    name: str
    dtype: str
    index: int
    missing_count: int
    unique_count: int
    confidence: float
    stats: Dict[str, Any] = Field(default_factory=dict)


class PreviewResponse(BaseModel):
    rows: List[List[str]]
    truncated: bool


class DatasetUploadResponse(BaseModel):
    dataset_id: str
    source_name: str
    row_count: int
    column_count: int
    columns: List[DatasetColumnResponse]
    preview: PreviewResponse
    warnings: List[str] = Field(default_factory=list)


def _format_error(code: str, message_tr: str) -> JSONResponse:
    return JSONResponse(
        status_code=_code_to_status(code),
        content={"error": {"code": code, "message_tr": message_tr}},
    )


@router.post("", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset_endpoint(file: UploadFile = File(...)):
    if not file.filename or not _validate_file_extension(file.filename):
        return _format_error(
            "INVALID_FILE",
            "Desteklenmeyen dosya formatı. İzin verilenler: .csv, .tsv, .xlsx, .xls"
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        return _format_error(
            "FILE_TOO_LARGE",
            f"Dosya çok büyük. Maksimum {MAX_FILE_SIZE // (1024*1024)} MB izin verilir."
        )

    try:
        result = upload_dataset(file.filename, content)
        return result
    except CoreError as e:
        return _format_error(e.code, e.message_tr)


@router.get("/{dataset_id}", response_model=DatasetUploadResponse)
async def get_dataset_endpoint(dataset_id: str):
    try:
        result = get_dataset(dataset_id)
        return result
    except CoreError as e:
        return _format_error(e.code, e.message_tr)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset_endpoint(dataset_id: str):
    try:
        deleted = delete_dataset(dataset_id)
        if not deleted:
            return _format_error("DATASET_NOT_FOUND", "Veri seti bulunamadı veya zaten silinmiş.")
        return JSONResponse(status_code=status.HTTP_204_NO_CONTENT, content=None)
    except CoreError as e:
        return _format_error(e.code, e.message_tr)
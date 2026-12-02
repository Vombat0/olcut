"""Ölçüt — Analiz API uçları (İnce FastAPI Wrapper)

İş mantığı api/core.py'de; bu dosya sadece HTTP katmanı.
Mevcut testlerin birebir aynı davranmasını korur.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from api.core import (
    CoreError,
    _code_to_status,
    get_catalog,
    run_analysis,
    get_run,
    store,
    ANALYSIS_META,
    _CATEGORIES,
)

router = APIRouter(prefix="/analyses", tags=["analyses"])


_DECISION_KEYS = ("decision", "decision_tr", "icon", "color", "recommended_actions")


class RunRequest(BaseModel):
    dataset_id: str = ""
    analysis_id: str = ""
    params: Dict[str, Any] = Field(default_factory=dict)


def _error(status_code: int, code: str, message_tr: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message_tr": message_tr}},
    )


@router.get("/catalog")
def get_catalog_endpoint() -> Dict[str, Any]:
    return get_catalog()


@router.post("")
def run_analysis_endpoint(body: RunRequest):
    try:
        result = run_analysis(body.dataset_id, body.analysis_id, body.params)
        return result
    except CoreError as e:
        return _error(_code_to_status(e.code), e.code, e.message_tr)


@router.get("/{run_id}")
def get_run_endpoint(run_id: str):
    try:
        result = get_run(run_id)
        return result
    except CoreError as e:
        return _error(_code_to_status(e.code), e.code, e.message_tr)


# Backward compatibility — core'dan gerekli yardımcıları re-export et
from api.core import to_ui_graph  # noqa: E402

__all__ = ["router", "get_catalog", "run_analysis", "get_run", "to_ui_graph"]
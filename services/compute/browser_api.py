"""Ölçüt — Pyodide / Tarayıcı JSON Facade

FastAPI/Pydantic import etmez. Sadece stdlib + core.
Komut tabanlı dispatch: health, catalog, upload_dataset, get_dataset, run_analysis, get_run, delete_dataset.
"""

from __future__ import annotations

import base64
import json
from typing import Any, Dict, List, Optional

from api.core import (
    CoreError,
    _code_to_status,
    upload_dataset,
    get_dataset,
    delete_dataset,
    get_catalog,
    run_analysis,
    get_run,
)


# --------------------------------------------------------------------------- #
# JSON Serileştirme — NaN/inf güvenli
# --------------------------------------------------------------------------- #

class _SafeJSONEncoder(json.JSONEncoder):
    """NaN, Infinity, -Infinity → None dönüştürür (JS tarafı için)."""
    def iterencode(self, o, _one_shot=False):
        # allow_nan=False ile override ediyoruz; iterencode kullanmaz ama yine de override
        return super().iterencode(o, _one_shot=_one_shot)

    def encode(self, o):
        # NaN/inf içeren float'ları None'a çevir
        def _sanitize(obj):
            if isinstance(obj, float):
                if obj != obj or obj == float("inf") or obj == float("-inf"):  # NaN or inf
                    return None
                return obj
            if isinstance(obj, dict):
                return {k: _sanitize(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [_sanitize(v) for v in obj]
            if isinstance(obj, tuple):
                return tuple(_sanitize(v) for v in obj)
            return obj

        return super().encode(_sanitize(o))


def _json_dumps_safe(obj: Any) -> str:
    """NaN/inf güvenli JSON string üret."""
    return _SafeJSONEncoder(allow_nan=False, separators=(",", ":"), ensure_ascii=False).encode(obj)


# --------------------------------------------------------------------------- #
# Dispatch
# --------------------------------------------------------------------------- #

def dispatch(command: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Komutu çalıştır, ham dict döndür (HTTP status yok)."""
    try:
        if command == "health":
            return {
                "status": "ok",
                "service": "compute",
                "version": "0.2.0",
                "analyses": 15,
                "timestamp": __import__("datetime").datetime.utcnow().isoformat() + "Z",
            }

        elif command == "catalog":
            return get_catalog()

        elif command == "upload_dataset":
            filename = payload.get("filename")
            content_base64 = payload.get("content_base64")
            if not filename or not content_base64:
                raise CoreError("MISSING_PARAM", "filename ve content_base64 zorunludur.")
            content = base64.b64decode(content_base64)
            return upload_dataset(filename, content)

        elif command == "get_dataset":
            dataset_id = payload.get("dataset_id")
            if not dataset_id:
                raise CoreError("MISSING_PARAM", "dataset_id zorunludur.")
            return get_dataset(dataset_id)

        elif command == "run_analysis":
            dataset_id = payload.get("dataset_id")
            analysis_id = payload.get("analysis_id")
            params = payload.get("params", {})
            if not dataset_id or not analysis_id:
                raise CoreError("MISSING_PARAM", "dataset_id ve analysis_id zorunludur.")
            return run_analysis(dataset_id, analysis_id, params)

        elif command == "get_run":
            run_id = payload.get("run_id")
            if not run_id:
                raise CoreError("MISSING_PARAM", "run_id zorunludur.")
            return get_run(run_id)

        elif command == "delete_dataset":
            dataset_id = payload.get("dataset_id")
            if not dataset_id:
                raise CoreError("MISSING_PARAM", "dataset_id zorunludur.")
            deleted = delete_dataset(dataset_id)
            if not deleted:
                raise CoreError("DATASET_NOT_FOUND", "Veri seti bulunamadı veya zaten silinmiş.")
            return {"deleted": True, "dataset_id": dataset_id}

        else:
            raise CoreError("INVALID_COMMAND", f"Bilinmeyen komut: {command}")

    except CoreError as e:
        return {"error": e.message_tr, "code": e.code}
    except Exception as e:
        return {"error": f"İç hata: {str(e)}", "code": "INTERNAL_ERROR"}


def dispatch_json(command: str, payload) -> str:
    """dispatch + JSON string (NaN/inf güvenli).

    payload: dict VEYA JSON-string (Pyodide köprüsü string gönderir).
    """
    if isinstance(payload, str):
        payload = json.loads(payload) if payload.strip() else {}
    return _json_dumps_safe(dispatch(command, payload))


# --------------------------------------------------------------------------- #
# Dışa Aktarımlar
# --------------------------------------------------------------------------- #

__all__ = ["dispatch", "dispatch_json"]
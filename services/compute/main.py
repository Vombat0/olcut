"""Ölçüt - Compute Service

Web tabanlı istatistiksel süreç kontrolü (SPC) ve kalite analizi motoru.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any, List
import hashlib
import json

# API router'larını içe aktar
from api import datasets, analyses

app = FastAPI(
    title="Ölçüt Compute Service",
    version="0.2.0",
    description="Statistical Process Control and Quality Analysis Engine"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Router'ları ekle
app.include_router(datasets.router, prefix="/api")
app.include_router(analyses.router, prefix="/api")


class AnalysisSpec(BaseModel):
    """İstatistiksel analizin bildirimsel tanımı."""
    id: str
    name_tr: str
    name_en: str
    category: str = Field(..., pattern="^(basic|anova|regression|spc|capability|nonparam|table|power)$")
    description_tr: str
    inputs: List[Dict[str, Any]] = Field(default_factory=list)
    options: List[Dict[str, Any]] = Field(default_factory=list)
    preconditions: List[Dict[str, Any]] = Field(default_factory=list)
    compute: Dict[str, Any] = Field(default_factory=dict)
    assumptions: List[Dict[str, Any]] = Field(default_factory=list)
    outputs: Dict[str, Any] = Field(default_factory=dict)
    narrative_slots: List[str] = Field(default_factory=list)
    graph_spec: Optional[Dict[str, Any]] = None


class AnalysisResult(BaseModel):
    """Motorun ürettiği standart sonuç."""
    analysis_id: str
    spec_version: str
    executed_at: str
    inputs_hash: str
    status: str = Field(..., pattern="^(ok|warning|error)$")
    tables: List[Dict[str, Any]] = Field(default_factory=list)
    scalars: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    checks: List[Dict[str, Any]] = Field(default_factory=list)
    report_card: Optional[Dict[str, Any]] = None
    narrative: Optional[Dict[str, Any]] = None
    graphs: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    provenance: Optional[Dict[str, Any]] = None


@app.get("/health")
async def health_check():
    """Servis sağlık kontrolü."""
    return {
        "status": "ok",
        "service": "compute",
        "version": "0.2.0",
        "analyses": 5,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@app.get("/api/health")
async def health_check_api():
    """API öneki ile sağlık kontrolü (proxy için)."""
    return {
        "status": "ok",
        "service": "compute",
        "version": "0.2.0",
        "analyses": 5,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@app.get("/spec/{spec_id}")
async def get_spec(spec_id: str):
    """Analiz özelliğini al."""
    # Placeholder - will be replaced by contract-based specs
    return {"error": "Spec not implemented yet", "spec_id": spec_id}


@app.post("/analyze")
async def analyze(spec: AnalysisSpec):
    """Belirtilen analiz spec'ini çalıştır."""
    inputs_hash = hashlib.sha256(
        json.dumps(spec.inputs if hasattr(spec, 'inputs') else []).encode()
    ).hexdigest()[:16]

    return AnalysisResult(
        analysis_id=f"analysis_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        spec_version="0.1.0",
        executed_at=datetime.utcnow().isoformat() + "Z",
        inputs_hash=inputs_hash,
        status="ok",
        tables=[],
        scalars={},
        checks=[],
        provenance={"engine_version": "0.1.0", "notes": "Placeholder response"}
    )


@app.get("/")
async def root():
    """API kök endpoint'i."""
    return {
        "name": "Ölçüt Compute Service",
        "version": "0.2.0",
        "endpoints": ["/health", "/api/health", "/spec/{spec_id}", "/analyze", "/api/datasets"]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
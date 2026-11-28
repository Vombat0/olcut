from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Any, Optional
from datetime import datetime

class Manifest(BaseModel):
    """Proje manifest şeması."""
    format_version: str = Field(..., description="Semver format sürümü (örn: 1.0.0)")
    engine_version: str = Field(..., description="Kullanılan analiz motoru sürümü")
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z", description="Oluşturulma zamanı (ISO8601)")
    modified_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z", description="Son değiştirilme zamanı (ISO8601)")
    name: str
    description: str
    datasets: List[str] = Field(default_factory=list, description="Veri dosyalarının yolları (örn: dataset.parquet)")
    analysis_ids: List[str] = Field(default_factory=list, description="Projede kullanılan analiz ID'leri")

# AnalysisSpec ve AnalysisResult'taki yapıları temel alarak gerekli tipler burada tanımlanır
# Ancak tam tipleri harici contract dosyalarından import etmek daha doğru olacaktır.
# Bu yapıda sadece Manifest'i tanımlıyoruz.

# Diğer model tanımlamaları (AnalysisSpec, AnalysisResult) harici contract dosyalarından alınacaktır.
# Örnek olarak basit bir veri tipi ekleyelim.
class SimpleDataSet(BaseModel):
    name: str
    path: str
    
# Tam model tanımı için harici importlar gereklidir.
# from packages.contracts.AnalysisSpec import AnalysisSpec
# from packages.contracts.AnalysisResult import AnalysisResult

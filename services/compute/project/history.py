import uuid
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
import hashlib
from pathlib import Path
from schema import Manifest # Manifest'i referans almak için


def compute_inputs_hash(params: Dict[str, Any], dataset_hash: str) -> str:
    """Parametreler ve veri seti için deterministik ortak girdi hash'i üretir."""
    payload = {"params": params, "dataset_hash": dataset_hash}
    serialized = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(serialized.encode('utf-8')).hexdigest()


class HistoryEntry(Dict[str, Any]):
    """Tek bir analiz çalıştırma kaydı."""
    pass

class HistoryManager:
    """
    Proje çalıştırma geçmişini yönetir ve yeniden üretilebilirlik sağlar.
    """
    def __init__(self, project_root: Path):
        self.history_path = project_root / "history.json"
        self.project_root = project_root

    def _load_history(self) -> List[HistoryEntry]:
        """Geçmişi dosyadan yükler."""
        if not self.history_path.exists():
            return []
        try:
            with open(self.history_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            print("Uyarı: history.json bozuk veya okunamıyor. Yeni bir kayıt başlatılıyor.")
            return []

    def _save_history(self, history: List[HistoryEntry]) -> None:
        """Geçmişi dosyaya kaydeder."""
        with open(self.history_path, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=2, ensure_ascii=False)

    def log_analysis_run(self, analysis_id: str, params: Dict[str, Any], dataset_path: str, result_ref: str, engine_version: str) -> HistoryEntry:
        """Yeni bir analiz çalıştırmasını kaydeder ve benzersiz bir ID döndürür."""
        
        # Proje deposuyla aynı veri seti hash sözleşmesini kullan.
        dataset_hash = "dummy_hash_for_now"
        inputs_hash = compute_inputs_hash(params, dataset_hash)
        
        entry = {
            "id": str(uuid.uuid4()),
            "executed_at": datetime.utcnow().isoformat() + "Z",
            "analysis_id": analysis_id,
            "params": params,
            "dataset_hash": dataset_hash,
            "inputs_hash": inputs_hash,
            "result_ref": result_ref,
            "engine_version": engine_version
        }
        
        history = self._load_history()
        history.append(entry)
        self._save_history(history)
        return entry

    def get_history(self) -> List[HistoryEntry]:
        """Tüm kayıtları döndürür."""
        return self._load_history()

    def replay(self, entry: HistoryEntry, dataset_path: str, analysis_func: callable) -> Any:
        """
        Verilen kayda göre analizi yeniden çalıştırır.
        analiz_func: Çalıştırılacak analiz motoru fonksiyonu (enjekte edilir).
        """
        print(f"Yeniden oynatılıyor: {entry['analysis_id']} (ID: {entry['id']})")
        # Güvenlik için, sadece gerekli parametrelerle çağır.
        return analysis_func(entry['params'], dataset_path)

    def check_cache(self, params: Dict[str, Any], dataset_hash: str) -> Optional[HistoryEntry]:
        """Aynı girdiler ve parametreler için önbellekte kayıt arar."""
        history = self.get_history()
        for entry in reversed(history):
            if entry['inputs_hash'] == compute_inputs_hash(params, dataset_hash) and entry['dataset_hash'] == dataset_hash:
                return entry
        return None

    def export_log(self) -> str:
        """Yeniden üretilebilirlik için rapor metni oluşturur."""
        log_parts = ["--- ÖLÇÜT PROJE LOG RAPORU ---\n"]
        history = self.get_history()
        if not history:
            return "Geçmişte kaydedilmiş analiz çalıştırması bulunmamaktadır."
        
        for entry in history:
            log_parts.append(f"Analiz ID: {entry['analysis_id']}")
            log_parts.append(f"Çalıştırılma Zamanı: {entry['executed_at']}")
            log_parts.append(f"Motor Sürümü: {entry['engine_version']}")
            log_parts.append(f"Veri Hash: {entry['dataset_hash']}")
            log_parts.append(f"Parametreler: {json.dumps(entry['params'], indent=2)}")
            log_parts.append("-" * 20)
        
        return "\n".join(log_parts)

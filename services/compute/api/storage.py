"""Ölçüt — API Depolama: Bellek içi TTL'li veri deposu.

Dataset ve analiz sonuçlarını işlem belleğinde tutar.
Thread-safe, TTL (1 saat) ve periyodik temizlik sağlar.
"""
import threading
import time
import secrets
from typing import Any, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class _StoredItem:
    """Depolanan öğe + son erişim zamanı."""
    value: Any
    last_accessed: float = field(default_factory=time.time)


class Store:
    """Bellek içi veri deposu.

    - Thread-safe (threading.Lock)
    - TTL: 3600 saniye (1 saat)
    - Her erişimde süresi geçenleri temizler
    - ID formatı: "ds_" + 8 hex (dataset), "run_" + 8 hex (result)
    """

    TTL_SECONDS = 3600

    def __init__(self):
        self._datasets: Dict[str, _StoredItem] = {}
        self._results: Dict[str, _StoredItem] = {}
        self._lock = threading.Lock()

    def _cleanup_expired(self, store: Dict[str, _StoredItem]) -> None:
        """Süresi geçen öğeleri temizle."""
        now = time.time()
        expired_keys = [
            key for key, item in store.items()
            if now - item.last_accessed > self.TTL_SECONDS
        ]
        for key in expired_keys:
            del store[key]

    def _generate_dataset_id(self) -> str:
        """Dataset ID oluştur: 'ds_' + 8 hex."""
        return "ds_" + secrets.token_hex(4)

    def _generate_run_id(self) -> str:
        """Run ID oluştur: 'run_' + 8 hex."""
        return "run_" + secrets.token_hex(4)

    # --- Dataset methods ---

    def put_dataset(self, ds: Any) -> str:
        """Dataset'i depola, ID döndür."""
        dataset_id = self._generate_dataset_id()
        with self._lock:
            self._cleanup_expired(self._datasets)
            self._datasets[dataset_id] = _StoredItem(value=ds)
        return dataset_id

    def get_dataset(self, dataset_id: str) -> Optional[Any]:
        """Dataset'i al, yoksa None."""
        with self._lock:
            self._cleanup_expired(self._datasets)
            item = self._datasets.get(dataset_id)
            if item is not None:
                item.last_accessed = time.time()
                return item.value
            return None

    def delete_dataset(self, dataset_id: str) -> bool:
        """Dataset'i sil, varsa True döndür."""
        with self._lock:
            self._cleanup_expired(self._datasets)
            if dataset_id in self._datasets:
                del self._datasets[dataset_id]
                return True
            return False

    # --- Result methods ---

    def put_result(self, result: dict) -> str:
        """Analiz sonucunu depola, run_id döndür."""
        run_id = self._generate_run_id()
        with self._lock:
            self._cleanup_expired(self._results)
            self._results[run_id] = _StoredItem(value=result)
        return run_id

    def get_result(self, run_id: str) -> Optional[dict]:
        """Analiz sonucunu al, yoksa None."""
        with self._lock:
            self._cleanup_expired(self._results)
            item = self._results.get(run_id)
            if item is not None:
                item.last_accessed = time.time()
                return item.value
            return None


# Modül düzeyinde tek Store örneği
store = Store()
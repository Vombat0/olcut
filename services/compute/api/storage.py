"""Ölçüt — API Depolama: Geriye Dönük Uyumluluk Wrapper

api.core.store'u re-export eder. Mevcut testler api.storage.store import eder.
"""

from api.core import store

__all__ = ["store"]
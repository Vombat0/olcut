"""Ölçüt — Kural Motoru: çekirdek sözleşme.

Bu modül ``Check`` veri yapısını ve ``CheckRunner`` sınıfını tanımlar.
Tüm kontrol sonuçları bu sözleşmeye uygun olarak üretilir.

Türkçe docstring, kod İngilizce. Deterministik: aynı girdi aynı çıktı,
hiçbir rastgelelik / LLM çağrısı yok.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

# Geçerli Check.status değerleri.
CHECK_STATUS_PASS = "pass"
CHECK_STATUS_WARN = "warn"
CHECK_STATUS_FAIL = "fail"
CHECK_STATUS_NA = "na"

VALID_STATUSES = (
    CHECK_STATUS_PASS,
    CHECK_STATUS_WARN,
    CHECK_STATUS_FAIL,
    CHECK_STATUS_NA,
)


@dataclass
class Check:
    """Tek bir kural kontrolünün sonucu.

    Parameters
    ----------
    check:
        Kontrol kimliği ("normality", "outliers", "sample_size", ...).
    status:
        "pass" | "warn" | "fail" | "na".
    evidence:
        Ölçülmüş kanıt. Örn. {"test": "Anderson-Darling", "stat": 1.24, "p": 0.021}.
    message_tr:
        Son kullanıcıya gösterilecek sade Türkçe açıklama.
    remedy_tr:
        Kullanıcıya ne yapması gerektiğini söyleyen eyleme dönük Türkçe metin.
    weight:
        Rapor kartı skorundaki ağırlık (0-3). 0 = etkisiz, 3 = kritik.
    """

    check: str
    status: str
    evidence: dict = field(default_factory=dict)
    message_tr: str = ""
    remedy_tr: str = ""
    weight: int = 1

    def __post_init__(self) -> None:
        if self.status not in VALID_STATUSES:
            raise ValueError(
                f"Geçersiz Check.status: {self.status!r}. "
                f"Geçerli değerler: {VALID_STATUSES}"
            )
        if not isinstance(self.weight, int) or not (0 <= self.weight <= 3):
            raise ValueError(
                f"weight 0-3 arası bir tamsayı olmalıdır, gelen: {self.weight!r}"
            )


@dataclass
class CheckResult:
    """CheckRunner'ın tek bir kontrolü için döndürdüğü sarmalayıcı."""

    check: Check
    skipped: bool = False
    skip_reason: Optional[str] = None
    error: Optional[str] = None


class CheckRunner:
    """Kayıtlı kontrolleri sırayla çalıştırır.

    Her kontrol bir çağrılabilir (callable) nesne olmalı ve ``Check`` döndürmelidir.
    Bir kontrol hata fırlattığında çökmez: ``status="na"`` ile hata notlu bir Check
    üretilir ve çalışmaya devam edilir.

    Attributes
    ----------
    registry:
        check_ad -> callable eşlemesi.
    order:
        Çalıştırma sırası (check_ad listesi).
    results:
        Çalıştırılmış CheckResult listesi.
    """

    def __init__(self) -> None:
        self.registry: Dict[str, Any] = {}
        self.order: List[str] = []
        self.results: List[CheckResult] = []

    # ------------------------------------------------------------------ #
    # Kayıt
    # ------------------------------------------------------------------ #
    def register(self, check_id: str, func: Any, position: Optional[int] = None) -> None:
        """Bir kontrolü kaydeder.

        ``position`` verilmişse o sıraya eklenir, yoksa sona eklenir.
        Aynı ``check_id`` tekrar kayıt edilirse önceki kayıt değiştirilir
        (sırası korunur).
        """
        if callable(func) is False:
            raise TypeError(f"'{check_id}' için kayıt edilen nesne çağrılabilir değil.")
        self.registry[check_id] = func
        if position is None:
            if check_id not in self.order:
                self.order.append(check_id)
        else:
            position = max(0, min(position, len(self.order)))
            if check_id in self.order:
                self.order.remove(check_id)
            self.order.insert(position, check_id)

    def unregister(self, check_id: str) -> bool:
        """Kayıtlı bir kontrolü siler. Başarılıysa True döner."""
        if check_id not in self.registry:
            return False
        del self.registry[check_id]
        if check_id in self.order:
            self.order.remove(check_id)
        return True

    # ------------------------------------------------------------------ #
    # Çalıştırma
    # ------------------------------------------------------------------ #
    def run(self, check_id: str, *args: Any, **kwargs: Any) -> CheckResult:
        """Tek bir kontrolü çalıştırır."""

        func = self.registry.get(check_id)
        if func is None:
            na_check = Check(
                check=check_id,
                status=CHECK_STATUS_NA,
                evidence={"error": "not_registered"},
                message_tr=f"Kontrol '{check_id}' kayıtlı değil, atlandı.",
                remedy_tr="Lütfen kontrolü CheckRunner'a kaydedin.",
                weight=0,
            )
            result = CheckResult(check=na_check, skipped=True, skip_reason="not_registered")
            self.results.append(result)
            return result

        try:
            check = func(*args, **kwargs)
            if not isinstance(check, Check):
                raise TypeError(
                    f"Kontrol fonksiyonu '{check_id}' Check nesnesi dönmedi, "
                    f"gelen tür: {type(check).__name__}"
                )
            result = CheckResult(check=check)
        except Exception as exc:  # noqa: BLE001 — deterministic isolation
            na_check = Check(
                check=check_id,
                status=CHECK_STATUS_NA,
                evidence={"error": type(exc).__name__, "message": str(exc)},
                message_tr=(
                    f"Kontrol '{check_id}' çalıştırılırken hata oluştu, "
                    "sonuç değerlendirilemedi."
                ),
                remedy_tr="Girdi verisini kontrol edin veya geliştiriciye bildirin.",
                weight=0,
            )
            result = CheckResult(
                check=na_check,
                skipped=False,
                error=f"{type(exc).__name__}: {exc}",
            )
        self.results.append(result)
        return result

    def run_all(self, *args: Any, **kwargs: Any) -> List[CheckResult]:
        """Kayıtlı bütün kontrolleri sırayla çalıştırır."""

        self.results = []
        for check_id in self.order:
            self.run(check_id, *args, **kwargs)
        return self.results

    # ------------------------------------------------------------------ #
    # Özet
    # ------------------------------------------------------------------ #
    def summary(self) -> Dict[str, Any]:
        """Çalıştırılmış kontrollerin özetini döner (UI için)."""

        total = len(self.results)
        counts = {s: 0 for s in VALID_STATUSES}
        skipped = 0
        errors = 0
        for r in self.results:
            counts[r.check.status] = counts.get(r.check.status, 0) + 1
            if r.skipped:
                skipped += 1
            if r.error:
                errors += 1

        return {
            "total": total,
            "pass": counts[CHECK_STATUS_PASS],
            "warn": counts[CHECK_STATUS_WARN],
            "fail": counts[CHECK_STATUS_FAIL],
            "na": counts[CHECK_STATUS_NA],
            "skipped": skipped,
            "errors": errors,
            "checks": [
                {
                    "check": r.check.check,
                    "status": r.check.status,
                    "weight": r.check.weight,
                    "message_tr": r.check.message_tr,
                    "skipped": r.skipped,
                    "skip_reason": r.skip_reason,
                    "error": r.error,
                }
                for r in self.results
            ],
        }

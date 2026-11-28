"""Ölçüt — Veri Katmanı: Analiz Öncesi Doğrulama Modülü

Seçilen kolonların tipi ile uyumluluk kontrolleri,
yeterli gözlem sayısı kontrolleri, sabit kolon ve aşırı eksik veri uyarıları.

Çıktı: `list[Check]` — `status`, `message_tr`, `remedy_tr` alanlarıyla
AnalysisResult.checks şemasına uygun.
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd

from .types import Column, Dataset


# ------------------------------------------------------------
# Check verisi için veri yapısı
# ------------------------------------------------------------


@dataclass
class Check:
    """Tek bir doğrulama kontrolünün sonucu."""
    status: str  # "pass", "warning", "error"
    message_tr: str  # Kullanıcıya Türkçe mesaj
    remedy_tr: str  # Ne yapılması gerektiği konusunda Türkçe tavsiye

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "message_tr": self.message_tr,
            "remedy_tr": self.remedy_tr,
        }


# ------------------------------------------------------------
# Validation fonksiyonları
# ------------------------------------------------------------


def validate_dataset(dataset: Dataset) -> List[Check]:
    """Dataset üzerinden tüm doğrulama kontrollerini çalıştır.

    Returns:
        Check listesi her kontrol için status, message_tr, remedy_tr içerir.
    """
    checks: List[Check] = []

    for col in dataset.columns:
        # 1. Tip uyum kontrolü (herkolum için)
        tip_check = _validate_type_consistency(col)
        checks.append(tip_check)

        # 2. Yeterli gözlem kontrolü (en az 3 gözlem)
        sample_check = _validate_sample_size(col)
        checks.append(sample_check)

        # 3. Sabit kolon kontrolü (varyans 0)
        constant_check = _validate_constant_column(col)
        checks.append(constant_check)

        # 4. Aşırı eksik veri kontrolü (>%20)
        missing_check = _validate_high_missing_ratio(col)
        checks.append(missing_check)
    # Dataset seviyesinde ek kontroller
    dataset_check = _validate_dataset_level(dataset)
    checks.extend(dataset_check)

    return checks


def _validate_type_consistency(col: Column) -> Check:
    """Kolon tipinin, dtype tanımı ile tutarlı olduğunu kontrol et.

    Eğer dtype 'numeric' ama değerler tamamen parse edilemezse → warning.
    """
    if col.dtype == "empty":
        return Check(
            status="warning",
            message_tr=f"Kolon '{col.name}' boş. Tip kontrolü yapılamadı.",
            remedy_tr=f"Lütfen '{col.name}' sütununa veri ekleyin veya sütunu kaldırın.",
        )

    # Numeric tip için: En az %50'i parse edilebiliyorsa pass
    if col.dtype == "numeric":
        finite_vals = [v for v in col.values if v is not None and not (isinstance(v, float) and np.isnan(v))]
        if len(finite_vals) == 0:
            return Check(
                status="error",
                message_tr=f"Kolon '{col.name}' numeric tiplendirilmiş ama hiçbir değer parse edilemedi.",
                remedy_tr=f"'{col.name}' sütunundaki veriyi kontrol edin. Türkçe format (virgül ondalık) mu kullanılıyor?",
            )
        finite_ratio = len(finite_vals) / max(1, len(col.values))
        if finite_ratio < 0.5:
            return Check(
                status="warning",
                message_tr=f"Kolon '{col.name}' sayısal görünsaham olsa da, %{round((1-finite_ratio)*100, 1)} değer parse edilemiyor.",
                remedy_tr=f"Veri formatı kontrol edin. Sütun '{col.name}' için uygun format seçiniz.",
            )

    # Categorical tip için: Herhangi bir sorun yok
    if col.dtype == "categorical":
        return Check(
            status="pass",
            message_tr=f"Kolon '{col.name}' kategorik tip olarak sınıflandırıldı.",
            remedy_tr=f"Kategorik veriler için ek aksiyon gerekmiyor. Ancak değer çeşitliliği kontrol edin.",
        )

    # Boolean tip için
    if col.dtype == "boolean":
        return Check(
            status="pass",
            message_tr=f"Kolon '{col.name}' boolean tip olarak sınıflandırıldı.",
            remedy_tr=f"Boolean veriler için uygun SPC analizi yöntemleri kullanın.",
        )

    # Datetime tip için
    if col.dtype == "datetime":
        return Check(
            status="pass",
            message_tr=f"Kolon '{col.name}' datetime tip olarak sınıflandırıldı.",
            remedy_tr=f"Zaman serisi analizi için tarih formatı tutarlı olmalı.",
        )

    # Bilinmeyen tip
    return Check(
        status="warning",
        message_tr=f"Kolon '{col.name}' bilinmeyen tip ({col.dtype}) içeriyor.",
        remedy_tr=f"Kolon tipi tekrar kontor edin: {col.dtype}",
    )


def _validate_sample_size(col: Column) -> Check:
    """Yeterli gözlem sayısına kontrolü.

    SPC için genellikle en az 3-5 gözlem gerekir.
    """
    n = len(col.values)
    if n < 3:
        return Check(
            status="warning",
            message_tr=f"Kolon '{col.name}' için gözlem sayısı {n}, SPC analizi için yetersiz.",
            remedy_tr=f"Lütfen '{col.name}' sütununa daha fazla veri ekleyin (minimum 3 gözlem).",
        )
    # Numeric için minimum 5 öneriliyor
    if col.dtype == "numeric" and n < 5:
        return Check(
            status="warning",
            message_tr=f"Numeric kolon '{col.name}' için {n} gözlem, minimum önerilen 5.",
            remedy_tr=f"'{col.name}' sütununa fazla veri ekleyerek stabiliteyi artırın.",
        )
    return Check(
        status="pass",
        message_tr=f"Kolon '{col.name}' için {n} gözlem, analiz için yeterli.",
        remedy_tr=f"Devam edebilirsiniz.",
    )


def _validate_constant_column(col: Column) -> Check:
    """Sabit kolon (varyans 0) uyarısı.

    Tüm değerler aynıysa uyarı ver.
    """
    if col.unique_count <= 1 and col.dtype != "empty":
        return Check(
            status="warning",
            message_tr=f"Kolon '{col.name}' sabit değer içeriyor (unique={col.unique_count}).",
            remedy_tr=f"'{col.name}' sütununda varyans yok. Bu kolon SPC analizi için usefi olabilir. Kaldırın veya başka bir kolon kullanın.",
        )
    return Check(
        status="pass",
        message_tr=f"Kolon '{col.name}' değişken değerler içeriyor.",
        remedy_tr=f"Devam edebilirsiniz.",
    )


def _validate_high_missing_ratio(col: Column) -> Check:
    """Aşırı eksik veri uyarısı (>%20).

    Eksik veri oranı %20'den çoksa uyarı.
    """
    if col.missing_count == 0:
        return Check(
            status="pass",
            message_tr=f"Kolon '{col.name}' içinde eksik veri yok.",
            remedy_tr=f"Devam edebilirsiniz.",
        )

    missing_pct = col.missing_pct
    if missing_pct > 20:
        return Check(
            status="error",
            message_tr=f"Kolon '{col.name}' içinde eksik veri oranı %{round(missing_pct, 1)} > %20.",
            remedy_tr=f"'{col.name}' sütunundaki eksik veriyi doldurun veya sütunu veri setinden kaldırın. "
                      f"%{round(100 - missing_pct, 1)} verisi kullanılabilir.")
    return Check(
        status="warning",
        message_tr=f"Kolon '{col.name}' içinde %{round(missing_pct, 1)} eksik veri var (şikayı %20'nin altında).",
        remedy_tr=f"Eksik verileri doldurun veya ilgili kayıtları dışarı çıkarın. "
                  f"Dolu değer için ortalama/medyan kullanılabilir.",
    )


def _validate_dataset_level(dataset: Dataset) -> List[Check]:
    """Dataset seviyesinde ek kontroller."""

    checks: List[Check] = []

    # Toplam eksik oran
    total_cells = max(1, dataset.row_count * len(dataset.columns))
    total_missing = sum(c.missing_count for c in dataset.columns)
    overall_missing_pct = round(total_missing / total_cells * 100, 2)

    if overall_missing_pct > 30:
        checks.append(
            Check(
                status="error",
                message_tr=f"Veri setinde toplam %{overall_missing_pct} veri eksik.",
                remedy_tr=f"Lütfen eksik verileri doldurun veya afetli kayıtları kaldırın. "
                          f"Toplam {total_cells} hüften %30'u fazla boş.")
        )
    elif overall_missing_pct > 10:
        checks.append(
            Check(
                status="warning",
                message_tr=f"Veri setinde toplam %{overall_missing_pct} veri eksik.",
                remedy_tr=f"Eksik verileri doldurmayı düşünün. Kullanılabilir veri %{round(100 - overall_missing_pct, 1)}%.")
        )

    # Toplam sütun sayısı
    if len(dataset.columns) < 2:
        checks.append(
            Check(
                status="warning",
                message_tr=f"Veri setinde sadece {len(dataset.columns)} sütun. Minimum 2 sütun öneriliyor.",
                remedy_tr=f"Analiz için en az 2 sütunlu veri yükleyin.")
        )

    return checks
"""Ölçüt — Ölçüm Sistemleri Analizi (MSA) paketi.

Dışa açık fonksiyonlar:
- ``gage_rr`` — Çapraz (Crossed) Gage R&R: ANOVA ve Xbar-R yöntemleri (AIAG MSA 4.baskı).

Her fonksiyon ``AnalysisResult`` sözlüğü döndürür: ``scalars``/``tables``/``graphs``
+ ``checks``/``report_card``/``narrative``.
"""

from .gage_rr import gage_rr  # noqa: F401

__all__ = ["gage_rr"]
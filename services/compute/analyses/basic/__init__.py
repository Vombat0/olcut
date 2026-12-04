"""Ölçüt — Temel istatistik analiz paketi (docs/spec/basic/*).

Dışa açık fonksiyonlar:
- ``descriptive_stats`` — tanımlayıcı özet + histogram/boxplot/Q-Q (01)
- ``normality_test``    — AD/SW/RJ normallik bataryası (02)
- ``two_sample_t``      — Welch/pooled iki örneklem t testi (04)
- ``one_way_anova``     — tek yönlü ANOVA + Tukey HSD / Games-Howell (07)
- ``regression_analysis`` — tek/çoklu OLS regresyonu + artık tanıları

Hepsi AnalysisResult sözlüğü döndürür: ``scalars``/``tables``/``graphs``
+ ``checks``/``report_card``/``narrative`` (pipeline.attach_checks deseni).
"""

from .anova import one_way_anova  # noqa: F401
from .descriptive import descriptive_stats  # noqa: F401
from .normality import normality_test  # noqa: F401
from .regression import regression_analysis  # noqa: F401
from .ttest import two_sample_t  # noqa: F401

__all__ = ["descriptive_stats", "normality_test", "two_sample_t", "one_way_anova", "regression_analysis"]

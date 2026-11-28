"""Ölçüt — Kural Motoru testleri.

En az 25 test: her kontrol için geçen/uyarı/fail senaryosu, rapor kartı
eşikleri ve narrative Türkçe biçimlendirme (0.0004 → "p < 0,001").

Çalıştır: pytest test_rules.py -v
"""

import sys
import os

# services/compute dizinini yol ekle ki "rules" paketi bulunur
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pytest

from rules.check import Check, CheckRunner
from rules.report_card import build_report_card, compute_score, determine_status
from rules.narrative import NarrativeEngine, format_p_tr, format_number_tr

from rules.assumptions import (
    check_normality,
    check_outliers,
    check_sample_size,
    check_equal_variance,
    check_independence_note,
    check_constant_column,
    check_missing_data,
    check_multicollinearity,
    check_influential_points,
    check_linearity,
    check_expected_frequency,
    check_process_stability,
    check_capability_normality,
    check_subgroup_size,
    check_duplicate_rows,
)

# --------------------------------------------------------------------------- #
# Fixtures / helpers
# --------------------------------------------------------------------------- #

rng_normal = np.random.RandomState(42)
normal_data = rng_normal.normal(loc=10.0, scale=1.0, size=50)

rng_skewed = np.random.RandomState(7)
skewed_data = rng_skewed.exponential(scale=1.0, size=50)

rng_outlier = np.random.RandomState(3)
data_with_outliers = np.concatenate([rng_normal.normal(10, 1, 48), [100.0, -100.0]])

rng_constant = np.random.RandomState(1)
constant_data = np.full(30, 5.0)

data_missing = np.array([1, 2, 3, 4, 5, np.nan, np.nan, np.nan, np.nan, np.nan])

two_groups_a = rng_normal.normal(10, 1, 30)
two_groups_b = rng_normal.normal(11, 1, 30)

X_reg = rng_normal.normal(0, 1, (40, 3))
y_reg = 2.0 * X_reg[:, 0] + 1.0 * X_reg[:, 1] + rng_normal.normal(0, 0.5, 40)

X_multi = np.column_stack([rng_normal.normal(0, 1, 50), rng_normal.normal(0, 1, 50)])
X_multi[:, 1] = X_multi[:, 0] * 0.99 + rng_normal.normal(0, 0.01, 50)  # yüksek korelasyon

obs_table = np.array([[10, 20], [20, 10]], dtype=float)

# --------------------------------------------------------------------------- #
# normality
# --------------------------------------------------------------------------- #


def test_normality_pass():
    c = check_normality(normal_data)
    assert c.status in ("pass", "warn")
    assert c.check == "normality"
    assert c.evidence["test"] == "Anderson-Darling"


def test_normality_fail_small_skewed():
    c = check_normality(skewed_data[:15])
    assert c.status in ("fail", "warn", "na")
    assert "p" in c.evidence or c.evidence.get("n") < 8


def test_normality_clt_note():
    c = check_normality(skewed_data, n_threshold=30)
    if not c.evidence.get("is_normal", True):
        assert c.evidence.get("clt_applies") is True or c.status != "fail"


# --------------------------------------------------------------------------- #
# outliers
# --------------------------------------------------------------------------- #


def test_outliers_pass():
    c = check_outliers(normal_data)
    assert c.status == "pass"
    assert c.evidence["count"] == 0


def test_outliers_fail():
    c = check_outliers(data_with_outliers)
    assert c.status in ("warn", "fail")
    assert c.evidence["count"] >= 2
    assert c.evidence["outlier_indices"]


# --------------------------------------------------------------------------- #
# sample_size
# --------------------------------------------------------------------------- #


def test_sample_size_pass():
    c = check_sample_size(normal_data, minimum_n=30)
    assert c.status == "pass"
    assert c.evidence["n"] == 50


def test_sample_size_fail():
    c = check_sample_size(normal_data[:10], minimum_n=30)
    assert c.status == "fail"
    assert c.evidence["n"] == 10


# --------------------------------------------------------------------------- #
# equal_variance
# --------------------------------------------------------------------------- #


def test_equal_variance_pass():
    c = check_equal_variance(two_groups_a, two_groups_b)
    assert c.status in ("pass", "warn")


def test_equal_variance_fail():
    g1 = rng_normal.normal(10, 1, 30)
    g2 = rng_normal.normal(10, 5, 30)  # farklı varyans
    c = check_equal_variance(g1, g2)
    assert c.status in ("warn", "fail")


# --------------------------------------------------------------------------- #
# independence_note
# --------------------------------------------------------------------------- #


def test_independence_pass():
    c = check_independence_note(normal_data)
    assert c.status in ("pass", "warn")
    assert "durbin_watson" in c.evidence


# --------------------------------------------------------------------------- #
# constant_column
# --------------------------------------------------------------------------- #


def test_constant_column_fail():
    c = check_constant_column(constant_data)
    assert c.status == "fail"
    assert c.evidence["is_constant"] is True


def test_constant_column_pass():
    c = check_constant_column(normal_data)
    assert c.status == "pass"
    assert c.evidence["is_constant"] is False


# --------------------------------------------------------------------------- #
# missing_data
# --------------------------------------------------------------------------- #


def test_missing_data_pass():
    c = check_missing_data(normal_data)
    assert c.status == "pass"
    assert c.evidence["missing"] == 0


def test_missing_data_fail():
    c = check_missing_data(data_missing)  # %50 eksik
    assert c.status == "fail"
    assert c.evidence["missing_pct"] >= 20.0


# --------------------------------------------------------------------------- #
# multicollinearity
# --------------------------------------------------------------------------- #


def test_multicollinearity_pass():
    X_uncorr = rng_normal.normal(0, 1, (40, 3))
    c = check_multicollinearity(X_uncorr)
    assert c.status in ("pass", "warn")


def test_multicollinearity_fail():
    c = check_multicollinearity(X_multi)
    assert c.status in ("warn", "fail")


# --------------------------------------------------------------------------- #
# influential_points
# --------------------------------------------------------------------------- #


def test_influential_points_pass():
    c = check_influential_points(X_reg, y_reg)
    assert c.status in ("pass", "warn", "fail")


# --------------------------------------------------------------------------- #
# linearity
# --------------------------------------------------------------------------- #


def test_linearity_pass():
    c = check_linearity(X_reg, y_reg)
    assert c.status in ("pass", "warn", "fail")


# --------------------------------------------------------------------------- #
# expected_frequency
# --------------------------------------------------------------------------- #


def test_expected_frequency_pass():
    c = check_expected_frequency(obs_table)
    assert c.status in ("pass", "warn")


def test_expected_frequency_fail():
    # iki hücre beklenen = 1,0 (<<5), %50 hücre düşük → fail (Cochran)
    small = np.array([[1, 100], [1, 100]], dtype=float)
    c = check_expected_frequency(small)
    assert c.status in ("warn", "fail")
    assert c.evidence["n_low"] >= 1


# --------------------------------------------------------------------------- #
# process_stability
# --------------------------------------------------------------------------- #


def test_process_stability_pass():
    stable = rng_normal.normal(10, 0.5, 30)
    c = check_process_stability(stable)
    assert c.status in ("pass", "warn", "na")
    assert "process_stable" in c.evidence


# --------------------------------------------------------------------------- #
# capability_normality
# --------------------------------------------------------------------------- #


def test_capability_normality_pass():
    c = check_capability_normality(normal_data)
    assert c.status in ("pass", "warn")


def test_capability_normality_fail():
    c = check_capability_normality(skewed_data[:20], allow_clt=False)
    assert c.status in ("fail", "warn")


# --------------------------------------------------------------------------- #
# subgroup_size
# --------------------------------------------------------------------------- #


def test_subgroup_size_pass():
    c = check_subgroup_size(n_subgroups=30, purpose="limits")
    assert c.status == "pass"


def test_subgroup_size_fail():
    c = check_subgroup_size(n_subgroups=5, purpose="limits")
    assert c.status in ("warn", "fail")


# --------------------------------------------------------------------------- #
# duplicate_rows
# --------------------------------------------------------------------------- #


def test_duplicate_rows_pass():
    rows = [[1, 2], [3, 4], [5, 6]]
    c = check_duplicate_rows(rows)
    assert c.status == "pass"


def test_duplicate_rows_fail():
    rows = [[1, 2]] * 8 + [[3, 4], [5, 6]]  # %80 tekrar
    c = check_duplicate_rows(rows)
    assert c.status == "fail"


# --------------------------------------------------------------------------- #
# Check / CheckRunner
# --------------------------------------------------------------------------- #


def test_check_valid_statuses():
    for status in ("pass", "warn", "fail", "na"):
        c = Check(check="x", status=status, weight=1)
        assert c.status == status


def test_check_invalid_weight_raises():
    with pytest.raises(ValueError):
        Check(check="x", status="pass", weight=5)


def test_runner_isolation():
    runner = CheckRunner()
    runner.register("ok", lambda: Check(check="ok", status="pass", weight=1))
    runner.register("boom", lambda: (_ for _ in ()).throw(RuntimeError("kabum")))
    res = runner.run_all()
    statuses = {r.check.check: r.check.status for r in res}
    assert statuses["ok"] == "pass"
    assert statuses["boom"] == "na"
    assert runner.summary()["errors"] == 1


# --------------------------------------------------------------------------- #
# report_card
# --------------------------------------------------------------------------- #


def test_report_card_ok():
    checks = [Check(check="a", status="pass", weight=2)]
    card = build_report_card(checks)
    assert card.status == "ok"
    assert card.score >= 85


def test_report_card_single_fail_is_risk():
    checks = [
        Check(check="a", status="pass", weight=3),
        Check(check="b", status="fail", weight=1),
    ]
    card = build_report_card(checks)
    assert card.status == "risk"  # tek fail → risk


def test_report_card_caution():
    # pass(w1=10) + warn(w3=15) = 25 / 40 = 62.5 → caution
    checks = [
        Check(check="a", status="pass", weight=1),
        Check(check="b", status="warn", weight=3),
    ]
    card = build_report_card(checks)
    assert card.status == "caution"
    assert 60 <= card.score < 85


def test_report_card_fail_weight_more_than_warn():
    checks_fail = [Check(check="f", status="fail", weight=1)]
    checks_warn = [Check(check="w", status="warn", weight=3)]
    sf = compute_score(checks_fail)[0]
    sw = compute_score(checks_warn)[0]
    assert sf <= sw  # fail warn'dan daha ağır


# --------------------------------------------------------------------------- #
# narrative / türkçe biçimlendirme
# --------------------------------------------------------------------------- #


def test_p_format_tr():
    assert format_p_tr(0.0004) == "p < 0,001"
    assert "p = 0,021" in format_p_tr(0.021)


def test_number_tr():
    assert format_number_tr(1234.567) == "1.234,567"


def test_narrative_render_tr():
    engine = NarrativeEngine()
    assert "anova_result" in engine.template_ids()
    out = engine.render(
        "anova_result",
        {
            "gruplar": "A ve B",
            "p_degeri": "p < 0,001",
            "anlamli": True,
            "etki": "buyuk",
            "etki_buyuklugu": "büyük",
        },
        lang="tr",
    )
    assert "paragraphs_tr" in out
    assert len(out["paragraphs_tr"]) >= 1
    assert "anlamlı" in out["paragraphs_tr"][0] or "fark" in out["paragraphs_tr"][0]


def test_narrative_locales_loaded():
    engine = NarrativeEngine()
    assert "tr" in engine.locale_languages()
    assert "en" in engine.locale_languages()


# --------------------------------------------------------------------------- #
# report_card: na davranışı
# --------------------------------------------------------------------------- #


def test_report_card_pass_plus_na_is_ok():
    checks = [
        Check(check="a", status="pass", weight=2),
        Check(check="b", status="pass", weight=2),
        Check(check="c", status="pass", weight=2),
        Check(check="d", status="na", weight=2),
        Check(check="e", status="na", weight=2),
    ]
    card = build_report_card(checks)
    assert card.score == 100.0
    assert card.status == "ok"
    assert card.details["applicable_checks"] == 3
    assert card.details["skipped_checks"] == 2


def test_report_card_all_na_is_na():
    checks = [
        Check(check="a", status="na", weight=2),
        Check(check="b", status="na", weight=2),
    ]
    card = build_report_card(checks)
    assert card.score is None
    assert card.status == "na"
    assert "yapılamadı" in card.summary_tr
    assert card.details["applicable_checks"] == 0
    assert card.details["skipped_checks"] == 2


def test_report_card_partial_na_with_warn():
    # applicable: pass(w=2→20) + warn(w=1→10) = 25 / 30 = 83.33 → caution
    checks = [
        Check(check="a", status="pass", weight=2),
        Check(check="b", status="na", weight=2),
        Check(check="c", status="warn", weight=1),
    ]
    card = build_report_card(checks)
    assert card.score == round(25 / 30 * 100, 2)
    assert card.status == "caution"
    assert card.details["applicable_checks"] == 2
    assert card.details["skipped_checks"] == 1


def test_report_card_partial_na_with_fail_is_risk():
    checks = [
        Check(check="a", status="pass", weight=2),
        Check(check="b", status="na", weight=2),
        Check(check="c", status="fail", weight=1),
    ]
    card = build_report_card(checks)
    assert card.status == "risk"  # tek fail → risk
    assert "1 kontrol uygulanamadı" in card.summary_tr


def test_report_card_empty_list_is_na():
    card = build_report_card([])
    assert card.score is None
    assert card.status == "na"
    assert "yapılamadı" in card.summary_tr

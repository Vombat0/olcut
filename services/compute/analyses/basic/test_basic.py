"""Ölçüt — temel istatistik analizleri testleri (analyses/basic).

scipy/statsmodels bağımsız oracle'ları + elle doğrulanmış formüller
(spec 01/02/04/07 "Geliştirici Notları" eşlik testleri). Deterministik seed.

Çalıştırma: pytest analyses/basic/ -q
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest
from scipy import stats as sps
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.weightstats import CompareMeans

from analyses.basic import descriptive_stats, normality_test, one_way_anova, two_sample_t
from analyses.basic._common import status_from_p

# --------------------------------------------------------------------- #
# Deterministik veri
# --------------------------------------------------------------------- #
FIXED = [10.1, 9.8, 10.3, 10.0, 10.2, 9.9, 10.4, 10.1, 9.7, 10.5,
         10.6, 9.5, 10.8, 9.2, 10.0, 10.3, 9.9, 10.1, 10.7, 9.6]
NORMAL30 = np.random.default_rng(7).normal(loc=50.0, scale=5.0, size=30)
EXPON40 = np.random.default_rng(11).exponential(scale=3.0, size=40) + 10.0
G1 = [12.1, 11.8, 12.5, 13.0, 12.2, 11.9, 12.8, 12.4]
G2 = [13.5, 14.2, 13.1, 14.8, 13.9, 14.5, 13.7, 14.1]
G3 = [12.0, 11.5, 12.9, 12.2, 12.6, 11.8]


def _rows(res, tid):
    return next(t for t in res["tables"] if t["id"] == tid)["rows"]


def _val(res, key):
    return res["scalars"][key]["value"]


def _check(res, cid):
    return next(c for c in res["checks"] if c["check"] == cid)


def _assert_envelope(res):
    """Ortak çıktı zarfı + JSON güvenliği (allow_nan=False sözleşmesi)."""
    for key in ("scalars", "tables", "graphs", "checks", "report_card",
                "warnings", "narrative"):
        assert key in res, key
    assert res["checks"], "checks boş"
    assert res["report_card"].get("status") in {"ok", "caution", "risk", "na"}
    json.dumps(res, allow_nan=False, ensure_ascii=False)  # patlamamalı


# ===================================================================== #
# 1. descriptive
# ===================================================================== #


class TestDescriptive:
    def test_core_stats_match_numpy_ddof1(self):
        res = descriptive_stats(FIXED)
        a = np.asarray(FIXED, dtype=np.float64)
        assert _val(res, "mean") == pytest.approx(np.mean(a), abs=1e-6)
        assert _val(res, "std") == pytest.approx(np.std(a, ddof=1), abs=1e-6)
        assert _val(res, "var") == pytest.approx(np.var(a, ddof=1), abs=1e-6)
        assert _val(res, "se_mean") == pytest.approx(
            np.std(a, ddof=1) / math.sqrt(a.size), abs=1e-6)
        assert _val(res, "median") == pytest.approx(np.median(a), abs=1e-6)
        q1, q3 = np.percentile(a, [25, 75])
        assert _val(res, "q1") == pytest.approx(q1, abs=1e-6)
        assert _val(res, "q3") == pytest.approx(q3, abs=1e-6)
        assert _val(res, "iqr") == pytest.approx(q3 - q1, abs=1e-6)

    def test_shape_stats_match_scipy(self):
        res = descriptive_stats(FIXED)
        a = np.asarray(FIXED)
        assert _val(res, "skewness") == pytest.approx(
            sps.skew(a, bias=False), abs=1e-6)
        assert _val(res, "kurtosis") == pytest.approx(
            sps.kurtosis(a, bias=False, fisher=True), abs=1e-6)

    def test_mean_ci_matches_scipy_t(self):
        res = descriptive_stats(FIXED)
        a = np.asarray(FIXED)
        lo, hi = sps.t.interval(0.95, a.size - 1,
                                loc=np.mean(a),
                                scale=np.std(a, ddof=1) / math.sqrt(a.size))
        assert _val(res, "ci_mean_low") == pytest.approx(lo, abs=1e-5)
        assert _val(res, "ci_mean_high") == pytest.approx(hi, abs=1e-5)

    def test_histogram_counts_and_bins(self):
        res = descriptive_stats(FIXED)
        rows = _rows(res, "histogram")
        assert sum(r["count"] for r in rows) == len(FIXED)
        assert len(rows) >= 5
        assert rows[-1]["cum_pct"] == pytest.approx(100.0, abs=1e-6)

    def test_boxplot_whiskers_and_outliers(self):
        data = FIXED + [1000.0, -500.0]
        res = descriptive_stats(data)
        row = _rows(res, "boxplot")[0]
        assert len(row["outliers"]) >= 2
        a = np.asarray(data)
        q1, q3 = np.percentile(a, [25, 75])
        assert row["whisker_high"] <= q3 + 1.5 * (q3 - q1) + 1e-9
        assert row["whisker_low"] >= q1 - 1.5 * (q3 - q1) - 1e-9

    def test_qq_points_sorted_length(self):
        res = descriptive_stats(FIXED)
        pts = _rows(res, "qq_points")
        assert len(pts) == len(FIXED)
        samples = [p["sample"] for p in pts]
        assert samples == sorted(samples)

    def test_nan_listwise_counts(self):
        dirty = FIXED + [float("nan"), float("inf"), 3.0]
        res = descriptive_stats(dirty)
        assert _val(res, "n_raw") == len(FIXED) + 3
        assert _val(res, "n_used") == len(FIXED) + 1
        assert _val(res, "n_dropped") == 2
        assert _check(res, "missing_data")["status"] == "warn"

    def test_edge_n1(self):
        res = descriptive_stats([42.0])
        assert "std" not in res["scalars"]
        assert "se_mean" not in res["scalars"]
        assert any("n=1" in w for w in res["warnings"])
        assert _val(res, "n_used") == 1

    def test_edge_constant_column(self):
        res = descriptive_stats([7.0] * 12)
        # rules motoru tam sabit sütunu "fail" sayar (ağırlık 3 → Güven Kartı risk)
        assert _check(res, "constant_column")["status"] in {"warn", "fail"}
        assert "cv" not in res["scalars"]
        assert _val(res, "kurtosis") == pytest.approx(-2.0)  # spec §7 tanım
        assert any("Sıfır varyans" in w for w in res["warnings"])

    def test_envelope_checks_and_card(self):
        res = descriptive_stats(FIXED)
        _assert_envelope(res)
        ids = {c["check"] for c in res["checks"]}
        assert {"missing_data", "sample_size", "constant_column", "outliers",
                "skewness", "kurtosis"} <= ids
        assert any(t["id"] == "assumptions" for t in res["tables"])

    def test_skewed_data_skew_check_not_pass(self):
        skewed = np.random.default_rng(3).lognormal(size=60)
        res = descriptive_stats(skewed)
        assert _check(res, "skewness")["status"] in {"warn", "fail"}


# ===================================================================== #
# 2. normality
# ===================================================================== #


class TestNormality:
    def test_ad_star_matches_spec_formula(self):
        """Stephens A²* bağımsız yeniden yazım (02-normality §5.1).

        scipy.anderson(dist='norm') örneklem std (ddof=1) kullanır — spec §5.1
        tanımıyla birebir aynı (z_i = (x_i − x̄)/s, s = örneklem std).
        """
        x = np.sort(NORMAL30)
        n = x.size
        z = (x - x.mean()) / x.std(ddof=1)
        i = np.arange(1, n + 1)
        a2 = -n - np.sum((2 * i - 1) * (np.log(sps.norm.cdf(z))
                                        + np.log(1 - sps.norm.cdf(z[::-1])))) / n
        expected = a2 * (1 + 0.75 / n + 2.25 / n ** 2)
        res = normality_test(NORMAL30)
        assert _val(res, "ad_statistic") == pytest.approx(expected, abs=1e-6)

    def test_ad_p_direction_matches_statsmodels(self):
        from statsmodels.stats.diagnostic import normal_ad
        for data in (NORMAL30, EXPON40):
            _, p_ms = normal_ad(data)
            res = normality_test(data)
            p_ours = _val(res, "ad_p")
            assert (p_ours >= 0.05) == (p_ms >= 0.05) or \
                   (p_ours < 0.01) == (p_ms < 0.01), (p_ours, p_ms)

    def test_sw_matches_scipy(self):
        res = normality_test(NORMAL30)
        w, p = sps.shapiro(NORMAL30)
        assert _val(res, "sw_statistic") == pytest.approx(w, abs=1e-6)
        assert _val(res, "sw_p") == pytest.approx(p, abs=1e-6)

    def test_rj_statistic_matches_manual_correlation(self):
        res = normality_test(NORMAL30)
        x = np.sort(NORMAL30)
        n = x.size
        m = sps.norm.ppf((np.arange(1, n + 1) - 0.375) / (n + 0.25))
        r = np.corrcoef(x, m)[0, 1]
        assert _val(res, "rj_statistic") == pytest.approx(r, abs=1e-6)
        assert 0.0 <= _val(res, "rj_p") <= 1.0

    def test_normal_data_passes(self):
        res = normality_test(NORMAL30)
        assert res["scalars"]["overall_status"]["value"] == "pass"
        assert _val(res, "ad_p") >= 0.05

    def test_exponential_data_fails(self):
        res = normality_test(EXPON40)
        assert res["scalars"]["overall_status"]["value"] == "fail"
        assert _val(res, "ad_p") < 0.01
        assert _check(res, "CTRL-NORM")["status"] == "fail"

    def test_small_n_is_na_with_explanation(self):
        res = normality_test([1.0, 2.2, 2.8, 3.1, 4.0, 3.6])
        assert res["scalars"]["overall_status"]["value"] == "na"
        assert _check(res, "CTRL-NORM")["status"] == "na"
        assert any("< 8" in w for w in res["warnings"])

    def test_status_from_p_canonical_thresholds(self):
        assert status_from_p(0.60) == "pass"
        assert status_from_p(0.05) == "pass"
        assert status_from_p(0.03) == "warn"
        assert status_from_p(0.01) == "warn"
        assert status_from_p(0.005) == "fail"
        assert status_from_p(None) == "na"

    def test_constant_data_fails_with_warning(self):
        res = normality_test([5.0] * 10)
        assert res["scalars"]["overall_status"]["value"] == "fail"
        assert any("Sıfır varyans" in w for w in res["warnings"])
        assert all(t["status"] == "fail"
                   for t in _rows(res, "normality_tests"))

    def test_n_lt_3_raises(self):
        with pytest.raises(ValueError):
            normality_test([1.0, 2.0])

    def test_envelope_and_qq_graph(self):
        res = normality_test(FIXED)
        _assert_envelope(res)
        assert any(g["id"] == "qq_plot" and g["type"] == "qq_plot"
                   for g in res["graphs"])
        ids = {c["check"] for c in res["checks"]}
        assert {"CTRL-MISSING", "CTRL-MIN-N", "CTRL-NORM",
                "CTRL-NORM-CONSISTENCY"} <= ids

    def test_method_selection(self):
        res = normality_test(NORMAL30, method="shapiro_wilk")
        assert res["scalars"]["primary_method"]["value"] == "shapiro_wilk"
        with pytest.raises(ValueError):
            normality_test(NORMAL30, method="kolmogorov")


# ===================================================================== #
# 3. two_sample_t
# ===================================================================== #


class TestTwoSampleT:
    def test_welch_matches_scipy(self):
        res = two_sample_t(G1, G2)
        t_ref, p_ref = sps.ttest_ind(G1, G2, equal_var=False)
        assert _val(res, "statistic") == pytest.approx(t_ref, abs=1e-6)
        assert _val(res, "p") == pytest.approx(p_ref, abs=1e-6)

    def test_welch_df_matches_statsmodels_satterthwaite(self):
        res = two_sample_t(G1, G2)
        _, _, df_ref = CompareMeans.from_data(np.array(G1), np.array(G2)) \
            .ttest_ind(usevar="unequal")
        assert _val(res, "df") == pytest.approx(df_ref, abs=1e-5)

    def test_pooled_matches_scipy_and_df(self):
        res = two_sample_t(G1, G2, equal_var=True)
        t_ref, p_ref = sps.ttest_ind(G1, G2, equal_var=True)
        assert _val(res, "statistic") == pytest.approx(t_ref, abs=1e-6)
        assert _val(res, "p") == pytest.approx(p_ref, abs=1e-6)
        assert _val(res, "df") == len(G1) + len(G2) - 2
        assert res["scalars"]["equal_var_used"]["value"] == "pooled"

    def test_default_is_welch(self):
        assert two_sample_t(G1, G2)["scalars"]["equal_var_used"]["value"] == "welch"

    def test_cohen_d_uses_pooled_sd(self):
        res = two_sample_t(G1, G2)
        a, b = np.asarray(G1), np.asarray(G2)
        sp = math.sqrt(((a.size - 1) * np.var(a, ddof=1)
                        + (b.size - 1) * np.var(b, ddof=1))
                       / (a.size + b.size - 2))
        expected_d = (a.mean() - b.mean()) / sp
        assert _val(res, "effect_size") == pytest.approx(expected_d, abs=1e-6)
        assert res["scalars"]["effect_size_method"]["value"] == "pooled_sd"

    def test_hedges_g_small_sample_correction(self):
        res = two_sample_t(G1, G2)
        d = _val(res, "effect_size")
        df_p = len(G1) + len(G2) - 2
        expected = d * (1.0 - 3.0 / (4.0 * df_p - 1.0))
        assert _val(res, "hedges_g") == pytest.approx(expected, abs=1e-6)

    def test_one_sided_alternatives_match_scipy(self):
        for alt in ("less", "greater"):
            res = two_sample_t(G1, G2, alternative=alt)
            p_ref = sps.ttest_ind(G1, G2, equal_var=False, alternative=alt).pvalue
            assert _val(res, "p") == pytest.approx(p_ref, abs=1e-6), alt

    def test_levene_matches_scipy_median(self):
        res = two_sample_t(G1, G2)
        w_ref, p_ref = sps.levene(G1, G2, center="median")
        assert _val(res, "levene_statistic") == pytest.approx(w_ref, abs=1e-6)
        assert _val(res, "levene_p") == pytest.approx(p_ref, abs=1e-6)

    def test_difference_ci_manual(self):
        res = two_sample_t(G1, G2)
        diff, se, df = (_val(res, "mean_diff"), _val(res, "se_diff"),
                        _val(res, "df"))
        tc = sps.t.isf(0.025, df)
        assert _val(res, "ci_low") == pytest.approx(diff - tc * se, abs=1e-5)
        assert _val(res, "ci_high") == pytest.approx(diff + tc * se, abs=1e-5)

    def test_min_n_violation_raises(self):
        with pytest.raises(ValueError, match="en az 2"):
            two_sample_t([1.0], G2)

    def test_nan_listwise_and_missing_check(self):
        res = two_sample_t(G1 + [float("nan")], G2)
        assert _val(res, "n1") == len(G1)
        assert _val(res, "n_dropped") == 1
        assert _check(res, "CTRL-MISSING")["status"] == "warn"

    def test_check_ids_and_card(self):
        res = two_sample_t(G1, G2)
        _assert_envelope(res)
        ids = {c["check"] for c in res["checks"]}
        assert {"CTRL-MISSING", "CTRL-MIN-N", "CTRL-NORM", "CTRL-EQ-VAR",
                "CTRL-OUTLIER"} <= ids

    def test_var_ratio_rule_flags_unequal_variance(self):
        rng = np.random.default_rng(5)
        a = rng.normal(0, 1, 12)
        b = rng.normal(5, 4.5, 12)  # varyans oranı ~20
        res = two_sample_t(a, b)
        assert _check(res, "CTRL-EQ-VAR")["status"] in {"warn", "fail"}
        assert _val(res, "var_ratio") > 10.0

    def test_both_constant_groups_handled(self):
        res = two_sample_t([1.0] * 5, [1.0] * 5)
        assert _val(res, "p") == 1.0
        assert any("Sıfır varyans" in w for w in res["warnings"])
        _assert_envelope(res)

    def test_auto_mode_reports_choice(self):
        res = two_sample_t(G1, G2, equal_var="auto")
        assert res["scalars"]["equal_var_used"]["value"] in {"welch", "pooled"}
        assert any("Auto mod" in w for w in res["warnings"])


# ===================================================================== #
# 4. one_way_anova
# ===================================================================== #


class TestOneWayAnova:
    GROUPS = {"A": G1, "B": G2, "C": G3}

    def test_f_p_match_scipy_f_oneway(self):
        res = one_way_anova(self.GROUPS)
        f_ref, p_ref = sps.f_oneway(G1, G2, G3)
        assert _val(res, "statistic") == pytest.approx(f_ref, abs=1e-6)
        assert _val(res, "p") == pytest.approx(p_ref, abs=1e-6)
        n = len(G1) + len(G2) + len(G3)
        assert _val(res, "df1") == 2
        assert _val(res, "df2") == n - 3

    def test_ss_decomposition(self):
        res = one_way_anova(self.GROUPS)
        ssb, ssw, sst = (_val(res, "ss_between"), _val(res, "ss_within"),
                         _val(res, "ss_total"))
        assert sst == pytest.approx(ssb + ssw, abs=1e-9)
        allv = np.array(G1 + G2 + G3)
        grand = allv.mean()
        ssb_manual = (len(G1) * (np.mean(G1) - grand) ** 2
                      + len(G2) * (np.mean(G2) - grand) ** 2
                      + len(G3) * (np.mean(G3) - grand) ** 2)
        assert ssb == pytest.approx(ssb_manual, abs=1e-6)

    def test_eta_squared_equals_ssb_over_sst(self):
        res = one_way_anova(self.GROUPS)
        eta = _val(res, "eta_squared")
        assert eta == pytest.approx(_val(res, "ss_between") / _val(res, "ss_total"),
                                    abs=1e-6)
        assert 0.0 <= eta <= 1.0

    def test_omega_squared_formula(self):
        res = one_way_anova(self.GROUPS)
        ssb, dfb = _val(res, "ss_between"), _val(res, "df1")
        msw, sst = _val(res, "ms_within"), _val(res, "ss_total")
        expected = (ssb - dfb * msw) / (sst + msw)
        assert _val(res, "omega_squared") == pytest.approx(expected, abs=1e-6)

    def test_tukey_matches_statsmodels(self):
        res = one_way_anova(self.GROUPS, posthoc="tukey")
        rows = _rows(res, "tukey_hsd")
        assert len(rows) == 3  # k(k-1)/2, k=3
        tk = pairwise_tukeyhsd(np.array(G1 + G2 + G3),
                               ["A"] * len(G1) + ["B"] * len(G2) + ["C"] * len(G3),
                               alpha=0.05)
        assert rows[0]["fark_ort"] == pytest.approx(tk.meandiffs[0], abs=1e-4)
        assert [r["p_adj"] for r in rows] == pytest.approx(
            [round(float(p), 6) for p in tk.pvalues], abs=1e-5)

    def test_games_howell_table_and_q_formula(self):
        res = one_way_anova(self.GROUPS, posthoc="games_howell")
        rows = _rows(res, "games_howell")
        assert len(rows) == 3
        a, b = np.asarray(G1), np.asarray(G2)
        se = math.sqrt(np.var(a, ddof=1) / a.size + np.var(b, ddof=1) / b.size)
        q_expected = abs(a.mean() - b.mean()) / se
        first = next(r for r in rows if r["grup1"] == "A" and r["grup2"] == "B")
        assert first["q"] == pytest.approx(q_expected, abs=1e-5)
        assert all(0.0 <= r["p_adj"] <= 1.0 for r in rows)

    def test_welch_anova_reported(self):
        res = one_way_anova(self.GROUPS)
        assert "welch_statistic" in res["scalars"]
        assert "welch_p" in res["scalars"]

    def test_all_equal_values_not_significant(self):
        res = one_way_anova({"A": [4.0] * 5, "B": [4.0] * 5, "C": [4.0] * 5})
        assert _val(res, "statistic") == pytest.approx(0.0)
        assert _val(res, "p") == pytest.approx(1.0)
        assert _val(res, "omega_squared") == pytest.approx(0.0, abs=1e-9)

    def test_min_n_and_k_errors(self):
        with pytest.raises(ValueError):
            one_way_anova({"A": [1.0, 2.0], "B": [3.0]})  # n_B < 2
        with pytest.raises(ValueError):
            one_way_anova({"A": [1.0, 2.0]})  # k < 2

    def test_nan_dropped_and_counts(self):
        res = one_way_anova({"A": G1 + [float("nan")], "B": G2, "C": G3})
        assert _val(res, "n_dropped") == 1
        assert _val(res, "n_used") == len(G1) + len(G2) + len(G3)

    def test_check_ids_card_and_graph(self):
        res = one_way_anova(self.GROUPS)
        _assert_envelope(res)
        ids = {c["check"] for c in res["checks"]}
        assert {"CTRL-MISSING", "CTRL-MIN-N", "CTRL-NORM", "CTRL-EQ-VAR",
                "CTRL-OUTLIER"} <= ids
        gp = next(g for g in res["graphs"] if g["id"] == "group_boxplots")
        assert len(gp["spec"]["groups"]) == 3
        assert all("ci_low" in g and "mean" in g for g in gp["spec"]["groups"])

    def test_two_groups_equivalent_to_pooled_t(self):
        """k=2: F = t_pooled² (klasik ilişki)."""
        res = one_way_anova({"A": G1, "B": G2})
        t_ref, _ = sps.ttest_ind(G1, G2, equal_var=True)
        assert _val(res, "statistic") == pytest.approx(t_ref ** 2, rel=1e-6)

"""Ölçüt — Analiz orkestrasyon katmanı (pipeline) testleri.

Kapsam:
- ``run_with_checks``: checks + report_card dolu dönüyor, geriye dönük uyum
- Hata izolasyonu: bir kontrol çökerse ``na``, analiz devam eder
- Capability / kontrol kartları / kalite panosu entegrasyonu
- Kontrol listesinin analiz tipine göre doğru seçilmesi
- Kararlı süreç → ``ok``; Nelson ihlali → ``caution``/``risk``

Çalıştırma: pytest analyses/test_pipeline.py -v
"""

from __future__ import annotations

import json
import os
import sys

# services/compute dizinini yol ekle ki "rules" ve "analyses" paketleri bulunur
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pytest

from analyses import pipeline
from analyses.pipeline import (
    ALL_CHECKS,
    CAPABILITY_CHECKS,
    CHART_CHECKS,
    CHECKS_BY_ANALYSIS,
    attach_checks,
    resolve_checks_spec,
    run_checks,
    run_with_checks,
)
from analyses.spc import (
    c_chart,
    capability_analysis,
    imr_chart,
    np_chart,
    p_chart,
    quality_dashboard,
    run_chart,
    u_chart,
    xbar_r_chart,
    xbar_s_chart,
)

VALID_CARD_STATUSES = ("ok", "caution", "risk", "na")
CONTRACT_CARD_STATUSES = ("ok", "caution", "risk")  # AnalysisResult.json enum'u
VALID_CHECK_STATUSES = ("pass", "warn", "fail", "na")


def _stable_values(n: int = 125, seed: int = 52) -> np.ndarray:
    """Kararlı, normal dağılımlı seri (Nelson ihlali yok, sabit seed).

    Seed 52: 30 ve 200 gözlemde kritik ihlal 0, report_card 'ok' üretir.
    """
    return np.random.default_rng(seed).normal(10.0, 1.0, n)


def _spike_values(n: int = 30, seed: int = 3) -> np.ndarray:
    """Kritik Nelson ihlali içeren seri (Kural 1: limit dışı tek nokta)."""
    arr = np.random.default_rng(seed).normal(10.0, 1.0, n)
    arr[15] = 25.0
    return arr


def _by_id(checks):
    return {c["check"]: c for c in checks}


# ================================================================= #
# 1. run_with_checks — orkestrasyon sözleşmesi
# ================================================================= #


class TestRunWithChecks:
    def test_returns_checks_and_report_card(self):
        """run_with_checks: checks anlamlı liste, report_card dolu sözlük."""
        r = run_with_checks(
            capability_analysis,
            _stable_values(),
            checks_spec="capability_analysis",
            context={"usl": 13.0, "lsl": 7.0},
        )
        assert isinstance(r["checks"], list) and len(r["checks"]) == 5
        for c in r["checks"]:
            assert c["check"] in CAPABILITY_CHECKS
            assert c["status"] in VALID_CHECK_STATUSES
            assert isinstance(c["message_tr"], str) and c["message_tr"]
        card = r["report_card"]
        assert card["status"] in VALID_CARD_STATUSES
        assert card["score"] is None or 0.0 <= card["score"] <= 100.0
        assert isinstance(card["summary_tr"], str) and card["summary_tr"]

    def test_context_reaches_compute_fn(self):
        """context'teki analiz parametreleri compute_fn'e geçirilir."""
        r = run_with_checks(
            capability_analysis,
            _stable_values(),
            "capability_analysis",
            {"usl": 13.0, "lsl": 7.0},
        )
        # usl/lsl gerçekten hesaplamaya gitti: Cpk üretildi.
        assert "cpk" in r["scalars"]
        assert r["capability"]["spec"]["usl"] == 13.0

    def test_backward_compatibility_old_fields(self):
        """Eski alanlar (scalars/tables/graphs/distribution_fit) aynen durur."""
        r = run_with_checks(
            capability_analysis,
            _stable_values(),
            "capability_analysis",
            {"usl": 13.0, "lsl": 7.0},
        )
        for key in ("scalars", "tables", "graphs", "warnings",
                    "capability", "distribution_fit", "narrative"):
            assert key in r, f"{key} eksik"
        assert "cpk" in r["scalars"]
        assert r["distribution_fit"] in ("normal", "boxcox", "johnson",
                                         "non_normal_percentile")
        assert r["capability"]["indices"]["cpk"] is not None

    def test_generic_compute_fn(self):
        """Hangi fonksiyon olursa olsun sözleşme aynı: checks + report_card."""
        def dummy(data, **kw):
            return {"scalars": {}, "tables": [], "graphs": [], "warnings": []}

        r = run_with_checks(dummy, list(range(40)), CHART_CHECKS)
        assert len(r["checks"]) == len(CHART_CHECKS)
        assert r["report_card"]["status"] in VALID_CARD_STATUSES

    def test_checks_spec_dict_form(self):
        """{'checks': [...], 'params': {...}} biçimi: alt küme + parametre."""
        def dummy(data, **kw):
            return {"scalars": {}, "tables": [], "graphs": [], "warnings": []}

        r = run_with_checks(
            dummy, list(range(40)),
            {"checks": ["sample_size"], "params": {"minimum_n": 50}},
        )
        assert [c["check"] for c in r["checks"]] == ["sample_size"]
        # minimum_n=50 parametresi kontrolde etkin: n=40 → warn (yarısından fazla).
        assert r["checks"][0]["status"] == "warn"
        assert r["checks"][0]["evidence"]["minimum_n"] == 50

    def test_checks_spec_list_form(self):
        def dummy(data, **kw):
            return {"scalars": {}, "tables": [], "graphs": [], "warnings": []}

        r = run_with_checks(dummy, [1.0] * 10, ["missing_data", "constant_column"])
        assert [c["check"] for c in r["checks"]] == [
            "missing_data", "constant_column",
        ]


# ================================================================= #
# 2. Hata izolasyonu
# ================================================================= #


class TestErrorIsolation:
    def test_crashing_check_becomes_na(self, monkeypatch):
        """Bir kontrol çökerse status='na' + hata notu; analiz devam eder."""

        def boom(values, *args, **kwargs):
            raise RuntimeError("kontrol patladı")

        monkeypatch.setattr(pipeline, "check_outliers", boom)
        r = capability_analysis(_stable_values(), usl=13.0, lsl=7.0)
        by_id = _by_id(r["checks"])
        assert by_id["outliers"]["status"] == "na"
        assert by_id["outliers"]["evidence"].get("error") == "RuntimeError"
        assert "hata" in by_id["outliers"]["message_tr"].lower()
        # Diğer kontroller çalışmaya devam etti.
        assert by_id["sample_size"]["status"] == "pass"
        assert by_id["capability_normality"]["status"] in ("pass", "warn", "fail")
        # Analiz sonucu ve kart üretildi.
        assert r["report_card"]["status"] in VALID_CARD_STATUSES
        assert "cpk" in r["scalars"]

    def test_unknown_check_id_is_na(self):
        """Tanımsız kontrol kimliği na döner; hiçbir şey çökmez."""
        def dummy(data, **kw):
            return {"scalars": {}, "tables": [], "graphs": [], "warnings": []}

        r = run_with_checks(dummy, [1.0, 2.0, 3.0], ["bogus_check"])
        assert r["checks"][0]["check"] == "bogus_check"
        assert r["checks"][0]["status"] == "na"
        assert r["report_card"]["status"] == "na"  # uygulanabilir kontrol yok

    def test_run_checks_isolation_direct(self):
        """run_checks: ilk kontrol exception fırlatsa da sıradakiler çalışır."""
        checks = run_checks(
            ["missing_data", "constant_column"],
            np.array([1.0, 2.0, 3.0]),
            context=None,
        )
        assert all(isinstance(c.status, str) for c in checks)
        assert len(checks) == 2


# ================================================================= #
# 3. Kontrol seçimi — CHECKS_BY_ANALYSIS
# ================================================================= #


class TestCheckSelection:
    def test_capability_check_set(self):
        assert CHECKS_BY_ANALYSIS["capability_analysis"] == [
            "capability_normality", "process_stability", "sample_size",
            "outliers", "missing_data",
        ]

    def test_chart_check_set(self):
        for analysis_id in ("imr_chart", "xbar_r_chart", "xbar_s_chart",
                            "p_chart", "np_chart", "c_chart", "u_chart"):
            assert CHECKS_BY_ANALYSIS[analysis_id] == [
                "process_stability", "subgroup_size", "sample_size",
                "missing_data", "constant_column",
            ]

    def test_dashboard_has_all_checks(self):
        assert CHECKS_BY_ANALYSIS["quality_dashboard"] == ALL_CHECKS
        assert set(CAPABILITY_CHECKS) <= set(ALL_CHECKS)
        assert set(CHART_CHECKS) <= set(ALL_CHECKS)

    def test_output_matches_spec(self):
        """Çıktıdaki kontrol listesi analiz tipine göre doğru seçiliyor."""
        r = capability_analysis(_stable_values(), usl=13.0, lsl=7.0)
        assert [c["check"] for c in r["checks"]] == CAPABILITY_CHECKS

        r2 = imr_chart(_stable_values(30))
        assert [c["check"] for c in r2["checks"]] == CHART_CHECKS

        d = quality_dashboard(_stable_values(), usl=13.0, lsl=7.0,
                              subgroup_size=5)
        assert [c["check"] for c in d["checks"]] == ALL_CHECKS

    def test_resolve_checks_spec_unknown_key_raises(self):
        with pytest.raises(KeyError):
            resolve_checks_spec("olmayan_analiz")


# ================================================================= #
# 4. Capability entegrasyonu
# ================================================================= #


class TestCapabilityIntegration:
    def test_checks_present_and_meaningful(self):
        r = capability_analysis(_stable_values(), usl=13.0, lsl=7.0)
        assert len(r["checks"]) == 5
        # Hiçbir kontrol boş/geçersiz değil.
        for c in r["checks"]:
            assert c["status"] in VALID_CHECK_STATUSES
            assert c["weight"] >= 0

    def test_report_card_valid_status(self):
        r = capability_analysis(_stable_values(), usl=13.0, lsl=7.0)
        assert r["report_card"]["status"] in CONTRACT_CARD_STATUSES

    def test_narrative_from_engine(self):
        """narrative artık NarrativeEngine (capability_result şablonu) ile."""
        r = capability_analysis(_stable_values(), usl=13.0, lsl=7.0)
        narrative = r["narrative"]
        assert narrative["template_id"] == "capability_result"
        assert len(narrative["paragraphs_tr"]) >= 2
        # Şablon paragrafı: koşullu varyant metni Cpk içerir.
        assert "Cpk" in narrative["paragraphs_tr"][0]
        # Ayrıntı paragrafı: spec / PPM / verim bilgisi korunur.
        assert "PPM" in narrative["paragraphs_tr"][1] or "Verim" in narrative["paragraphs_tr"][1]
        # Eski params sözleşmesi: distribution_tr anahtarı duruyor (mevcut test).
        assert "distribution_fit" in narrative["params"]

    def test_capability_sigma_zero_still_gets_card(self):
        """Sabit veri (σ=0): Cpk yok ama checks + report_card yine dolu."""
        r = capability_analysis([10.0] * 30, usl=13.0, lsl=7.0)
        assert r["checks"]
        assert r["report_card"]["status"] in VALID_CARD_STATUSES


# ================================================================= #
# 5. Kontrol kartları entegrasyonu
# ================================================================= #


class TestControlChartIntegration:
    CHARTS = [
        lambda: imr_chart(_stable_values(30)),
        lambda: xbar_r_chart(_stable_values(125), 5),
        lambda: xbar_s_chart(_stable_values(125), 5),
        lambda: p_chart([2, 1, 3, 2, 1, 2, 3, 1, 2, 2] * 3, [100] * 30),
        lambda: np_chart([2, 1, 3, 2, 1, 2, 3, 1, 2, 2] * 3, [100] * 30),
        lambda: c_chart([5, 7, 4, 6, 5, 8, 4, 5, 6, 7] * 3),
        lambda: u_chart([12, 8, 10, 11, 9, 12, 8, 10] * 4, [500] * 32),
    ]
    IDS = ["imr", "xbar_r", "xbar_s", "p", "np", "c", "u"]

    @pytest.mark.parametrize("make", CHARTS, ids=IDS)
    def test_checks_and_report_card_attached(self, make):
        r = make()
        assert [c["check"] for c in r["checks"]] == CHART_CHECKS
        assert r["report_card"]["status"] in VALID_CARD_STATUSES
        assert isinstance(r["report_card"]["summary_tr"], str)

    @pytest.mark.parametrize("make", CHARTS, ids=IDS)
    def test_schema_fields_unchanged(self, make):
        """Eski şema alanları aynen korunur (kart tipi, ihlaller, tablolar)."""
        r = make()
        for key in ("scalars", "tables", "graphs", "warnings",
                    "chart_type", "chart", "violations"):
            assert key in r, f"{key} eksik"

    def test_stable_process_report_card_ok(self):
        """Kararlı süreç (ihlal yok, yeterli veri) → Güven Kartı 'ok'."""
        r = imr_chart(_stable_values(30))
        assert r["report_card"]["status"] == "ok"
        assert r["report_card"]["score"] == 100.0

    def test_nelson_violation_gives_caution_or_risk(self):
        """Kritik Nelson ihlali olan süreç → 'caution' veya 'risk'."""
        r = imr_chart(_spike_values())
        assert r["report_card"]["status"] in ("caution", "risk")

    def test_process_stability_uses_chart_limits_as_evidence(self):
        """process_stability kontrolü kart noktaları/limitleriyle değerlendirilir."""
        r = imr_chart(_spike_values())
        stab = _by_id(r["checks"])["process_stability"]
        assert stab["status"] == "fail"
        ev = stab["evidence"]
        assert ev["critical_count"] >= 1
        assert len(ev["violations"]) >= 1
        # Kanıt kart limitleriyle aynı merkez çizgisinde.
        overall_cl = r["chart"]["overall"]["cl"]
        assert ev["cl"] == pytest.approx(overall_cl, abs=1e-3)

    def test_subgroup_size_check_flags_few_subgroups(self):
        """4 alt grup (< 20) → subgroup_size kontrolü fail."""
        r = xbar_r_chart([[10, 12], [11, 13], [9, 11], [12, 10]])
        sub = _by_id(r["checks"])["subgroup_size"]
        assert sub["status"] == "fail"
        assert sub["evidence"]["n_subgroups"] == 4

    def test_constant_column_check_flags_flat_data(self):
        """Sabit seri → constant_column fail (kart σ=0 uyarısıyla tutarlı)."""
        r = imr_chart([7.0] * 25)
        const = _by_id(r["checks"])["constant_column"]
        assert const["status"] == "fail"

    def test_single_observation_still_gets_card(self):
        """Kenar durum: tek gözlem — hesap çökmez, kart üretilir."""
        r = imr_chart([10.0])
        assert r["checks"]
        assert r["report_card"]["status"] in VALID_CARD_STATUSES


# ================================================================= #
# 6. Kalite panosu entegrasyonu
# ================================================================= #


class TestQualityDashboardIntegration:
    def test_checks_and_report_card_present(self):
        d = quality_dashboard(_stable_values(), usl=13.0, lsl=7.0,
                              subgroup_size=5)
        assert [c["check"] for c in d["checks"]] == ALL_CHECKS
        assert d["report_card"]["status"] in VALID_CARD_STATUSES

    def test_decision_box_fed_by_report_card(self):
        """Karar kutusu Güven Kartıyla beslenir (decision.report_card)."""
        d = quality_dashboard(_stable_values(), usl=13.0, lsl=7.0,
                              subgroup_size=5)
        card_in_decision = d["decision"]["report_card"]
        assert card_in_decision["status"] == d["report_card"]["status"]
        assert card_in_decision["summary_tr"] == d["report_card"]["summary_tr"]
        # Karar tablosunda da guven_karti satırı var.
        rows = {row["key"]: row["value"] for row in d["tables"][0]["rows"]}
        assert "guven_karti" in rows

    def test_stability_evaluated_on_plotted_points(self):
        """X̄ kartında kararlılık, alt grup ORTALAMALARI üzerinden değerlendirilir."""
        d = quality_dashboard(_stable_values(), usl=13.0, lsl=7.0,
                              subgroup_size=5)
        stab = _by_id(d["checks"])["process_stability"]
        # 125 gözlem / n=5 → kartta 25 nokta.
        assert stab["evidence"]["n"] == 25

    def test_unstable_process_still_produces_card(self):
        d = quality_dashboard(_spike_values(125), usl=13.0, lsl=7.0)
        assert d["checks"]
        assert d["report_card"]["status"] in VALID_CARD_STATUSES
        assert d["decision"]["decision"] == "UNSTABLE"


# ================================================================= #
# 7. Varsayım kontrollerinin anlamlı üretilmesi
# ================================================================= #


class TestMeaningfulChecks:
    def test_missing_data_check_detects_nan(self):
        """NaN içeren veri → missing_data kontrolü fail; analiz devam eder."""
        def dummy(data, **kw):
            return {"scalars": {}, "tables": [], "graphs": [], "warnings": []}

        data = [10.0] * 20 + [float("nan")] * 10  # %33 eksik
        r = run_with_checks(dummy, data, ["missing_data"])
        miss = r["checks"][0]
        assert miss["status"] == "fail"
        assert miss["evidence"]["missing"] == 10

    def test_subgroup_rows_flattened_for_checks(self):
        """Alt grup satırları (listelerin listesi) düzleştirilerek değerlendirilir."""
        def dummy(data, **kw):
            return {"scalars": {}, "tables": [], "graphs": [], "warnings": []}

        rows = [[10.0, 12.0]] * 15  # 30 gözlem
        r = run_with_checks(dummy, rows, ["sample_size"])
        assert r["checks"][0]["evidence"]["n"] == 30

    def test_capability_normality_flags_skewed_data(self):
        """Çarpık veri → capability_normality kontrolü warn/fail üretir."""
        skewed = np.random.default_rng(7).exponential(1.0, 125)
        r = capability_analysis(skewed, usl=8.0, lsl=0.0)
        norm = _by_id(r["checks"])["capability_normality"]
        assert norm["status"] in ("warn", "fail")
        assert norm["evidence"]["test"] == "Anderson-Darling"


# ================================================================= #
# 8. JSON serileştirilebilirlik (API sözleşmesi)
# ================================================================= #


class TestJsonSerializable:
    RESULTS = [
        lambda: capability_analysis(_stable_values(), usl=13.0, lsl=7.0),
        lambda: imr_chart(_stable_values(30)),
        lambda: xbar_r_chart(_stable_values(125), 5),
        lambda: p_chart([2, 1, 3, 2, 1, 2, 3, 1, 2, 2] * 3, [100] * 30),
        lambda: quality_dashboard(_stable_values(), usl=13.0, lsl=7.0,
                                  subgroup_size=5),
    ]
    IDS = ["capability", "imr", "xbar_r", "p", "dashboard"]

    @pytest.mark.parametrize("make", RESULTS, ids=IDS)
    def test_allow_nan_false(self, make):
        """checks/report_card eklenince de JSON'a serileşir (allow_nan=False)."""
        r = make()
        text = json.dumps(r, ensure_ascii=False, allow_nan=False)
        assert "checks" in text and "report_card" in text

    def test_attach_checks_rejects_non_dict(self):
        with pytest.raises(TypeError):
            attach_checks([1, 2, 3], "imr_chart", [1.0, 2.0])


# ================================================================= #
# 9. process_stability tutarlılığı (violations_override)
# ================================================================= #


class TestProcessStabilityConsistency:
    def test_violations_override_skips_nelson_calculation(self, monkeypatch):
        """violations_override verildiğinde _nelson_violations çağrılmaz, sayı override'tan gelir."""
        from rules.assumptions import process_stability as ps

        call_count = {"nelson": 0}

        def mock_nelson(points, cl, ucl, lcl, sigma_within, rules):
            call_count["nelson"] += 1
            return []

        monkeypatch.setattr(ps, "_nelson_violations", mock_nelson)

        override_violations = [
            {"rule": 1, "index": 5, "severity": "critical", "message": "Test K1"},
            {"rule": 2, "index": 10, "severity": "critical", "message": "Test K2"},
            {"rule": 5, "index": 15, "severity": "warning", "message": "Test K5"},
        ]

        check = ps.check_process_stability(
            [10.0] * 20,
            cl=10.0, ucl=13.0, lcl=7.0, sigma_within=1.0,
            violations_override=override_violations,
        )

        # _nelson_violations çağrılmamalı
        assert call_count["nelson"] == 0
        # critical_count override'tan gelmeli (2 kritik)
        assert check.evidence["critical_count"] == 2
        assert check.evidence["warning_count"] == 1
        assert check.evidence["source"] == "dashboard"
        assert check.status == "fail"

    def test_without_override_uses_nelson_calculation(self, monkeypatch):
        """Override yoksa eski davranış aynı kalır (Nelson hesaplanır)."""
        from rules.assumptions import process_stability as ps

        call_count = {"nelson": 0}

        def mock_nelson(points, cl, ucl, lcl, sigma_within, rules):
            call_count["nelson"] += 1
            return [
                {"rule": 1, "index": 5, "severity": "critical", "message": "Nelson K1"},
            ]

        monkeypatch.setattr(ps, "_nelson_violations", mock_nelson)

        check = ps.check_process_stability(
            [10.0] * 20,
            cl=10.0, ucl=13.0, lcl=7.0, sigma_within=1.0,
        )

        # _nelson_violations çağrılmalı
        assert call_count["nelson"] == 1
        assert check.evidence["critical_count"] == 1
        assert check.evidence["source"] == "check"

    def test_quality_dashboard_critical_counts_match(self):
        """quality_dashboard: decision.violations_summary.critical_count == process_stability check mesajındaki sayı."""
        import re

        # Nelson ihlali yaratan veri (Kural 1 + MR kartı ihlali)
        rng = np.random.default_rng(42)
        values = rng.normal(10.0, 1.0, 200)
        # Kural 1 ihlali: limit dışı nokta
        values[50] = 25.0
        values[100] = 25.0
        # MR kartı ihlali simülasyonu: büyük değişim
        values[150] = 5.0

        d = quality_dashboard(values, usl=13.0, lsl=7.0)

        # Panodaki kritik sayısı
        panel_critical = d["decision"]["violations_summary"]["critical_count"]

        # process_stability kontrolündeki kritik sayısı (evidence'dan)
        stab = _by_id(d["checks"])["process_stability"]
        check_critical = stab["evidence"]["critical_count"]

        # İki sayı EŞİT olmalı
        assert panel_critical == check_critical, (
            f"Pano kritik={panel_critical}, Kontrol kritik={check_critical}"
        )
        # source dashboard olmalı
        assert stab["evidence"]["source"] == "dashboard"

    def test_quality_dashboard_real_data_shift_scenario(self):
        """200 ölçüm, kayma senaryosu: iki sayı eşit."""
        import re

        rng = np.random.default_rng(123)
        values = rng.normal(10.0, 0.5, 200)
        # Süreç kayması: ortalamayı şift et
        values[100:] += 2.0  # 1.0 -> 3.0 kayması

        d = quality_dashboard(values, usl=13.0, lsl=7.0)

        panel_critical = d["decision"]["violations_summary"]["critical_count"]
        stab = _by_id(d["checks"])["process_stability"]
        check_critical = stab["evidence"]["critical_count"]

        assert panel_critical == check_critical, (
            f"Kayma senaryosu: Pano={panel_critical}, Kontrol={check_critical}"
        )
        # Her ikisi de > 0 olmalı (kayma Nelson ihlali yaratmalı)
        assert panel_critical > 0

    def test_quality_dashboard_stable_process_both_zero(self):
        """Kararlı süreçte ikisi de 0."""
        # Seed 7: 200 gözlemde kritik ihlal 0 üretir (yeni rng ile doğrudan).
        stable_200 = np.random.default_rng(7).normal(10.0, 1.0, 200)
        d = quality_dashboard(stable_200, usl=13.0, lsl=7.0)

        panel_critical = d["decision"]["violations_summary"]["critical_count"]
        stab = _by_id(d["checks"])["process_stability"]
        check_critical = stab["evidence"]["critical_count"]

        assert panel_critical == 0
        assert check_critical == 0
        assert panel_critical == check_critical

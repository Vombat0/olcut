"""Ölçüt — SPC analiz motoru testleri.

Elle doğrulanmış UCL/LCL değerleri: her testin yorum satırında hesap
adımları gösterilir. Sabitler docs/spec/spc/control-charts.md §2
tablolarından; formüller ilgili spec bölümlerinden alınmıştır.

Çalıştırma: pytest analyses/spc/test_spc.py -v
"""

from __future__ import annotations

import json

import numpy as np
import pytest
from scipy import stats as sps

from analyses.spc import (
    c_chart,
    capability_analysis,
    check_nelson_rules,
    get_constants,
    imr_chart,
    np_chart,
    p_chart,
    pareto_analysis,
    quality_dashboard,
    rule_1,
    rule_2,
    rule_3,
    rule_4,
    rule_5,
    rule_6,
    rule_7,
    rule_8,
    run_chart,
    u_chart,
    xbar_r_chart,
    xbar_s_chart,
)

# ================================================================= #
# 1. Sabitler — control-charts.md §2 tabloları
# ================================================================= #


class TestConstants:
    """Tablo değerleri dokümanla birebir karşılaştırılır."""

    def test_n2_constants(self):
        # Doküman §2.1/§2.2 (n=2 satırı): d2=1.128, d3=0.853, c4=0.7979,
        # A2=1.880, D3=0.000, D4=3.267.
        c = get_constants(2)
        assert c["d2"] == 1.128
        assert c["d3"] == 0.853
        assert c["c4"] == 0.7979
        assert c["A2"] == 1.880
        assert c["D3"] == 0.000
        assert c["D4"] == 3.267

    def test_n5_constants(self):
        # Doküman §2.1/§2.2/§2.3 (n=5 satırı): d2=2.326, d3=0.864,
        # c4=0.9400, A2=0.577, D3=0.000, D4=2.114, A3=1.427, B3=0.000,
        # B4=2.089.
        c = get_constants(5)
        assert c["d2"] == 2.326
        assert c["d3"] == 0.864
        assert c["c4"] == 0.9400
        assert c["A2"] == 0.577
        assert c["D3"] == 0.000
        assert c["D4"] == 2.114
        assert c["A3"] == 1.427
        assert c["B3"] == 0.000
        assert c["B4"] == 2.089

    def test_n10_constants(self):
        # Doküman (n=10 satırı): d2=3.078, d3=0.797, c4=0.9727, A2=0.308,
        # D3=0.223, D4=1.777, A3=0.975, B3=0.284, B4=1.716.
        c = get_constants(10)
        assert c["d2"] == 3.078
        assert c["d3"] == 0.797
        assert c["c4"] == 0.9727
        assert c["A2"] == 0.308
        assert c["D3"] == 0.223
        assert c["D4"] == 1.777
        assert c["A3"] == 0.975
        assert c["B3"] == 0.284
        assert c["B4"] == 1.716

    def test_table_completeness_n2_to_25(self):
        # Doküman §2: tablolar n=2..25 için tam olmalıdır.
        for n in range(2, 26):
            c = get_constants(n)
            assert all(np.isfinite(v) for v in c.values())

    def test_a2_formula_consistency(self):
        # Doküman §2.2 formülü: A2 = 3/(d2·√n). Yuvarlanmış tablo
        # değerleriyle ±0.02 tolerans içinde tutarlı olmalı.
        for n in range(2, 26):
            c = get_constants(n)
            expected = 3.0 / (c["d2"] * np.sqrt(n))
            assert abs(c["A2"] - expected) < 0.02, f"n={n}"

    def test_invalid_n_raises(self):
        # n < 2 geçersiz (I-MR için n=1 sabitleri ayrı tanımlı).
        with pytest.raises(ValueError, match="n >= 2"):
            get_constants(1)
        with pytest.raises(ValueError, match="tam sayı"):
            get_constants(2.5)

    def test_n_above_25_clamped(self):
        # Doküman §5: n > 25 → n=25 sabitleri kullanılır (V1 yaklaşıklama).
        c = get_constants(30)
        c25 = get_constants(25)
        assert c["d2"] == c25["d2"]
        assert c["is_clamped"] is True


# ================================================================= #
# 2. I-MR Kartı — control-charts.md §3.1
# ================================================================= #


class TestIMRChart:
    """I-MR formülleri: UCL/LCL = X̄ ± 2.66·MR̄, MR UCL = 3.267·MR̄."""

    def test_imr_limits_hand_computed(self):
        # Veri: [10, 12]×5 → m=10, X̄ = 11, MR'ler hep 2 → MR̄ = 2.
        # I kartı: UCL = 11 + 2.66·2 = 16.32; LCL = 11 - 5.32 = 5.68.
        # σ_within = MR̄/d2(2) = 2/1.128 = 1.773050...
        # MR kartı: UCL = 3.267·2 = 6.534; LCL = D3(2)·2 = 0.
        r = imr_chart([10, 12] * 5)
        assert r["scalars"]["cl"]["value"] == pytest.approx(11.0)
        assert r["scalars"]["ucl"]["value"] == pytest.approx(16.32)
        assert r["scalars"]["lcl"]["value"] == pytest.approx(5.68)
        assert r["scalars"]["sigma_within"]["value"] == pytest.approx(2.0 / 1.128)
        assert r["scalars"]["aux_ucl"]["value"] == pytest.approx(6.534)
        assert r["scalars"]["aux_lcl"]["value"] == pytest.approx(0.0)
        assert r["i_chart_valid"] is True
        assert r["chart_type"] == "IMR"

    def test_imr_mr_violation_invalidates_i_chart(self):
        # Veri: [10,12]×4 + [10, 40] → son MR = 30.
        # MR̄ = (2·8 + 30)/9 = 46/9 = 5.1111; MR UCL = 3.267·5.1111 = 16.698.
        # 30 > 16.698 → MR kartı KURAL 1 ihlali → I kartı GEÇERSİZ
        # (control-charts.md §3.1 ZORUNLU kural).
        r = imr_chart([10, 12, 10, 12, 10, 12, 10, 12, 10, 40])
        assert r["i_chart_valid"] is False
        assert any("MR kartı KARARSIZ" in w for w in r["warnings"])
        assert len(r["chart"]["mr_violations"]) == 1
        assert r["chart"]["mr_violations"][0]["rule"] == 1

    def test_imr_i_chart_rule1_violation(self):
        # Veri: [10,12]×4 + [40] → nokta 40 UCL üzerinde → Kural 1.
        r = imr_chart([10, 12, 10, 12, 10, 12, 10, 12, 10, 40])
        i_viol_rules = {v["rule"] for v in r["chart"]["i_violations"]}
        assert 1 in i_viol_rules

    def test_imr_constant_data(self):
        # Sabit veri (σ=0) — control-charts.md §5: CL=UCL=LCL=değer,
        # violations=[], uyarı: "Süreç varyansı sıfır...".
        r = imr_chart([5.0] * 10)
        assert r["scalars"]["cl"]["value"] == 5.0
        assert r["scalars"]["ucl"]["value"] == 5.0
        assert r["scalars"]["lcl"]["value"] == 5.0
        assert r["violations"] == []
        assert any("varyansı sıfır" in w for w in r["warnings"])

    def test_imr_single_observation(self):
        # Tek gözlem — control-charts.md §5: limitler hesaplanamaz,
        # ucl=lcl=null (null → scalar'a konmaz), uyarı verilir.
        r = imr_chart([5.0])
        assert "ucl" not in r["scalars"]
        assert "lcl" not in r["scalars"]
        assert r["chart"]["stages"][0]["ucl"] is None
        assert any("En az 2 alt grup" in w for w in r["warnings"])

    def test_imr_stage_support(self):
        # İki aşama: S1 = [10,12]×3 (X̄=11, MR̄=2 → UCL=16.32),
        # S2 = [20,22]×3 (X̄=21, MR̄=2 → UCL=26.32). Ayrı limitler.
        values = [10, 12, 10, 12, 10, 12, 20, 22, 20, 22, 20, 22]
        stages = ["S1"] * 6 + ["S2"] * 6
        r = imr_chart(values, stage=stages)
        stage_limits = {s["stage_id"]: s for s in r["chart"]["stages"]}
        assert stage_limits["S1"]["ucl"] == pytest.approx(16.32)
        assert stage_limits["S2"]["ucl"] == pytest.approx(26.32)
        assert stage_limits["S2"]["cl"] == pytest.approx(21.0)


# ================================================================= #
# 3. X̄-R ve X̄-S Kartları — control-charts.md §3.2, §3.3
# ================================================================= #


class TestXbarRChart:
    """X̄-R formülleri: X̄̄ ± A2·R̄; R: D4·R̄ / D3·R̄; σ_within = R̄/d2."""

    def test_xbar_r_n2_hand_computed(self):
        # Alt gruplar [[10,12],[11,13],[9,11],[12,10]]:
        # X̄ᵢ = 11, 12, 10, 11 → X̄̄ = 11. Rᵢ = 2,2,2,2 → R̄ = 2.
        # A2(2) = 1.880 → UCL = 11 + 1.880·2 = 14.76; LCL = 7.24.
        # R kartı: UCL = D4(2)·2 = 3.267·2 = 6.534; LCL = 0.
        # σ_within = R̄/d2(2) = 2/1.128 = 1.773050.
        r = xbar_r_chart([[10, 12], [11, 13], [9, 11], [12, 10]])
        assert r["scalars"]["cl"]["value"] == pytest.approx(11.0)
        assert r["scalars"]["ucl"]["value"] == pytest.approx(14.76)
        assert r["scalars"]["lcl"]["value"] == pytest.approx(7.24)
        assert r["scalars"]["aux_ucl"]["value"] == pytest.approx(6.534)
        assert r["scalars"]["aux_lcl"]["value"] == pytest.approx(0.0)
        assert r["scalars"]["sigma_within"]["value"] == pytest.approx(2.0 / 1.128)
        assert r["chart_type"] == "XBAR_R"

    def test_xbar_r_n5_hand_computed(self):
        # 5 alt grup, her birinin aralığı 1.0:
        # SG1 [10.0,10.5,10.2,10.8,11.0] → X̄=10.5, R=1.0
        # SG2 [10.4,10.9,10.6,11.2,11.4] → X̄=10.9, R=1.0
        # SG3 [9.8,10.3,10.0,10.6,10.8]  → X̄=10.3, R=1.0
        # SG4 [10.1,10.6,10.3,10.9,11.1] → X̄=10.6, R=1.0
        # SG5 [10.2,10.7,10.4,11.0,11.2] → X̄=10.7, R=1.0
        # X̄̄ = (10.5+10.9+10.3+10.6+10.7)/5 = 53/5 = 10.6; R̄ = 1.
        # A2(5) = 0.577 → UCL = 10.6+0.577 = 11.177; LCL = 10.023.
        # R kartı: UCL = D4(5)·1 = 2.114; LCL = 0.
        # σ_within = 1/d2(5) = 1/2.326 = 0.429923...
        data = [
            [10.0, 10.5, 10.2, 10.8, 11.0],
            [10.4, 10.9, 10.6, 11.2, 11.4],
            [9.8, 10.3, 10.0, 10.6, 10.8],
            [10.1, 10.6, 10.3, 10.9, 11.1],
            [10.2, 10.7, 10.4, 11.0, 11.2],
        ]
        r = xbar_r_chart(data)
        assert r["scalars"]["cl"]["value"] == pytest.approx(10.6)
        assert r["scalars"]["ucl"]["value"] == pytest.approx(11.177)
        assert r["scalars"]["lcl"]["value"] == pytest.approx(10.023)
        assert r["scalars"]["aux_ucl"]["value"] == pytest.approx(2.114)
        assert r["scalars"]["sigma_within"]["value"] == pytest.approx(1.0 / 2.326)

    def test_xbar_r_flat_input_with_subgroup_size(self):
        # Düz dizi + subgroup_size=2 → aynı sonuç ([[10,12],...] yolu).
        flat = [10, 12, 11, 13, 9, 11, 12, 10]
        r = xbar_r_chart(flat, subgroup_size=2)
        assert r["scalars"]["ucl"]["value"] == pytest.approx(14.76)
        assert r["scalars"]["n_subgroups"]["value"] == 4

    def test_xbar_r_variable_subgroup_size(self):
        # Değişken n: [[10,12],[9,11,13]] → X̄ᵢ = 11, 11 → X̄̄ = 11.
        # Rᵢ = 2, 4 → R̄ = 3. Nokta 1: A2(2)=1.880 → UCL = 11+5.64 = 16.64.
        # Nokta 2: A2(3)=1.023 → UCL = 11+3.069 = 14.069.
        # σ_within = mean(2/1.128, 4/1.693) = mean(1.77305, 2.36267).
        r = xbar_r_chart([[10, 12], [9, 11, 13]])
        rows = r["tables"][0]["rows"]
        assert rows[0]["ucl"] == pytest.approx(16.64)
        assert rows[1]["ucl"] == pytest.approx(14.069)
        expected_sw = np.mean([2.0 / 1.128, 4.0 / 1.693])
        assert r["scalars"]["sigma_within"]["value"] == pytest.approx(expected_sw)

    def test_xbar_r_stage_limits(self):
        # Aşama S1: [[10,12],[11,13]] → X̄ᵢ=11,12 → X̄̄=11.5, R̄=2
        #   → UCL = 11.5 + 1.880·2 = 15.26.
        # Aşama S2: [[20,22],[21,23]] → X̄ᵢ=21,22 → X̄̄=21.5, R̄=2
        #   → UCL = 21.5 + 3.76 = 25.26.
        r = xbar_r_chart(
            [[10, 12], [11, 13], [20, 22], [21, 23]],
            stage=["S1", "S1", "S2", "S2"],
        )
        by_stage = {s["stage_id"]: s for s in r["chart"]["stages"]}
        assert by_stage["S1"]["ucl"] == pytest.approx(15.26)
        assert by_stage["S1"]["cl"] == pytest.approx(11.5)
        assert by_stage["S2"]["ucl"] == pytest.approx(25.26)
        assert by_stage["S2"]["cl"] == pytest.approx(21.5)

    def test_xbar_r_requires_subgroup_size(self):
        # Düz dizi + subgroup_size yok → açık Türkçe hata.
        with pytest.raises(ValueError, match="subgroup_size"):
            xbar_r_chart([1, 2, 3, 4])

    def test_xbar_r_n1_rejected(self):
        # subgroup_size=1 → X̄-R kullanılamaz (I-MR önerilir).
        with pytest.raises(ValueError, match="imr_chart"):
            xbar_r_chart([1, 2, 3, 4], subgroup_size=1)


class TestXbarSChart:
    """X̄-S formülleri: X̄̄ ± A3·S̄; S: B4·S̄ / B3·S̄; σ_within = S̄/c4."""

    def test_xbar_s_n8_hand_computed(self):
        # İki özdeş alt grup [10,12,10,12,10,12,10,12]:
        # X̄ᵢ = 11; Sᵢ: sapmalar ±1 → Σd² = 8; var = 8/7 → S = √(8/7)
        # = 1.069045. S̄ = 1.069045; X̄̄ = 11.
        # A3(8) = 1.099 → UCL = 11 + 1.099·1.069045 = 12.174882.
        # S kartı: UCL = B4(8)·S̄ = 1.815·1.069045 = 1.940317;
        #          LCL = B3(8)·S̄ = 0.185·1.069045 = 0.197773.
        # σ_within = S̄/c4(8) = 1.069045/0.9650 = 1.107819.
        sg = [10, 12, 10, 12, 10, 12, 10, 12]
        r = xbar_s_chart([sg, sg])
        s_val = np.sqrt(8.0 / 7.0)
        assert r["scalars"]["cl"]["value"] == pytest.approx(11.0)
        assert r["scalars"]["ucl"]["value"] == pytest.approx(11 + 1.099 * s_val)
        assert r["scalars"]["aux_ucl"]["value"] == pytest.approx(1.815 * s_val)
        assert r["scalars"]["aux_lcl"]["value"] == pytest.approx(0.185 * s_val)
        assert r["scalars"]["sigma_within"]["value"] == pytest.approx(s_val / 0.9650)
        assert r["chart_type"] == "XBAR_S"

    def test_xbar_s_r_chart_rules_not_applied(self):
        # R/S kartlarında yalnızca Kural 1 uygulanır (run-rules.md §3).
        # Trendli S değerleri Kural 3 tetiklememeli.
        base = [10, 12, 10, 12, 10, 12, 10, 12]
        data = []
        for i in range(8):
            shift = i * 0.1
            data.append([v + shift for v in base])
        r = xbar_s_chart(data)
        aux_rules = {v["rule"] for v in r["chart"]["aux_violations"]}
        assert aux_rules.issubset({1})


# ================================================================= #
# 4. Nitelik Kartları — control-charts.md §4
# ================================================================= #


class TestAttributeCharts:
    """P: p̄±3√(p̄(1-p̄)/nᵢ); NP: n·p̄±3√(n·p̄(1-p̄)); C: c̄±3√c̄;
    U: ū±3√(ū/aᵢ)."""

    def test_p_chart_hand_computed(self):
        # d=[2,1,3,2,1], n=[100]×5 → p̄ = 9/500 = 0.018.
        # σ = √(0.018·0.982/100) = √0.00017676 = 0.0132951.
        # UCL = 0.018 + 3·0.0132951 = 0.0578853.
        # LCL = max(0, 0.018 - 0.0398853) = 0.
        r = p_chart([2, 1, 3, 2, 1], [100, 100, 100, 100, 100])
        assert r["scalars"]["cl"]["value"] == pytest.approx(0.018)
        assert r["scalars"]["ucl"]["value"] == pytest.approx(0.0578853, rel=1e-5)
        assert r["scalars"]["lcl"]["value"] == pytest.approx(0.0)
        assert r["chart_type"] == "P"

    def test_p_chart_variable_limits(self):
        # Değişken n: d=[2,1], n=[100,200] → p̄ = 3/300 = 0.01.
        # Nokta 1: σ = √(0.01·0.99/100) = 0.0099499 → UCL = 0.0398496.
        # Nokta 2: σ = √(0.01·0.99/200) = 0.0070356 → UCL = 0.0311069.
        # Her noktanın kendi limiti (bant şekli) — control-charts.md §4.1.
        r = p_chart([2, 1], [100, 200])
        rows = r["tables"][0]["rows"]
        assert rows[0]["ucl"] == pytest.approx(0.0398496, rel=1e-4)
        assert rows[1]["ucl"] == pytest.approx(0.0311069, rel=1e-4)
        assert rows[0]["ucl"] > rows[1]["ucl"]

    def test_p_chart_validation(self):
        # defectives > sample_sizes → Türkçe hata (data-requirements.md §6).
        with pytest.raises(ValueError, match="defectives"):
            p_chart([5, 1], [4, 10])
        with pytest.raises(ValueError, match="eşit olmalıdır"):
            p_chart([1, 2], [100])

    def test_np_chart_hand_computed(self):
        # d=[3,1,4,2], n=[100]×4 → p̄ = 10/400 = 0.025; CL = n·p̄ = 2.5.
        # σ = √(100·0.025·0.975) = √2.4375 = 1.561249.
        # UCL = 2.5 + 3·1.561249 = 7.183748; LCL = max(0, -2.18) = 0.
        r = np_chart([3, 1, 4, 2], [100, 100, 100, 100])
        assert r["scalars"]["cl"]["value"] == pytest.approx(2.5)
        assert r["scalars"]["ucl"]["value"] == pytest.approx(7.183748, rel=1e-4)
        assert r["scalars"]["lcl"]["value"] == pytest.approx(0.0)
        assert r["chart_type"] == "NP"

    def test_c_chart_hand_computed(self):
        # c=[5,7,4,6,3] → c̄ = 5. UCL = 5+3√5 = 11.708204.
        # LCL = max(0, 5-6.708204) = 0.
        r = c_chart([5, 7, 4, 6, 3])
        assert r["scalars"]["cl"]["value"] == pytest.approx(5.0)
        assert r["scalars"]["ucl"]["value"] == pytest.approx(5 + 3 * np.sqrt(5))
        assert r["scalars"]["lcl"]["value"] == pytest.approx(0.0)
        assert r["chart_type"] == "C"

    def test_u_chart_hand_computed(self):
        # c=[12,8], a=[500,400] → ū = 20/900 = 0.022222.
        # Nokta 1: σ = √(0.022222/500) = 0.0066667 → UCL = 0.042222.
        # Nokta 2: σ = √(0.022222/400) = 0.0074536 → UCL = 0.0445828.
        r = u_chart([12, 8], [500, 400])
        rows = r["tables"][0]["rows"]
        assert r["scalars"]["cl"]["value"] == pytest.approx(20.0 / 900.0)
        assert rows[0]["ucl"] == pytest.approx(20.0 / 900.0 + 3 * np.sqrt(20.0 / 900.0 / 500.0))
        assert rows[1]["ucl"] == pytest.approx(20.0 / 900.0 + 3 * np.sqrt(20.0 / 900.0 / 400.0))
        assert r["chart_type"] == "U"

    def test_u_chart_validation(self):
        with pytest.raises(ValueError, match="areas"):
            u_chart([1, 2], [0, -5])


# ================================================================= #
# 5. Nelson Kuralları — run-rules.md §2 (her kural: ihlal + temiz)
# ================================================================= #


class TestNelsonRules:
    """Her kural için 1 ihlal eden + 1 etmeyen seri (center=100, sigma=1)."""

    def test_rule1_violation(self):
        # Kural 1: x > UCL (=103) → nokta 104 ihlal. İndeks 3.
        vals = [100.0, 101.0, 99.0, 104.0]
        v = rule_1(vals, 100.0, 1.0)
        assert len(v) == 1 and v[0]["rule"] == 1 and v[0]["index"] == 3
        assert v[0]["severity"] == "critical"
        assert "kontrol limitleri dışında" in v[0]["message_tr"]

    def test_rule1_no_violation(self):
        # Tüm noktalar [97, 103] içinde → ihlal yok.
        assert rule_1([100.0, 101.0, 99.0, 102.9, 97.1], 100.0, 1.0) == []

    def test_rule2_violation(self):
        # Kural 2: 9 ardışık nokta CL üstünde → indeks 8'de ihlal.
        vals = [101.0] * 9
        v = rule_2(vals, 100.0, 1.0)
        assert len(v) == 1 and v[0]["index"] == 8
        assert v[0]["window_start"] == 0 and v[0]["window_end"] == 8

    def test_rule2_no_violation(self):
        # 8 nokta aynı tarafta → pencere 9'a ulaşmadı, ihlal yok.
        assert rule_2([101.0] * 8, 100.0, 1.0) == []
        # Karışık taraflar → ihlal yok.
        assert rule_2([101.0] * 4 + [99.0] * 5, 100.0, 1.0) == []

    def test_rule3_violation(self):
        # Kural 3: 6 sürekli artan nokta → indeks 5'te ihlal.
        v = rule_3([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], 3.5, 1.0)
        assert len(v) == 1 and v[0]["index"] == 5
        assert "artan" in v[0]["message_tr"]

    def test_rule3_no_violation(self):
        # 5 artan nokta → pencere 6'ya ulaşmadı.
        assert rule_3([1.0, 2.0, 3.0, 4.0, 5.0], 3.0, 1.0) == []
        # Eşitlik trendi bozar (run-rules.md §2 Kural 3 notu).
        assert rule_3([1.0, 2.0, 3.0, 3.0, 4.0, 5.0], 3.0, 1.0) == []

    def test_rule4_violation(self):
        # Kural 4: 14 nokta CL etrafında alternatif → indeks 13.
        vals = [1.0, -1.0] * 7
        v = rule_4(vals, 0.0, 1.0)
        assert len(v) == 1 and v[0]["index"] == 13
        assert "alternatif" in v[0]["message_tr"]

    def test_rule4_no_violation(self):
        # 13 alternatif nokta → pencere 14'e ulaşmadı.
        assert rule_4([1.0, -1.0] * 6 + [1.0], 0.0, 1.0) == []
        # CL'ye eşit nokta alternansı bozar (sign=0).
        vals = [1.0, -1.0] * 6 + [0.0, 1.0]
        assert rule_4(vals, 0.0, 1.0) == []

    def test_rule5_violation(self):
        # Kural 5: son 3 noktadan 2'si 2σ (102) üstünde.
        v = rule_5([100.0, 102.5, 102.5], 100.0, 1.0)
        assert len(v) == 1 and v[0]["index"] == 2
        assert v[0]["severity"] == "warning"
        assert "2-sigma" in v[0]["message_tr"]

    def test_rule5_no_violation(self):
        # Son 3'ten yalnız 1'i 2σ dışında → ihlal yok.
        assert rule_5([100.0, 102.5, 101.0], 100.0, 1.0) == []
        # Karşı taraflar (1 üst + 1 alt) → aynı taraf koşulu bozulur.
        assert rule_5([102.5, 100.0, 97.5], 100.0, 1.0) == []

    def test_rule6_violation(self):
        # Kural 6: son 5 noktadan 4'ü 1σ (101) üstünde.
        v = rule_6([101.5, 101.5, 101.5, 101.5, 100.0], 100.0, 1.0)
        assert len(v) == 1 and v[0]["index"] == 4
        assert "1-sigma" in v[0]["message_tr"]

    def test_rule6_no_violation(self):
        # Son 5'ten yalnız 3'ü 1σ dışında → ihlal yok.
        assert rule_6([101.5, 101.5, 101.5, 100.0, 100.0], 100.0, 1.0) == []

    def test_rule7_violation(self):
        # Kural 7: 15 nokta tamamı 1σ bandı içinde (stratifikasyon).
        v = rule_7([100.5] * 15, 100.0, 1.0)
        assert len(v) == 1 and v[0]["index"] == 14
        assert "stratifikasyon" in v[0]["message_tr"]

    def test_rule7_no_violation(self):
        # 15 noktadan biri bandın dışında → ihlal yok.
        assert rule_7([100.5] * 14 + [102.0], 100.0, 1.0) == []

    def test_rule8_violation(self):
        # Kural 8: 8 nokta tamamı 1σ bandı DIŞINDA (bimodal).
        v = rule_8([102.0] * 8, 100.0, 1.0)
        assert len(v) == 1 and v[0]["index"] == 7
        assert "bimodal" in v[0]["message_tr"]

    def test_rule8_no_violation(self):
        # 8 noktadan biri bandın içinde → ihlal yok.
        assert rule_8([102.0] * 7 + [100.5], 100.0, 1.0) == []

    def test_rules_not_applied_on_mr_chart(self):
        # R/S/MR kartlarında Kural 2-8 uygulanmaz (run-rules.md §3 matris).
        rr = check_nelson_rules(
            [101.0] * 12, 100.0, 1.0, chart_type="IMR_MR"
        )
        assert rr["violations"] == []

    def test_zero_sigma_only_rule1(self):
        # σ=0 → yalnızca Kural 1 değerlendirilir, diğerleri atlanır ve
        # uyarı verilir (run-rules.md §5).
        rr = check_nelson_rules([5.0] * 20, 5.0, 0.0)
        assert rr["violations"] == []
        assert any("sigma_within = 0" in w for w in rr["warnings"])

    def test_stage_boundary_resets_window(self):
        # 9 nokta aynı tarafta AMA iki aşamaya bölünüyor → pencere aşama
        # sınırını geçemez → Kural 2 ihlali yok (run-rules.md §5).
        vals = [101.0] * 9
        stages = ["S1"] * 5 + ["S2"] * 4
        rr = check_nelson_rules(vals, 100.0, 1.0, stages=stages)
        rule2 = [v for v in rr["violations"] if v["rule"] == 2]
        assert rule2 == []

    def test_summary_process_stable_definition(self):
        # process_stable = critical ihlal YOKSA true (run-rules.md §6);
        # warning seviyesi sinyal kararsızlık sayılmaz.
        # Seri: (0.5, 0.3, -0.4) deseni ×5 → 15 nokta, tamamı 1σ bandı
        # içinde (Kural 7, warning); en fazla 2 nokta aynı tarafta
        # (Kural 2 tetiklenmez), desen tekrarlı (Kural 4 tetiklenmez).
        vals = [100.5, 100.3, 99.6] * 5
        rr = check_nelson_rules(vals, 100.0, 1.0)
        assert rr["summary"]["warning_count"] > 0
        assert rr["summary"]["critical_count"] == 0
        assert rr["summary"]["process_stable"] is True


# ================================================================= #
# 6. Yeterlilik — capability.md
# ================================================================= #


class TestCapability:
    """Cp/Cpk within, Pp/Ppk overall, normallik akışı, bootstrap."""

    @staticmethod
    def _normal_dataset(seed=2, n=125, mean=50.0, sd=2.0):
        # Seed=2 ile AD p = 0.941 → normal kabul (dağılım sabit).
        return np.random.default_rng(seed).normal(mean, sd, n)

    def test_capability_normal_hand_computed(self):
        # Veri: seed=2, N(50, 2), n=125, subgroup_size=5 (25 alt grup).
        # El yolu:
        #   R̄ = alt grup aralıklarının ortalaması; σ_within = R̄/d2(5)
        #        = R̄/2.326  (capability.md §1.2 — Cp/Cpk within)
        #   σ_overall = std(veri, ddof=1)  (Pp/Ppk overall)
        #   Cp = (USL-LSL)/(6σw); Cpk = min(Cpu, Cpl)
        #   Pp = (USL-LSL)/(6σo); Ppk = min ile overall
        #   Cpm = (USL-LSL)/(6·√(σw² + (X̄-T)²)), T = (44+56)/2 = 50
        #   PPM = 1e6·[Φ((44-X̄)/σw) + 1 - Φ((56-X̄)/σw)]
        data = self._normal_dataset()
        r = capability_analysis(data, usl=56.0, lsl=44.0, subgroup_size=5)
        cap = r["capability"]

        subs = [data[i * 5 : (i + 1) * 5] for i in range(25)]
        rbar = float(np.mean([np.max(s) - np.min(s) for s in subs]))
        sw = rbar / 2.326
        mean = float(np.mean(data))
        so = float(np.std(data, ddof=1))

        assert r["distribution_fit"] == "normal"
        assert cap["sigma"]["within"] == pytest.approx(sw)
        assert cap["sigma"]["overall"] == pytest.approx(so)
        assert cap["sigma"]["within_method"] == "Rbar_d2"
        assert cap["indices"]["cp"] == pytest.approx(12.0 / (6 * sw))
        assert cap["indices"]["cpk"] == pytest.approx(
            min((56 - mean) / (3 * sw), (mean - 44) / (3 * sw))
        )
        assert cap["indices"]["pp"] == pytest.approx(12.0 / (6 * so))
        assert cap["indices"]["ppk"] == pytest.approx(
            min((56 - mean) / (3 * so), (mean - 44) / (3 * so))
        )
        assert cap["indices"]["cpm"] == pytest.approx(
            12.0 / (6 * np.sqrt(sw**2 + (mean - 50.0) ** 2))
        )
        expected_ppm = 1e6 * (
            sps.norm.cdf((44 - mean) / sw) + 1 - sps.norm.cdf((56 - mean) / sw)
        )
        assert cap["ppm"]["expected"] == pytest.approx(expected_ppm)
        assert cap["ppm"]["observed"] == pytest.approx(0.0)  # spec içinde
        assert cap["ppm"]["dpmo"] == pytest.approx(expected_ppm)

    def test_capability_sigma_zero(self):
        # Sabit veri — capability.md §5: Cp/Cpk = null + uyarı,
        # PPM Expected = 0.
        r = capability_analysis([5.0] * 30, usl=6.0, lsl=4.0)
        cap = r["capability"]
        assert cap["indices"]["cpk"] is None
        assert cap["indices"]["cp"] is None
        assert cap["ppm"]["expected"] == 0.0
        assert any("varyansı sıfır" in w for w in r["warnings"])

    def test_capability_usl_less_than_lsl_raises(self):
        # capability.md §1.1: "USL must be greater than LSL" hatası.
        with pytest.raises(ValueError, match="USL must be greater than LSL"):
            capability_analysis([1.0, 2.0, 3.0], usl=5.0, lsl=10.0)

    def test_capability_one_sided_usl(self):
        # Tek taraflı (sadece USL) — capability.md §1.3:
        # Cp = null, Pp = null, Cpk = (USL-X̄)/(3σw), spec_type="upper_only".
        data = self._normal_dataset(seed=7)
        r = capability_analysis(data, usl=56.0)
        cap = r["capability"]
        assert cap["spec"]["spec_type"] == "upper_only"
        assert cap["indices"]["cp"] is None
        assert cap["indices"]["pp"] is None
        subs = [data[i : i + 1] for i in range(len(data))]
        mr = np.abs(np.diff(data))
        sw = float(np.mean(mr)) / 1.128  # I-MR yolu (subgroup yok)
        mean = float(np.mean(data))
        assert cap["sigma"]["within"] == pytest.approx(sw)
        assert cap["indices"]["cpk"] == pytest.approx((56.0 - mean) / (3 * sw))
        assert "cp" not in r["scalars"]  # null → scalar'a konmaz

    def test_capability_one_sided_lsl(self):
        data = self._normal_dataset(seed=7)
        r = capability_analysis(data, lsl=44.0)
        cap = r["capability"]
        assert cap["spec"]["spec_type"] == "lower_only"
        assert cap["indices"]["cp"] is None
        mr = np.abs(np.diff(data))
        sw = float(np.mean(mr)) / 1.128
        mean = float(np.mean(data))
        assert cap["indices"]["cpk"] == pytest.approx((mean - 44.0) / (3 * sw))

    def test_capability_non_normal_flow(self):
        # Üstel veri (sağa çarpık) → AD reddi → Box-Cox/Johnson/percentil
        # yollarından biri; distribution_fit zorunlu alan (capability.md §2).
        rng = np.random.default_rng(42)
        data = rng.exponential(10.0, 200)
        r = capability_analysis(data, usl=40.0, lsl=0.1)
        assert r["distribution_fit"] in {"boxcox", "johnson", "non_normal_percentile"}
        assert r["distribution_fit"] != "normal"
        assert r["capability"]["normality"]["is_normal"] is False
        assert "distribution_fit" in r["narrative"]["params"]
        # Gözlenen PPM = veriden sayım (dönüşüm değiştirmez).
        observed = float(np.mean((np.asarray(data) > 40.0) | (np.asarray(data) < 0.1)))
        assert r["capability"]["ppm"]["observed"] == pytest.approx(observed * 1e6)

    def test_capability_bootstrap_reproducible(self):
        # Bootstrap 2000, sabit seed → aynı girdi aynı sonuç
        # (capability.md §4.2 V1: deterministik seed zorunlu).
        data = self._normal_dataset()
        r1 = capability_analysis(data, usl=56.0, lsl=44.0, subgroup_size=5)
        r2 = capability_analysis(data, usl=56.0, lsl=44.0, subgroup_size=5)
        assert r1["capability"]["indices"]["cpk_lower_confidence"] == (
            r2["capability"]["indices"]["cpk_lower_confidence"]
        )
        # Alt güven sınırı Cpk'nın altında olmalı.
        assert (
            r1["capability"]["indices"]["cpk_lower_confidence"]
            <= r1["capability"]["indices"]["cpk"]
        )
        assert r1["capability"]["indices"]["confidence_method"] == "bootstrap"

    def test_capability_ppk_gt_cpk_warning(self):
        # Alt grup içi anti-korelasyon: (x, 20-x) çiftleri, x ~ N(10, .05).
        # R̄ = 2·E|x-10| → σw = R̄/1.128 ≈ 0.0707; σ_overall ≈ 0.05.
        # σ_overall < σ_within → Ppk > Cpk → uyarı (capability.md §5).
        rng = np.random.default_rng(11)
        x = rng.normal(10.0, 0.05, 60)
        data = [[float(xi), 20.0 - float(xi)] for xi in x]
        r = capability_analysis(data, usl=10.5, lsl=9.5)
        cap = r["capability"]
        if cap["indices"]["cpk"] is not None and cap["indices"]["ppk"] is not None:
            assert any("Ppk" in w and "Cpk" in w for w in r["warnings"])

    def test_capability_threshold_assessment(self):
        # Eşikler (capability.md §3): <1.00 inadequate, 1.00-1.33 marginal,
        # 1.33-1.67 adequate, ≥1.67 excellent — üç farklı bant örnekleri.
        cases = [
            (self._normal_dataset(seed=2, sd=0.5), 56.0, 44.0, "excellent"),
            (self._normal_dataset(seed=2, sd=1.4), 56.0, 44.0, "adequate"),
            (self._normal_dataset(seed=2, sd=3.0), 54.0, 46.0, "inadequate"),
        ]
        seen_bands = set()
        for data, usl, lsl, expected_band in cases:
            r = capability_analysis(data, usl=usl, lsl=lsl, subgroup_size=5)
            cpk = r["capability"]["indices"]["cpk"]
            band = (
                "inadequate" if cpk < 1.00
                else "marginal" if cpk < 1.33
                else "adequate" if cpk < 1.67
                else "excellent"
            )
            assert r["capability"]["assessment"]["general"] == band
            assert band == expected_band
            seen_bands.add(band)
        assert len(seen_bands) >= 3  # üç farklı bant kapsandı

    def test_capability_small_n_warning(self):
        # N < 30 → "Veri yetersiz" uyarısı (capability.md §5).
        data = self._normal_dataset(seed=3, n=25)
        r = capability_analysis(data, usl=60.0, lsl=40.0)
        assert any("Veri yetersiz" in w for w in r["warnings"])

    def test_capability_imr_within_sigma(self):
        # subgroup_size yok → I-MR yolu: σ_within = MR̄/1.128
        # (capability.md §8 adım 2).
        data = self._normal_dataset(seed=5)
        r = capability_analysis(data, usl=56.0, lsl=44.0)
        mr = np.abs(np.diff(data))
        assert r["capability"]["sigma"]["within"] == pytest.approx(
            float(np.mean(mr)) / 1.128
        )
        assert r["capability"]["sigma"]["within_method"] == "MRbar_d2"


# ================================================================= #
# 7. Kalite Panosu — quality-dashboard.md §3.6 karar mantığı
# ================================================================= #


class TestQualityDashboard:
    """Karar kutusu: UNSTABLE → STABLE_CAPABLE → STABLE_NOT_CAPABLE."""

    def test_dashboard_unstable(self):
        # Veride spike → Nelson Kural 1 (critical) → UNSTABLE.
        # Yeterlilik HESAPLANMAZ (quality-dashboard.md §3.6.1 adım 2;
        # "kararsız süreçte Cpk hesaplayıp yetersiz demek SPC kurallarına
        # aykırıdır" — 00-index.md).
        data = list(np.random.default_rng(2).normal(50, 2.0, 125))
        data[60] = 70.0
        d = quality_dashboard(data, usl=62.0, lsl=38.0, subgroup_size=5)
        assert d["decision"]["decision"] == "UNSTABLE"
        assert d["decision"]["process_stable"] is False
        assert d["decision"]["cpk_value"] is None
        assert "hesaplanmadı" in d["dashboard"]["capability"]["assessment"]["message_tr"]
        assert d["decision"]["icon"] == "🔴"

    def test_dashboard_stable_capable(self):
        # Dar süreç, geniş spec → kararlı + Cpk ≥ 1.33 → STABLE_CAPABLE.
        data = np.random.default_rng(2).normal(50, 0.5, 125)
        d = quality_dashboard(data, usl=56.0, lsl=44.0, subgroup_size=5)
        assert d["decision"]["decision"] == "STABLE_CAPABLE"
        assert d["decision"]["process_capable"] is True
        assert d["decision"]["cpk_value"] >= 1.33
        assert d["decision"]["icon"] == "🟢"

    def test_dashboard_stable_not_capable(self):
        # Geniş süreç, dar spec → kararlı ama Cpk < hedef.
        data = np.random.default_rng(2).normal(50, 3.0, 125)
        d = quality_dashboard(data, usl=54.0, lsl=46.0, subgroup_size=5)
        assert d["decision"]["decision"] == "STABLE_NOT_CAPABLE"
        assert d["decision"]["process_capable"] is False
        assert d["decision"]["cpk_value"] < 1.33
        assert d["decision"]["icon"] == "🟡"

    def test_dashboard_target_profiles(self):
        # Aynı veri: genel (1.33) yeterli, otomotiv (1.67) hedefi altında
        # kalabilir → profil kararları değiştirir (00-index.md eşikler).
        rng = np.random.default_rng(9)
        data = rng.normal(50, 1.15, 125)
        d_general = quality_dashboard(data, usl=56, lsl=44, subgroup_size=5,
                                      target_profile="general")
        d_auto = quality_dashboard(data, usl=56, lsl=44, subgroup_size=5,
                                   target_profile="automotive")
        assert d_general["decision"]["target_used"] == 1.33
        assert d_auto["decision"]["target_used"] == 1.67
        cpk = d_general["decision"]["cpk_value"]
        # Cpk banda göre kontrol: 1.33-1.67 arasıysa kararlar farklı olmalı.
        if cpk is not None and 1.33 <= cpk < 1.67:
            assert d_general["decision"]["decision"] == "STABLE_CAPABLE"
            assert d_auto["decision"]["decision"] == "STABLE_NOT_CAPABLE"

    def test_dashboard_six_components(self):
        # Altı bileşen tek sözlükte (quality-dashboard.md §1).
        data = np.random.default_rng(2).normal(50, 0.5, 125)
        d = quality_dashboard(data, usl=56.0, lsl=44.0, subgroup_size=5)
        for key in ["chart", "capability", "run_rules", "histogram",
                    "qq_plot", "trend", "decision"]:
            assert key in d["dashboard"], f"Bileşen eksik: {key}"
        # Q-Q noktaları N adet, referans çizgi mevcut.
        assert len(d["dashboard"]["qq_plot"]["points"]) == 125
        assert "slope" in d["dashboard"]["qq_plot"]["reference_line"]
        # Trend penceresi varsayılan 25.
        assert len(d["dashboard"]["trend"]["points"]) == 25

    def test_dashboard_auto_chart_type(self):
        # n=1 → IMR; subgroup_size=5 → XBAR_R (quality-dashboard.md §3.1).
        data = np.random.default_rng(2).normal(50, 0.5, 60)
        d1 = quality_dashboard(data, usl=56.0, lsl=44.0)
        assert d1["dashboard"]["chart"]["chart_type"] == "IMR"
        d2 = quality_dashboard(data, usl=56.0, lsl=44.0, subgroup_size=5)
        assert d2["dashboard"]["chart"]["chart_type"] == "XBAR_R"

    def test_dashboard_invalid_profile(self):
        with pytest.raises(ValueError, match="target_profile"):
            quality_dashboard([1.0, 2.0, 3.0], target_profile="space")

    def test_imr_single_point_stages_no_crash(self):
        # Her aşamada tek gözlem → MR noktası yok, kural kontrolü atlanır.
        r = imr_chart([5.0, 6.0, 7.0], stage=["S1", "S2", "S3"])
        assert len(r["chart"]["stages"]) == 3
        assert r["violations"] == []

    def test_numpy_2d_array_input(self):
        # 2B numpy dizisi: satırlar alt grup; liste girdisiyle aynı sonuç.
        arr = np.array([[10, 12], [11, 13], [9, 11], [12, 10]])
        r_arr = xbar_r_chart(arr)
        r_lst = xbar_r_chart([[10, 12], [11, 13], [9, 11], [12, 10]])
        assert r_arr["scalars"]["ucl"]["value"] == pytest.approx(
            r_lst["scalars"]["ucl"]["value"]
        )
        cap = capability_analysis(arr, usl=20.0, lsl=4.0)
        assert cap["capability"]["indices"]["cpk"] is not None
        d = quality_dashboard(arr, usl=20.0, lsl=4.0)
        assert d["decision"]["decision"] in {
            "STABLE_CAPABLE", "STABLE_NOT_CAPABLE", "UNSTABLE",
        }

    def test_boxcox_scale_consistency(self):
        # Dönüşüm yolunda Cpk DÖNÜŞÜM ÖLÇEĞİNDE hesaplanmalı (karışık
        # ölçek yok) — elle aynı dönüşümle doğrulanır (capability.md §2.1).
        from analyses.spc.capability import _boxcox_apply, _boxcox_transform

        rng = np.random.default_rng(42)
        data = rng.exponential(10.0, 200)
        r = capability_analysis(data, usl=40.0, lsl=0.1)
        if r["distribution_fit"] == "boxcox":
            lam = r["capability"]["normality"]["boxcox_lambda"]
            shift = r["capability"]["normality"]["boxcox_shift"]
            z = (np.asarray(data) + shift)
            z = np.log(z) if abs(lam) < 1e-12 else (np.power(z, lam) - 1.0) / lam
            wu = float(_boxcox_apply(np.array([40.0]), lam, shift)[0])
            wl = float(_boxcox_apply(np.array([0.1]), lam, shift)[0])
            sw = float(np.mean(np.abs(np.diff(z)))) / 1.128
            mean_t = float(np.mean(z))
            expected = min((wu - mean_t) / (3 * sw), (mean_t - wl) / (3 * sw))
            assert r["capability"]["indices"]["cpk"] == pytest.approx(expected)


# ================================================================= #
# 8. Pareto ve Koşu Grafiği — pareto-run-chart.md
# ================================================================= #


class TestPareto:
    """Sıralama, kümülatif %, %80 eşiği, %5 birleştirme."""

    def test_pareto_basic(self):
        # counts [50,30,10,5,3,2], toplam 100.
        # Sıralama: A(50) B(30) C(10) D(5) E(3) F(2).
        # Kümülatif: 50, 80, 90, 95, 98, 100.
        # %80 eşiği: B'de geçilir → vital_few = 2 (A, B).
        # %5 birleştirme (V1: count < 5): E ve F → "Diğer" (5 adet).
        r = pareto_analysis([
            {"category": "A", "count": 50},
            {"category": "B", "count": 30},
            {"category": "C", "count": 10},
            {"category": "D", "count": 5},
            {"category": "E", "count": 3},
            {"category": "F", "count": 2},
        ])
        cats = r["pareto"]["categories"]
        assert [c["category"] for c in cats] == ["A", "B", "C", "D", "Diğer"]
        assert cats[0]["cum_percent"] == pytest.approx(50.0)
        assert cats[1]["cum_percent"] == pytest.approx(80.0)
        assert cats[2]["cum_percent"] == pytest.approx(90.0)
        assert r["pareto"]["vital_few_count"] == 2
        assert r["pareto"]["vital_few_categories"] == ["A", "B"]
        other = cats[-1]
        assert other["is_combined"] is True
        assert other["count"] == 5.0
        assert other["combined_categories"] == ["E", "F"]

    def test_pareto_single_category_warning(self):
        # §1.6: tek kategori → "Pareto analizi yapılamaz".
        r = pareto_analysis({"A": 10})
        assert any("Tek kategori" in w for w in r["warnings"])

    def test_pareto_zero_total_raises(self):
        # §1.6: tüm count = 0 → hata.
        with pytest.raises(ValueError, match="sıfır"):
            pareto_analysis({"A": 0, "B": 0})

    def test_pareto_alphabetical_tiebreak(self):
        # §1.6: eşit count'larda alfabetik sıralama.
        r = pareto_analysis({"B": 10, "A": 10, "C": 5})
        cats = r["pareto"]["categories"]
        assert cats[0]["category"] == "A"
        assert cats[1]["category"] == "B"

    def test_pareto_cost_based(self):
        # §1.6: cost alanı varsa count yerine cost ile sıralama.
        r = pareto_analysis(
            [{"category": "A", "count": 10, "cost": 500},
             {"category": "B", "count": 50, "cost": 100}],
            value_field="cost",
        )
        assert r["pareto"]["categories"][0]["category"] == "A"
        assert r["pareto"]["value_type"] == "cost"


class TestRunChart:
    """Medyan, koşu sayısı, koşu testi, trend testi."""

    def test_run_chart_alternating_cycle(self):
        # [1,3]×10: medyan=2; tüm noktalar belli ki medyan dışı ve
        # dönüşümlü → her nokta yeni koşu → runs=20.
        # n_a=n_b=10 → E(R) = 2·10·10/20 + 1 = 11.
        # Var(R) = (11-1)(11-2)/19 = 90/19 = 4.7368 → std = 2.1764.
        # z = (20-11)/2.1764 = 4.135 → p < 0.05, runs > E(R) → ÇEVRİM.
        rc = run_chart([1, 3] * 10)
        payload = rc["run_chart"]
        assert payload["median"] == 2.0
        assert payload["runs"] == 20
        assert payload["expected_runs"] == pytest.approx(11.0)
        assert payload["z_score"] == pytest.approx(9.0 / np.sqrt(90.0 / 19.0))
        assert payload["p_value_runs"] < 0.05
        assert payload["interpretation"]["runs_test"] == "cycle"

    def test_run_chart_increasing_trend(self):
        # 1..20 rampası → linregress eğimi 1.0, p < 0.05 → artan trend.
        rc = run_chart(list(range(1, 21)))
        payload = rc["run_chart"]
        assert payload["trend_slope"] == pytest.approx(1.0)
        assert payload["trend_p_value"] < 0.05
        assert payload["interpretation"]["trend_test"] == "increasing"

    def test_run_chart_insufficient_data(self):
        # n < 10 → koşu testi yapılamaz, p_value_runs = null (§2.7).
        rc = run_chart([1, 2, 3, 4, 5])
        payload = rc["run_chart"]
        assert payload["p_value_runs"] is None
        assert payload["interpretation"]["runs_test"] == "insufficient_data"
        assert any("yetersiz veri" in w for w in rc["warnings"])

    def test_run_chart_constant_data(self):
        # Sabit veri → "Sabit veri" uyarısı (§2.7).
        rc = run_chart([5.0] * 12)
        assert any("Sabit veri" in w for w in rc["warnings"])
        assert rc["run_chart"]["runs"] == 0

    def test_run_chart_median_equal_breaks_run(self):
        # Medyan'a eşit nokta koşuyu keser, sayılmaz (§2.3).
        # [1, 3, 2, 1, 3]: medyan=2; nokta 2 eşit → koşular: [1],[3],—,[1],[3]
        rc = run_chart([1, 3, 2, 1, 3])
        assert rc["run_chart"]["runs"] == 4
        assert rc["run_chart"]["n_above"] == 2
        assert rc["run_chart"]["n_below"] == 2


# ================================================================= #
# 9. AnalysisResult şema uyumu — packages/contracts/AnalysisResult.json
# ================================================================= #


class TestSchemaCompliance:
    """Tüm analizler ortak çıktı sözleşmesini döndürmelidir."""

    ANALYSES = [
        lambda: imr_chart([10, 12] * 5),
        lambda: xbar_r_chart([[10, 12], [11, 13], [9, 11], [12, 10]]),
        lambda: xbar_s_chart([[10, 12, 10, 12, 10, 12, 10, 12]] * 2),
        lambda: p_chart([2, 1, 3], [100, 100, 100]),
        lambda: np_chart([3, 1, 4], [100, 100, 100]),
        lambda: c_chart([5, 7, 4]),
        lambda: u_chart([12, 8], [500, 400]),
        lambda: capability_analysis(
            np.random.default_rng(2).normal(50, 2, 125), 56, 44, 5
        ),
        lambda: pareto_analysis({"A": 10, "B": 5, "C": 1}),
        lambda: run_chart([1, 3] * 10),
    ]

    @pytest.mark.parametrize("make", ANALYSES, ids=[
        "imr", "xbar_r", "xbar_s", "p", "np", "c", "u",
        "capability", "pareto", "run_chart",
    ])
    def test_common_keys(self, make):
        # Zorunlu içerik anahtarları: scalars, tables, graphs, warnings.
        r = make()
        for key in ("scalars", "tables", "graphs", "warnings"):
            assert key in r, f"{key} eksik"
        # scalars: value (sayı) + label_tr (metin).
        for k, v in r["scalars"].items():
            assert isinstance(v["value"], (int, float))
            assert isinstance(v["label_tr"], str) and v["label_tr"]
        # tables: id, title_tr, columns (key/label_tr/type), rows.
        for t in r["tables"]:
            assert t["id"] and t["title_tr"]
            for col in t["columns"]:
                assert col["key"] and col["label_tr"] and col["type"]
            assert isinstance(t["rows"], list)
        # graphs: id, type, spec.
        for g in r["graphs"]:
            assert g["id"] and g["type"] and isinstance(g["spec"], dict)

    @pytest.mark.parametrize("make", ANALYSES, ids=[
        "imr", "xbar_r", "xbar_s", "p", "np", "c", "u",
        "capability", "pareto", "run_chart",
    ])
    def test_json_serializable(self, make):
        # Sonuçlar JSON'a serileştirilebilir olmalı (API sözleşmesi).
        r = make()
        text = json.dumps(r, ensure_ascii=False, allow_nan=False)
        assert len(text) > 0

    def test_dashboard_json_serializable(self):
        data = np.random.default_rng(2).normal(50, 0.5, 125)
        d = quality_dashboard(data, usl=56.0, lsl=44.0, subgroup_size=5)
        json.dumps(d, ensure_ascii=False, allow_nan=False)

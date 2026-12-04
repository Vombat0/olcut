"""OLS regresyon motoru için bağımsız formül ve tanı testleri."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analyses.basic import regression_analysis


SAMPLES_DIR = Path(__file__).resolve().parents[4] / "samples"
GERILIM_CSV = SAMPLES_DIR / "gerilim_dayanim.csv"


def _rows(result, table_id):
    return next(t for t in result["tables"] if t["id"] == table_id)["rows"]


def _value(result, key):
    return result["scalars"][key]["value"]


def _check(result, check_id):
    return next(c for c in result["checks"] if c["check"] == check_id)


def _small_data():
    x1 = np.arange(1.0, 9.0)
    x2 = np.array([2.0, 1.0, 4.0, 3.0, 6.0, 5.0, 8.0, 7.0])
    noise = np.array([0.4, -0.7, 0.2, 0.9, -0.3, 0.6, -0.8, 0.1])
    y = 4.0 + 2.0 * x1 - 1.5 * x2 + noise
    return y, np.column_stack([x1, x2])


def test_golden_small_sample_matches_normal_equations():
    """n=8 golden: katsayı/SE/R²/S, bağımsız normal denklem çözümüyle aynı."""
    y, predictors = _small_data()
    result = regression_analysis(y, predictors, ["x1", "x2"])

    design = np.column_stack([np.ones(y.size), predictors])
    beta = np.linalg.solve(design.T @ design, design.T @ y)
    residual = y - design @ beta
    df_error = y.size - design.shape[1]
    sse = float(residual @ residual)
    mse = sse / df_error
    covariance = mse * np.linalg.inv(design.T @ design)
    se = np.sqrt(np.diag(covariance))
    sst = float(np.sum((y - y.mean()) ** 2))
    expected_r2 = 1.0 - sse / sst

    rows = _rows(result, "katsayilar")
    np.testing.assert_allclose([r["beta"] for r in rows], beta, rtol=1e-10, atol=0)
    np.testing.assert_allclose([r["se"] for r in rows], se, rtol=1e-10, atol=0)
    assert _value(result, "r2") == pytest.approx(expected_r2, rel=1e-10)
    assert _value(result, "s") == pytest.approx(np.sqrt(mse), rel=1e-10)


def test_ols_identities_and_press_leverage():
    y, predictors = _small_data()
    result = regression_analysis(y, predictors, ["x1", "x2"])
    n, p = y.shape[0], predictors.shape[1]

    assert _value(result, "sst") == pytest.approx(
        _value(result, "ssr") + _value(result, "sse"), rel=1e-12, abs=1e-12
    )
    order_graph = next(g for g in result["graphs"] if g["type"] == "residual_order")
    residuals = np.array([point["y"] for point in order_graph["spec"]["points"]])
    assert residuals.sum() == pytest.approx(0.0, abs=1e-10)

    design = np.column_stack([np.ones(n), predictors])
    leverage = np.sum(design * (design @ np.linalg.inv(design.T @ design)), axis=1)
    assert leverage.sum() == pytest.approx(p + 1, rel=1e-8)
    press = float(np.sum((residuals / (1.0 - leverage)) ** 2))
    assert _value(result, "press") == pytest.approx(press, rel=1e-8)
    assert _value(result, "r2_pred") == pytest.approx(
        1.0 - press / _value(result, "sst"), rel=1e-8
    )


def test_vif_matches_two_predictor_correlation_formula():
    rng = np.random.default_rng(19)
    x1 = rng.normal(size=80)
    noise = rng.normal(scale=0.08, size=80)
    x2 = x1 + noise
    y = 3.0 + x1 - 0.5 * x2 + rng.normal(size=80)
    correlated = regression_analysis(y, np.column_stack([x1, x2]), ["x1", "x2"])
    expected_vif = 1.0 / (1.0 - np.corrcoef(x1, x2)[0, 1] ** 2)

    vifs = [r["vif"] for r in _rows(correlated, "katsayilar")[1:]]
    assert expected_vif > 5.0
    assert all(v > 5.0 for v in vifs)
    np.testing.assert_allclose(vifs, [expected_vif, expected_vif], rtol=1e-8)
    assert _check(correlated, "reg_coklu_baginti")["status"] in {"warn", "fail"}

    independent_x2 = rng.normal(size=80)
    independent = regression_analysis(
        y, np.column_stack([x1, independent_x2]), ["x1", "x2"]
    )
    independent_vifs = [r["vif"] for r in _rows(independent, "katsayilar")[1:]]
    assert all(abs(v - 1.0) < 0.2 for v in independent_vifs)
    assert _check(independent, "reg_coklu_baginti")["status"] == "pass"


def test_listwise_cleaning_diagnostics_and_json_safety():
    y, predictors = _small_data()
    y = np.concatenate([y, [np.nan]])
    predictors = np.vstack([predictors, [[9.0, 9.0]]])
    result = regression_analysis(y, predictors, ["x1", "x2"])

    assert _value(result, "n_raw") == 9
    assert _value(result, "n") == 8
    assert _value(result, "n_dropped") == 1
    assert _check(result, "reg_veri_hacmi")["status"] == "warn"
    assert any("1 eksik/geçersiz satır" in warning for warning in result["warnings"])
    assert {c["check"] for c in result["checks"]} == {
        "reg_normallik", "reg_baguszluk", "reg_esit_varyans",
        "reg_model_anlami", "reg_coklu_baginti", "reg_veri_hacmi",
    }
    assert result["report_card"]["status"] in {"ok", "caution", "risk"}
    assert result["decision"] is None
    json.dumps(result, allow_nan=False, ensure_ascii=False)


def test_residual_graph_specs_use_existing_and_new_contracts():
    y, predictors = _small_data()
    result = regression_analysis(y, predictors, ["x1", "x2"])
    by_type = {graph["type"]: graph for graph in result["graphs"]}

    assert set(by_type) == {
        "residual_fitted", "residual_order", "histogram", "qq_plot"
    }
    fitted = by_type["residual_fitted"]["spec"]
    assert fitted["ref_line"] == 0
    assert len(fitted["fitted"]) == y.size
    assert set(fitted["fitted"][0]) == {"x", "y"}
    assert by_type["residual_order"]["spec"]["ref_line"] == 0
    assert by_type["residual_fitted"]["title_tr"] == "Artık vs Uygun Değer"
    assert by_type["residual_order"]["title_tr"] == "Artıkların Sıra Diyagramı"
    assert by_type["histogram"]["spec"]["bins"]
    assert len(by_type["qq_plot"]["spec"]["points"]) == y.size


def test_invalid_designs_raise_turkish_errors():
    y, predictors = _small_data()
    with pytest.raises(ValueError, match="sabit"):
        regression_analysis(y, np.column_stack([predictors[:, 0], np.ones(8)]))
    with pytest.raises(ValueError, match="doğrusal bağımlı"):
        regression_analysis(y, np.column_stack([predictors[:, 0], 2 * predictors[:, 0]]))
    with pytest.raises(ValueError, match="yeterli gözlem"):
        regression_analysis(y[:3], predictors[:3])


def test_single_predictor_is_supported_with_warning():
    y, predictors = _small_data()
    result = regression_analysis(y, predictors[:, 0], "gerilim")
    assert _value(result, "p") == 1
    assert _rows(result, "katsayilar")[1]["terim"] == "gerilim"
    assert _rows(result, "katsayilar")[1]["vif"] == 1.0
    assert any("Tek predikör" in warning for warning in result["warnings"])


def test_sample_csv_end_to_end():
    """samples/gerilim_dayanim.csv: R²>0.9, iki predikör p<0.001, grafik+kontrol dolu."""
    assert GERILIM_CSV.exists(), f"Örnek dosya yok: {GERILIM_CSV}"
    df = pd.read_csv(GERILIM_CSV, sep=";")
    assert list(df.columns) == ["gerilim", "sicaklik", "dayanim"]
    assert len(df) == 60

    result = regression_analysis(
        df["dayanim"].to_numpy(dtype=float),
        df[["gerilim", "sicaklik"]].to_numpy(dtype=float),
        ["gerilim", "sicaklik"],
    )

    assert _value(result, "n") == 60
    assert _value(result, "n_dropped") == 0
    assert _value(result, "r2") > 0.9
    assert _value(result, "f_p_value") < 0.001

    rows = _rows(result, "katsayilar")
    assert rows[1]["terim"] == "gerilim" and rows[1]["p"] < 0.001
    assert rows[2]["terim"] == "sicaklik" and rows[2]["p"] < 0.001
    # Gerçek katsayılara yakın: −1.4 ve 0.8 (üretim tarifi).
    assert rows[1]["beta"] == pytest.approx(-1.4, abs=0.1)
    assert rows[2]["beta"] == pytest.approx(0.8, abs=0.1)

    graph_types = {g["type"] for g in result["graphs"]}
    assert {"residual_fitted", "residual_order", "histogram", "qq_plot"} <= graph_types
    fitted_spec = next(g for g in result["graphs"] if g["type"] == "residual_fitted")["spec"]
    assert len(fitted_spec["fitted"]) == 60
    order_spec = next(g for g in result["graphs"] if g["type"] == "residual_order")["spec"]
    assert len(order_spec["points"]) == 60

    checks = {c["check"]: c for c in result["checks"]}
    assert set(checks) == {
        "reg_normallik", "reg_baguszluk", "reg_esit_varyans",
        "reg_model_anlami", "reg_coklu_baginti", "reg_veri_hacmi",
    }
    for check in checks.values():
        assert check["status"] in {"pass", "warn", "fail"}
        assert check["message_tr"]
    assert checks["reg_model_anlami"]["status"] == "pass"
    assert checks["reg_veri_hacmi"]["status"] == "pass"  # n=60 ≥ 10·(p+1)=30

    paragraphs = result["narrative"]["paragraphs_tr"]
    assert 2 <= len(paragraphs) <= 3
    assert all(paragraph.strip() for paragraph in paragraphs)
    json.dumps(result, allow_nan=False, ensure_ascii=False)

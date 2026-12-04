"""Ölçüt — Analiz API uçları testleri (sözleşme v1 §2–§3).

Dataset'ler HTTP yükleme olmadan doğrudan store'a konur:
``store.put_dataset(from_pandas_df(df))``.
"""

import numpy as np
import pandas as pd
from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api import analyses
from api.graphs import to_ui_graph
from api.storage import store
from data.dataset import from_pandas_df

app = FastAPI()
app.include_router(analyses.router, prefix="/api")
client = TestClient(app)

_RNG = np.random.default_rng(42)
NORMAL = _RNG.normal(10.0, 0.8, 30)  # 30 ölçüm, USL=12 / LSL=8'e göre yeterli


def _put_dataset(**cols) -> str:
    return store.put_dataset(from_pandas_df(pd.DataFrame(cols), source_name="test.csv"))


def _run(dataset_id: str, analysis_id: str, **params):
    return client.post(
        "/api/analyses",
        json={"dataset_id": dataset_id, "analysis_id": analysis_id, "params": params},
    )


# --------------------------------------------------------------------------- #
# Katalog
# --------------------------------------------------------------------------- #


def test_catalog_four_categories_sixteen_analyses():
    r = client.get("/api/analyses/catalog")
    assert r.status_code == 200
    cats = r.json()["categories"]
    assert {c["id"] for c in cats} == {"spc", "capability", "basic", "msa"}
    assert sum(len(c["analyses"]) for c in cats) == 16
    for cat in cats:
        assert cat["name_tr"]
        for a in cat["analyses"]:
            assert {"id", "name_tr", "description_tr", "requires", "optional"} <= set(a)

    # spc kategorisi: nitel kartlar (P/NP/C/U), X̄-S ve Pareto eklendi
    spc_cat = next(c for c in cats if c["id"] == "spc")
    spc_ids = [a["id"] for a in spc_cat["analyses"]]
    assert {"imr_chart", "xbar_r_chart", "xbar_s_chart", "p_chart", "np_chart",
            "c_chart", "u_chart", "quality_dashboard", "pareto"} == set(spc_ids)
    by_id = {a["id"] for a in spc_cat["analyses"]}
    assert "xbar_s_chart" in by_id
    spc_by_id = {a["id"]: a for a in spc_cat["analyses"]}
    assert spc_by_id["xbar_s_chart"]["requires"] == ["value_column", "subgroup_size"]
    assert spc_by_id["p_chart"]["requires"] == ["defectives_column", "sample_sizes_column"]
    assert spc_by_id["np_chart"]["requires"] == ["defectives_column", "sample_sizes_column"]
    assert spc_by_id["c_chart"]["requires"] == ["defects_column"]
    assert spc_by_id["u_chart"]["requires"] == ["defects_column", "sample_sizes_column"]
    assert spc_by_id["pareto"]["requires"] == ["category_column", "value_column"]
    assert spc_by_id["pareto"]["name_tr"] == "Pareto Analizi"

    # basic kategorisi: regresyon eklendi
    basic_cat = next(c for c in cats if c["id"] == "basic")
    basic_by_id = {a["id"]: a for a in basic_cat["analyses"]}
    assert set(basic_by_id) == {"descriptive", "normality", "two_sample_t",
                                "one_way_anova", "regression"}
    assert basic_by_id["regression"]["name_tr"] == "Regresyon Analizi"
    assert basic_by_id["regression"]["requires"] == ["response_column", "predictor_columns"]
    assert basic_by_id["regression"]["optional"] == []

    # msa kategorisi ve gage_rr analizi doğrula
    msa_cat = next(c for c in cats if c["id"] == "msa")
    assert msa_cat["name_tr"] == "Ölçüm Sistemleri Analizi"
    assert len(msa_cat["analyses"]) == 1
    gage = msa_cat["analyses"][0]
    assert gage["id"] == "gage_rr"
    assert gage["requires"] == ["part_column", "operator_column", "value_column"]
    assert "method" in gage["optional"]


# --------------------------------------------------------------------------- #
# POST /api/analyses — çalıştırmalar
# --------------------------------------------------------------------------- #


def test_imr_chart_run():
    ds = _put_dataset(cap=NORMAL)
    r = _run(ds, "imr_chart", value_column="cap")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["analysis_id"] == "imr_chart"
    assert body["run_id"].startswith("run_")
    assert body["decision"] is None
    graph = body["graphs"][0]
    assert graph["type"] == "control_chart"
    assert isinstance(graph["spec"]["series"], list)
    assert len(graph["spec"]["series"]) == 30
    assert isinstance(graph["spec"]["ucl"], (int, float))
    assert graph["spec"]["x_labels"][:2] == ["1", "2"]
    assert len(body["checks"]) > 0
    assert body["report_card"]["status"] in ("ok", "caution", "risk")
    assert body["report_card"]["summary_tr"]


def test_xbar_r_chart_run():
    ds = _put_dataset(cap=NORMAL)
    r = _run(ds, "xbar_r_chart", value_column="cap", subgroup_size=5)
    assert r.status_code == 200
    body = r.json()
    graph = body["graphs"][0]
    assert graph["type"] == "control_chart"
    assert len(graph["spec"]["series"]) == 6  # 30 ölçüm / 5'lik alt grup


def test_nan_values_are_dropped():
    ds_obj = from_pandas_df(pd.DataFrame({"cap": NORMAL}), source_name="t.csv")
    col = next(c for c in ds_obj.columns if c.name == "cap")
    col.values[3] = np.nan
    ds = store.put_dataset(ds_obj)
    r = _run(ds, "imr_chart", value_column="cap")
    assert r.status_code == 200
    assert len(r.json()["graphs"][0]["spec"]["series"]) == 29


def test_quality_dashboard_decision():
    ds = _put_dataset(cap=NORMAL)
    r = _run(ds, "quality_dashboard",
             value_column="cap", subgroup_size=1, usl=12.0, lsl=8.0, target=10.0)
    assert r.status_code == 200
    body = r.json()
    decision = body["decision"]
    assert decision is not None
    assert set(decision) == {
        "decision", "decision_tr", "icon", "color", "recommended_actions",
    }
    assert decision["decision"] in ("UNSTABLE", "STABLE_CAPABLE", "STABLE_NOT_CAPABLE")
    assert decision["decision_tr"].strip()
    assert isinstance(decision["recommended_actions"], list)
    assert decision["recommended_actions"]
    # spec_limits enjeksiyonu: histogram motor spec'inde spec_limits yoktu.
    hist = next(g for g in body["graphs"] if g["type"] == "histogram")
    assert hist["spec"]["spec_limits"]["usl"] == 12.0
    assert hist["spec"]["spec_limits"]["lsl"] == 8.0
    # Bilinmeyen tip olduğu gibi geçer.
    assert any(g["type"] == "qq_plot" for g in body["graphs"])


def test_capability_run_has_checks():
    ds = _put_dataset(cap=NORMAL)
    r = _run(ds, "capability", value_column="cap", usl=12.0, lsl=8.0)
    assert r.status_code == 200
    body = r.json()
    assert len(body["checks"]) > 0
    assert body["graphs"][0]["type"] == "histogram"
    assert body["graphs"][0]["spec"]["bins"]


def test_descriptive_seven_scalars_plus_n():
    ds = _put_dataset(cap=NORMAL)
    r = _run(ds, "descriptive", value_column="cap")
    assert r.status_code == 200
    body = r.json()
    scalars = body["scalars"]
    for key in ("mean", "std", "min", "max", "median", "q1", "q3"):
        assert isinstance(scalars[key], (int, float))
    assert scalars["n"] == 30
    assert body["graphs"][0]["spec"]["bins"]


SAMPLES_DIR = Path(__file__).parent.parent.parent.parent / "samples"


def test_regression_run_comma_split_predictors():
    """regression: virgül-split predikör stringi ile uçtan uca (HTTP yolu)."""
    df = pd.read_csv(SAMPLES_DIR / "gerilim_dayanim.csv", sep=";")
    ds = store.put_dataset(from_pandas_df(df, source_name="gerilim_dayanim.csv"))
    r = _run(ds, "regression",
             response_column="dayanim", predictor_columns="gerilim,sicaklik")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["analysis_id"] == "regression"
    assert body["decision"] is None
    assert body["scalars"]["n"]["value"] == 60
    assert body["scalars"]["r2"]["value"] > 0.9

    katsayilar = next(t for t in body["tables"] if t["id"] == "katsayilar")
    rows = katsayilar["rows"]
    assert [row["terim"] for row in rows] == ["Sabit", "gerilim", "sicaklik"]
    assert rows[1]["p"] < 0.001 and rows[2]["p"] < 0.001

    by_type = {g["type"]: g for g in body["graphs"]}
    assert by_type["residual_fitted"]["title_tr"] == "Artık vs Uygun Değer"
    assert by_type["residual_order"]["title_tr"] == "Artıkların Sıra Diyagramı"
    assert by_type["residual_fitted"]["spec"]["ref_line"] == 0

    assert {c["check"] for c in body["checks"]} == {
        "reg_normallik", "reg_baguszluk", "reg_esit_varyans",
        "reg_model_anlami", "reg_coklu_baginti", "reg_veri_hacmi",
    }
    assert body["report_card"]["status"] in ("ok", "caution", "risk")


def test_regression_unknown_column_returns_400():
    df = pd.read_csv(SAMPLES_DIR / "gerilim_dayanim.csv", sep=";")
    ds = store.put_dataset(from_pandas_df(df, source_name="gerilim_dayanim.csv"))
    r = _run(ds, "regression",
             response_column="dayanim", predictor_columns="gerilim,olmayan_kolon")
    assert r.status_code == 400
    err = r.json()["error"]
    assert err["code"] == "MISSING_PARAM"
    assert "olmayan_kolon" in err["message_tr"]


# --------------------------------------------------------------------------- #
# Hatalar
# --------------------------------------------------------------------------- #


def test_missing_spec_limits_param_returns_400():
    ds = _put_dataset(cap=NORMAL)
    r = _run(ds, "capability", value_column="cap")  # usl ve lsl yok
    assert r.status_code == 400
    err = r.json()["error"]
    assert err["code"] == "MISSING_PARAM"
    assert err["message_tr"]


def test_missing_value_column_returns_400():
    ds = _put_dataset(cap=NORMAL)
    r = _run(ds, "imr_chart")
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "MISSING_PARAM"


def test_unknown_dataset_returns_404():
    r = _run("ds_yokboylebirsey", "imr_chart", value_column="cap")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "DATASET_NOT_FOUND"


def test_invalid_analysis_id_returns_400():
    ds = _put_dataset(cap=NORMAL)
    r = _run(ds, "kutu_burcu", value_column="cap")
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "MISSING_PARAM"


def test_run_retrievable_by_run_id():
    ds = _put_dataset(cap=NORMAL)
    posted = _run(ds, "descriptive", value_column="cap").json()
    r = client.get(f"/api/analyses/{posted['run_id']}")
    assert r.status_code == 200
    fetched = r.json()
    assert fetched["run_id"] == posted["run_id"]
    assert fetched["scalars"] == posted["scalars"]
    missing = client.get("/api/analyses/run_yok")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "RUN_NOT_FOUND"


# --------------------------------------------------------------------------- #
# to_ui_graph birim testleri
# --------------------------------------------------------------------------- #


def _motor_chart_graph():
    """imr_chart'ın gerçek motor çıktısından birebir biçim."""

    return {
        "id": "imr_chart",
        "type": "control_chart",
        "spec": {
            "chart_type": "IMR",
            "stages": [{
                "stage_id": "S1",
                "cl": 10.37, "ucl": 12.49, "lcl": 8.24, "sigma_within": 0.45,
                "limits": [
                    {"index": 0, "value": 10.0, "cl": 10.37, "ucl": 12.49,
                     "lcl": 8.24, "violations": []},
                    {"index": 1, "value": 13.0, "cl": 10.37, "ucl": 12.49,
                     "lcl": 8.24, "violations": [
                         {"rule": 1, "index": 1, "window_start": 1,
                          "window_end": 1, "severity": "critical",
                          "message_tr": "Nokta 2: Tek nokta kontrol limitleri dışında (UCL üstünde)."},
                     ]},
                ],
            }],
            "overall": {"cl": 10.37, "ucl": 12.49, "lcl": 8.24, "sigma_within": 0.45},
        },
    }


def test_to_ui_graph_control_chart_limits_to_flat_spec():
    ui = to_ui_graph(_motor_chart_graph())
    spec = ui["spec"]
    assert ui["id"] == "imr_chart" and ui["type"] == "control_chart"
    assert spec["series"] == [10.0, 13.0]
    assert spec["x_labels"] == ["1", "2"]
    assert spec["center"] == 10.37
    assert spec["ucl"] == 12.49
    assert spec["lcl"] == 8.24
    assert spec["sigma"] == 0.45


def test_to_ui_graph_flattens_violations():
    spec = to_ui_graph(_motor_chart_graph())["spec"]
    assert spec["violations"] == [{
        "index": 1, "rule": 1,
        "label_tr": "Nokta 2: Tek nokta kontrol limitleri dışında (UCL üstünde).",
    }]


def test_to_ui_graph_flat_values_and_limits_form():
    motor = {
        "id": "i_chart", "type": "control_chart", "title_tr": "I Kartı",
        "spec": {
            "values": [9.0, 10.0],
            "limits": [
                {"index": 0, "value": 9.0, "cl": 9.5, "ucl": 11.0, "lcl": 8.0,
                 "violations": [{"rule": 2, "index": 0, "label_tr": "9 aynı taraf"}]},
            ],
        },
    }
    spec = to_ui_graph(motor)["spec"]
    assert spec["series"] == [9.0, 10.0]
    assert spec["center"] == 9.5 and spec["ucl"] == 11.0 and spec["lcl"] == 8.0
    assert spec["violations"] == [{"index": 0, "rule": 2, "label_tr": "9 aynı taraf"}]
    assert spec["sigma"] is None  # eksik alan çökmez, None kalır


def test_to_ui_graph_unknown_type_passthrough_and_empty_spec_safe():
    unknown = {"id": "unknown", "type": "unknown_type", "spec": {"a": 1}}
    assert to_ui_graph(unknown) == unknown
    empty = to_ui_graph({"id": "x", "type": "control_chart", "spec": {}})
    assert empty["spec"]["center"] is None
    assert empty["spec"]["series"] is None
    assert empty["spec"]["violations"] == []

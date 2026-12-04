"""Ölçüt — Browser API Testleri (pytest, sunucusuz)

FastAPI TestClient kullanmaz; doğrudan browser_api.dispatch'ı test eder.
"""

import base64
import json
import pytest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from browser_api import dispatch, dispatch_json


SAMPLES_DIR = Path(__file__).parent.parent.parent.parent / "samples"
TURKISH_CSV = SAMPLES_DIR / "olcumler_turkce.csv"


def _read_b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


class TestBrowserAPI:
    """browser_api.dispatch testleri."""

    def test_health(self):
        """health komutu → temel alanlar."""
        result = dispatch("health", {})
        assert result["status"] == "ok"
        assert result["service"] == "compute"
        assert result["version"] == "0.2.0"
        assert result["analyses"] == 16
        assert "timestamp" in result

    def test_catalog_sixteen_analyses(self):
        """catalog → 4 kategori, 16 analiz (regresyon eklendi)."""
        result = dispatch("catalog", {})
        cats = result["categories"]
        assert {c["id"] for c in cats} == {"spc", "capability", "basic", "msa"}
        total = sum(len(c["analyses"]) for c in cats)
        assert total == 16
        for cat in cats:
            assert cat["name_tr"]
            for a in cat["analyses"]:
                assert {"id", "name_tr", "description_tr", "requires", "optional"} <= set(a)

        # spc kategorisinde yeni analizler
        spc_ids = {a["id"] for a in next(c for c in cats if c["id"] == "spc")["analyses"]}
        assert {"xbar_s_chart", "p_chart", "np_chart", "c_chart", "u_chart", "pareto"} <= spc_ids

        # basic kategorisinde regresyon
        basic_ids = {a["id"] for a in next(c for c in cats if c["id"] == "basic")["analyses"]}
        assert "regression" in basic_ids

        # msa kategorisi ve gage_rr analizi doğrula
        msa_cat = next(c for c in cats if c["id"] == "msa")
        assert msa_cat["name_tr"] == "Ölçüm Sistemleri Analizi"
        assert len(msa_cat["analyses"]) == 1
        gage = msa_cat["analyses"][0]
        assert gage["id"] == "gage_rr"
        assert gage["requires"] == ["part_column", "operator_column", "value_column"]
        assert "method" in gage["optional"]

    def test_upload_dataset_turkish_csv(self):
        """Türkçe CSV yükle → dataset dict, cap_mm kolonu var."""
        assert TURKISH_CSV.exists(), f"Örnek dosya yok: {TURKISH_CSV}"
        content_b64 = _read_b64(TURKISH_CSV)
        result = dispatch("upload_dataset", {"filename": "olcumler_turkce.csv", "content_base64": content_b64})

        assert "dataset_id" in result
        assert result["dataset_id"].startswith("ds_")
        col_names = [c["name"] for c in result["columns"]]
        assert "cap_mm" in col_names
        assert "vardiya" in col_names
        assert "hat" in col_names

        cap_col = next(c for c in result["columns"] if c["name"] == "cap_mm")
        assert cap_col["dtype"] == "numeric"
        assert "stats" in cap_col
        assert "mean" in cap_col["stats"]
        assert 9.5 < cap_col["stats"]["mean"] < 11.0

    def test_get_dataset(self):
        """Yüklenen dataset'i getir → aynı veri."""
        content_b64 = _read_b64(TURKISH_CSV)
        upload_res = dispatch("upload_dataset", {"filename": "olcumler_turkce.csv", "content_base64": content_b64})
        dataset_id = upload_res["dataset_id"]

        get_res = dispatch("get_dataset", {"dataset_id": dataset_id})
        assert get_res["dataset_id"] == dataset_id
        assert get_res["row_count"] == upload_res["row_count"]
        assert get_res["columns"] == upload_res["columns"]

    def test_get_nonexistent_dataset(self):
        """Var olmayan dataset → error dict."""
        result = dispatch("get_dataset", {"dataset_id": "ds_nonexistent123"})
        assert "error" in result
        assert result["code"] == "DATASET_NOT_FOUND"

    def test_delete_dataset(self):
        """Dataset sil → deleted=True, tekrar getir → 404."""
        content_b64 = _read_b64(TURKISH_CSV)
        upload_res = dispatch("upload_dataset", {"filename": "olcumler_turkce.csv", "content_base64": content_b64})
        dataset_id = upload_res["dataset_id"]

        # Sil
        del_res = dispatch("delete_dataset", {"dataset_id": dataset_id})
        assert del_res["deleted"] is True
        assert del_res["dataset_id"] == dataset_id

        # Tekrar getir -> error
        get_res = dispatch("get_dataset", {"dataset_id": dataset_id})
        assert "error" in get_res
        assert get_res["code"] == "DATASET_NOT_FOUND"

    def test_delete_nonexistent_dataset(self):
        """Var olmayan dataset sil → error dict."""
        result = dispatch("delete_dataset", {"dataset_id": "ds_nonexistent123"})
        assert "error" in result
        assert result["code"] == "DATASET_NOT_FOUND"

    def test_delete_missing_param(self):
        """dataset_id olmadan delete → MISSING_PARAM."""
        result = dispatch("delete_dataset", {})
        assert "error" in result
        assert result["code"] == "MISSING_PARAM"

    def test_run_analysis_quality_dashboard(self):
        """quality_dashboard çalıştır → run_id, graphs.title_tr dolu."""
        content_b64 = _read_b64(TURKISH_CSV)
        upload_res = dispatch("upload_dataset", {"filename": "olcumler_turkce.csv", "content_base64": content_b64})
        dataset_id = upload_res["dataset_id"]

        run_res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "quality_dashboard",
            "params": {"value_column": "cap_mm", "usl": 11.0, "lsl": 9.0, "subgroup_size": 1}
        })

        assert run_res["status"] == "ok"
        assert run_res["analysis_id"] == "quality_dashboard"
        assert run_res["run_id"].startswith("run_")
        assert run_res["decision"] is not None
        assert set(run_res["decision"].keys()) == {"decision", "decision_tr", "icon", "color", "recommended_actions"}

        # Graph'larda title_tr dolu olmalı
        for g in run_res["graphs"]:
            assert g.get("title_tr"), f"Graph {g.get('id')} title_tr eksik"

        # Histogram spec_limits enjekte edilmiş olmalı
        hist = next(g for g in run_res["graphs"] if g["type"] == "histogram")
        assert hist["spec"]["spec_limits"]["usl"] == 11.0
        assert hist["spec"]["spec_limits"]["lsl"] == 9.0

    def test_get_run(self):
        """run_id ile sonuç getir → aynı veri."""
        content_b64 = _read_b64(TURKISH_CSV)
        upload_res = dispatch("upload_dataset", {"filename": "olcumler_turkce.csv", "content_base64": content_b64})
        dataset_id = upload_res["dataset_id"]

        run_res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "descriptive",
            "params": {"value_column": "cap_mm"}
        })
        run_id = run_res["run_id"]

        get_res = dispatch("get_run", {"run_id": run_id})
        assert get_res["run_id"] == run_id
        assert get_res["scalars"] == run_res["scalars"]
        assert get_res["graphs"] == run_res["graphs"]

    def test_get_nonexistent_run(self):
        """Var olmayan run → error dict."""
        result = dispatch("get_run", {"run_id": "run_nonexistent123"})
        assert "error" in result
        assert result["code"] == "RUN_NOT_FOUND"

    def test_dispatch_json_roundtrip_no_nan(self):
        """dispatch_json → json.loads → NaN/inf yok."""
        content_b64 = _read_b64(TURKISH_CSV)
        upload_res = dispatch("upload_dataset", {"filename": "olcumler_turkce.csv", "content_base64": content_b64})
        dataset_id = upload_res["dataset_id"]

        # quality_dashboard NaN üretebilir (PPM vb.), dispatch_json güvenli olmalı
        json_str = dispatch_json("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "quality_dashboard",
            "params": {"value_column": "cap_mm", "usl": 11.0, "lsl": 9.0, "subgroup_size": 1}
        })

        # NaN/inf olmamalı (allow_nan=False'tan geçmeli)
        parsed = json.loads(json_str)
        assert parsed["status"] == "ok"

        # Recursive NaN kontrolü
        def _has_nan(obj):
            if isinstance(obj, float):
                return obj != obj or obj == float("inf") or obj == float("-inf")
            if isinstance(obj, dict):
                return any(_has_nan(v) for v in obj.values())
            if isinstance(obj, list):
                return any(_has_nan(v) for v in obj)
            return False

        assert not _has_nan(parsed), "JSON çıktısında NaN/inf bulundu!"

    def test_error_paths(self):
        """Hata yolları: eksik parametre, bilinmeyen komut."""
        # Eksik dataset_id
        result = dispatch("run_analysis", {"analysis_id": "imr_chart", "params": {"value_column": "x"}})
        assert "error" in result
        assert result["code"] == "MISSING_PARAM"

        # Bilinmeyen komut
        result = dispatch("unknown_command", {})
        assert "error" in result
        assert result["code"] == "INVALID_COMMAND"

    def test_missing_spec_limits_error(self):
        """capability/quality_dashboard usl/lsl olmadan → MISSING_PARAM."""
        content_b64 = _read_b64(TURKISH_CSV)
        upload_res = dispatch("upload_dataset", {"filename": "olcumler_turkce.csv", "content_base64": content_b64})
        dataset_id = upload_res["dataset_id"]

        result = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "capability",
            "params": {"value_column": "cap_mm"}
        })
        assert "error" in result
        assert result["code"] == "MISSING_PARAM"


P_CHART_CSV = SAMPLES_DIR / "uygun_degil_p.csv"
PARETO_CSV = SAMPLES_DIR / "hata_turleri.csv"


class TestNewControlCharts:
    """Nitel kartlar (P/NP/C/U), X̄-S ve Pareto — browser_api üzerinden uçtan uca."""

    def _upload(self, path: Path, name: str) -> str:
        assert path.exists(), f"Örnek dosya yok: {path}"
        res = dispatch("upload_dataset", {"filename": name, "content_base64": _read_b64(path)})
        return res["dataset_id"]

    def test_p_chart_run(self):
        """P kartı: değişken n, nokta bazlı limitler, kastı yüksek günler ihlal üretir."""
        dataset_id = self._upload(P_CHART_CSV, "uygun_degil_p.csv")
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "p_chart",
            "params": {"defectives_column": "hatali", "sample_sizes_column": "kontrol_edilen"},
        })
        assert res["status"] == "ok"
        assert res["analysis_id"] == "p_chart"
        graph = res["graphs"][0]
        assert graph["type"] == "control_chart"
        assert graph["title_tr"] == "P (Hatalı Birim Oranı) Kartı"
        spec = graph["spec"]
        assert len(spec["series"]) == 30
        # Değişken alt grup boyutu → nokta bazlı limit serileri taşınmalı
        assert len(spec["ucl_series"]) == 30
        assert len(spec["lcl_series"]) == 30
        assert len(spec["cl_series"]) == 30
        # p̄ ≈ %4,5 (veri seed=42 ile üretildi)
        assert 0.03 < res["scalars"]["cl"]["value"] < 0.06
        assert res["scalars"]["n_subgroups"]["value"] == 30
        # Kastı yüksek 2 gün (2026-11-19/20) Kural 1 ihlali üretmeli
        assert res["scalars"]["n_violations"]["value"] >= 2
        rule1_idx = {v["index"] for v in spec["violations"] if v["rule"] == 1}
        assert {14, 15} <= rule1_idx
        # CHART_CHECKS seti: 5 kontrol
        assert len(res["checks"]) == 5

    def test_np_chart_run_variable_n_warning(self):
        """NP kartı: değişken n uyarısı + sonuç üretir."""
        dataset_id = self._upload(P_CHART_CSV, "uygun_degil_p.csv")
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "np_chart",
            "params": {"defectives_column": "hatali", "sample_sizes_column": "kontrol_edilen"},
        })
        assert res["status"] == "ok"
        assert res["graphs"][0]["type"] == "control_chart"
        assert any("sabit n bekleniyor" in w for w in res["warnings"])
        assert len(res["graphs"][0]["spec"]["series"]) == 30

    def test_u_chart_run(self):
        """U kartı: hatalı/kontrol_edilen → birim başına kusur, nokta bazlı limitler."""
        dataset_id = self._upload(P_CHART_CSV, "uygun_degil_p.csv")
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "u_chart",
            "params": {"defects_column": "hatali", "sample_sizes_column": "kontrol_edilen"},
        })
        assert res["status"] == "ok"
        spec = res["graphs"][0]["spec"]
        assert res["graphs"][0]["type"] == "control_chart"
        assert len(spec["series"]) == 30
        assert "ucl_series" in spec and "lcl_series" in spec
        assert res["scalars"]["n_subgroups"]["value"] == 30
        assert len(res["checks"]) == 5

    def test_c_chart_run(self):
        """C kartı: tek kusur sayısı kolonu yeter."""
        dataset_id = self._upload(P_CHART_CSV, "uygun_degil_p.csv")
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "c_chart",
            "params": {"defects_column": "hatali"},
        })
        assert res["status"] == "ok"
        assert res["graphs"][0]["type"] == "control_chart"
        assert len(res["graphs"][0]["spec"]["series"]) == 30
        assert res["scalars"]["n_subgroups"]["value"] == 30

    def test_xbar_s_chart_run(self):
        """X̄-S kartı: cap_mm, n=5 → 40 alt grup, S tablosu da olmalı."""
        dataset_id = self._upload(TURKISH_CSV, "olcumler_turkce.csv")
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "xbar_s_chart",
            "params": {"value_column": "cap_mm", "subgroup_size": 5},
        })
        assert res["status"] == "ok"
        assert res["graphs"][0]["type"] == "control_chart"
        assert res["graphs"][0]["title_tr"] == "X̄-S Kontrol Kartı"
        assert res["scalars"]["n_subgroups"]["value"] == 40
        assert res["scalars"]["sigma_within"]["value"] > 0
        table_ids = [t["id"] for t in res["tables"]]
        assert "chart_points" in table_ids and "s_points" in table_ids
        assert len(res["checks"]) == 5

    def test_pareto_run(self):
        """Pareto: 8 kategori → 5 ana + 'Diğer', vital few = 4."""
        dataset_id = self._upload(PARETO_CSV, "hata_turleri.csv")
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "pareto",
            "params": {"category_column": "hata_tipi", "value_column": "frekans"},
        })
        assert res["status"] == "ok"
        graph = res["graphs"][0]
        assert graph["type"] == "pareto"
        assert graph["title_tr"] == "Pareto Grafiği"
        spec = graph["spec"]
        bars = spec["bars"]
        assert bars[0]["category"] == "Çizik" and bars[0]["count"] == 34.0
        assert bars[-1]["category"] == "Diğer"
        assert spec["threshold_line"] == 80.0
        assert len(spec["cumulative_line"]) == len(bars)
        assert res["scalars"]["total_count"]["value"] == 95.0
        assert res["scalars"]["vital_few_count"]["value"] == 4.0
        assert res["scalars"]["top_percent"]["value"] > 35.0
        # Pareto motoru varsayım kontrolü üretmez — checks boş kalır
        assert res["checks"] == []

    def test_p_chart_fractional_defectives_error(self):
        """P kartı: kesirli hatalı sayısı → ANALYSIS_FAILED (Türkçe mesaj)."""
        bad_csv = "hatali;kontrol_edilen\n2,5;100\n3;100\n"
        content_b64 = base64.b64encode(bad_csv.encode("utf-8")).decode()
        up = dispatch("upload_dataset", {"filename": "bad.csv", "content_base64": content_b64})
        res = dispatch("run_analysis", {
            "dataset_id": up["dataset_id"],
            "analysis_id": "p_chart",
            "params": {"defectives_column": "hatali", "sample_sizes_column": "kontrol_edilen"},
        })
        assert "error" in res
        assert res["code"] == "ANALYSIS_FAILED"
        assert "tamsayı olmayan" in res["error"]

    def test_missing_required_param_p_chart(self):
        """P kartı: sample_sizes_column eksik → MISSING_PARAM."""
        dataset_id = self._upload(P_CHART_CSV, "uygun_degil_p.csv")
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "p_chart",
            "params": {"defectives_column": "hatali"},
        })
        assert "error" in res
        assert res["code"] == "MISSING_PARAM"

    def test_p_chart_stage_column(self):
        """P kartı: stage kolon adı olarak verilir → aşamalı limitler."""
        dataset_id = self._upload(P_CHART_CSV, "uygun_degil_p.csv")
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "p_chart",
            "params": {
                "defectives_column": "hatali",
                "sample_sizes_column": "kontrol_edilen",
                "stage": "hata_gunu",
            },
        })
        assert res["status"] == "ok"
        # Aşama etiketleri chart_points satırlarına taşınır (hayir/evet blokları)
        chart_points = res["tables"][0]
        stage_vals = {row["stage"] for row in chart_points["rows"]}
        assert stage_vals == {"hayir", "evet"}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

class TestDispatchJsonPayloadForms:
    def test_dispatch_json_accepts_json_string_payload(self):
        # Pyodide köprüsü payload'ı JSON-string olarak gönderir
        up = json.loads(dispatch_json(
            "upload_dataset",
            json.dumps({"filename": "o.csv", "content_base64": _read_b64(TURKISH_CSV)}),
        ))
        assert "dataset_id" in up
        run = json.loads(dispatch_json(
            "run_analysis",
            json.dumps({
                "dataset_id": up["dataset_id"],
                "analysis_id": "descriptive",
                "params": {"value_column": "cap_mm"},
            }),
        ))
        assert run["status"] == "ok"

    def test_dispatch_json_empty_string_payload(self):
        health = json.loads(dispatch_json("health", ""))
        assert health["status"] == "ok"


GERILIM_CSV = SAMPLES_DIR / "gerilim_dayanim.csv"


class TestRegression:
    """Regresyon analizi — browser_api/dispatch_json üzerinden uçtan uca."""

    def _upload(self) -> str:
        assert GERILIM_CSV.exists(), f"Örnek dosya yok: {GERILIM_CSV}"
        res = dispatch("upload_dataset", {
            "filename": "gerilim_dayanim.csv",
            "content_base64": _read_b64(GERILIM_CSV),
        })
        return res["dataset_id"]

    def test_regression_dispatch_json_e2e_comma_split_predictors(self):
        """Virgülle ayrılmış predikör stringi + JSON-string payload (Pyodide yolu)."""
        dataset_id = self._upload()
        payload = json.dumps({
            "dataset_id": dataset_id,
            "analysis_id": "regression",
            "params": {
                "response_column": "dayanim",
                "predictor_columns": "gerilim,sicaklik",
            },
        })
        parsed = json.loads(dispatch_json("run_analysis", payload))

        assert parsed["status"] == "ok"
        assert parsed["analysis_id"] == "regression"
        assert parsed["run_id"].startswith("run_")
        assert parsed["scalars"]["n"]["value"] == 60
        assert parsed["scalars"]["r2"]["value"] > 0.9
        assert parsed["scalars"]["f_p_value"]["value"] < 0.001

        # Katsayı tablosu: iki predikör de p<0.001, VIF sütunu dolu
        katsayilar = next(t for t in parsed["tables"] if t["id"] == "katsayilar")
        rows = katsayilar["rows"]
        assert [r["terim"] for r in rows] == ["Sabit", "gerilim", "sicaklik"]
        assert rows[1]["p"] < 0.001 and rows[2]["p"] < 0.001
        assert all(r["vif"] is not None for r in rows[1:])

        # Grafikler: yeni tipler + başlıklar; mevcut histogram/qq dönüştürülür
        by_type = {g["type"]: g for g in parsed["graphs"]}
        assert {"residual_fitted", "residual_order", "histogram", "qq_plot"} <= set(by_type)
        assert by_type["residual_fitted"]["title_tr"] == "Artık vs Uygun Değer"
        assert by_type["residual_order"]["title_tr"] == "Artıkların Sıra Diyagramı"
        assert len(by_type["residual_fitted"]["spec"]["fitted"]) == 60
        assert len(by_type["residual_order"]["spec"]["points"]) == 60
        assert by_type["histogram"]["spec"]["bins"]
        assert len(by_type["qq_plot"]["spec"]["theoretical"]) == 60

        # reg_* kontrolleri + güven kartı dolu
        check_ids = {c["check"] for c in parsed["checks"]}
        assert check_ids == {
            "reg_normallik", "reg_baguszluk", "reg_esit_varyans",
            "reg_model_anlami", "reg_coklu_baginti", "reg_veri_hacmi",
        }
        assert parsed["report_card"]["status"] in ("ok", "caution", "risk")
        assert parsed["decision"] is None

    def test_regression_predictor_string_with_spaces(self):
        """Virgül sonrası boşluklar kırpılır: 'gerilim, sicaklik' aynı sonucu verir."""
        dataset_id = self._upload()
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "regression",
            "params": {
                "response_column": "dayanim",
                "predictor_columns": "gerilim, sicaklik",
            },
        })
        assert res["status"] == "ok"
        terms = [r["terim"] for r in next(
            t for t in res["tables"] if t["id"] == "katsayilar")["rows"]]
        assert terms == ["Sabit", "gerilim", "sicaklik"]

    def test_regression_unknown_predictor_column_tr_error(self):
        """Olmayan predikör kolonu → CoreError (TR mesaj)."""
        dataset_id = self._upload()
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "regression",
            "params": {
                "response_column": "dayanim",
                "predictor_columns": "gerilim,yok_boyle_kolon",
            },
        })
        assert "error" in res
        assert res["code"] == "MISSING_PARAM"
        assert "yok_boyle_kolon" in res["error"]

    def test_regression_constant_predictor_tr_error(self):
        """Sabit predikör → ANALYSIS_FAILED (TR mesaj)."""
        rows = ["a;sabit;y"] + [f"{i};5.0;{2.0 * i + 1.0:.3f}" for i in range(1, 13)]
        content_b64 = base64.b64encode("\n".join(rows).encode()).decode()
        upload = dispatch("upload_dataset", {
            "filename": "sabit_prediktor.csv", "content_base64": content_b64,
        })
        res = dispatch("run_analysis", {
            "dataset_id": upload["dataset_id"],
            "analysis_id": "regression",
            "params": {"response_column": "y", "predictor_columns": "a,sabit"},
        })
        assert "error" in res
        assert res["code"] == "ANALYSIS_FAILED"
        assert "sabit" in res["error"]

    def test_regression_missing_required_params(self):
        """response_column/predictor_columns eksik → MISSING_PARAM."""
        dataset_id = self._upload()
        res = dispatch("run_analysis", {
            "dataset_id": dataset_id,
            "analysis_id": "regression",
            "params": {"response_column": "dayanim"},
        })
        assert "error" in res
        assert res["code"] == "MISSING_PARAM"
        assert "predictor_columns" in res["error"]

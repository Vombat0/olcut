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
        assert result["analyses"] == 9
        assert "timestamp" in result

    def test_catalog_nine_analyses(self):
        """catalog → 4 kategori, 9 analiz (msa eklendi)."""
        result = dispatch("catalog", {})
        cats = result["categories"]
        assert {c["id"] for c in cats} == {"spc", "capability", "basic", "msa"}
        total = sum(len(c["analyses"]) for c in cats)
        assert total == 9
        for cat in cats:
            assert cat["name_tr"]
            for a in cat["analyses"]:
                assert {"id", "name_tr", "description_tr", "requires", "optional"} <= set(a)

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

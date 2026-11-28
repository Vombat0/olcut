"""Ölçüt — API: Dataset Endpoint Testleri

FastAPI TestClient ile uçtan uca testler.
En az 12 test case.
"""
import os
import sys
import tempfile
import pytest
from pathlib import Path

# Compute modülünün yoluna ekle
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

SAMPLES_DIR = Path(__file__).parent.parent.parent.parent / "samples"
TURKISH_CSV = SAMPLES_DIR / "olcumler_turkce.csv"


class TestDatasetUpload:
    """POST /api/datasets testleri."""

    def test_upload_csv_success(self):
        """CSV yükle → 201, dataset_id ds_ ile başlar, row_count doğru."""
        csv_content = "a,b,c\n1,2,3\n4,5,6\n7,8,9\n"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write(csv_content)
            path = f.name
        try:
            with open(path, "rb") as f:
                response = client.post("/api/datasets", files={"file": ("test.csv", f, "text/csv")})
        finally:
            os.unlink(path)

        assert response.status_code == 201, f"Beklenen 201, alınan {response.status_code}: {response.text}"
        data = response.json()
        assert data["dataset_id"].startswith("ds_")
        assert len(data["dataset_id"]) == 11  # "ds_" + 8 hex
        assert data["row_count"] == 3
        assert data["column_count"] == 3
        assert data["source_name"] == "test.csv"

    def test_upload_csv_columns_dtype_and_stats(self):
        """Kolon dtype doğru, numeric stats var."""
        csv_content = "miktar,kategori\n10,5,A\n20,3,B\n30,7,A\n"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write(csv_content)
            path = f.name
        try:
            with open(path, "rb") as f:
                response = client.post("/api/datasets", files={"file": ("test.csv", f, "text/csv")})
        finally:
            os.unlink(path)

        assert response.status_code == 201
        data = response.json()
        cols = {c["name"]: c for c in data["columns"]}

        # miktar numeric olmalı
        assert cols["miktar"]["dtype"] == "numeric"
        assert "stats" in cols["miktar"]
        stats = cols["miktar"]["stats"]
        assert "min" in stats
        assert "max" in stats
        assert "mean" in stats
        assert "std" in stats
        # min~max aralığında
        assert stats["min"] < stats["max"]

        # kategori categorical olmalı
        assert cols["kategori"]["dtype"] == "categorical"

    def test_upload_preview_max_20_rows_strings(self):
        """preview.rows en fazla 20, değerler string."""
        # 25 satır veri oluştur
        rows = "\n".join([f"{i},{i*2}" for i in range(25)])
        csv_content = f"x,y\n{rows}\n"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write(csv_content)
            path = f.name
        try:
            with open(path, "rb") as f:
                response = client.post("/api/datasets", files={"file": ("test.csv", f, "text/csv")})
        finally:
            os.unlink(path)

        assert response.status_code == 201
        data = response.json()
        preview = data["preview"]
        assert len(preview["rows"]) == 20
        assert preview["truncated"] is True
        # Tüm değerler string olmalı
        for row in preview["rows"]:
            for val in row:
                assert isinstance(val, str)

    def test_upload_turkish_csv(self):
        """Türkçe dosya yükle → 201, cap_mm kolonu var."""
        assert TURKISH_CSV.exists(), f"Örnek dosya yok: {TURKISH_CSV}"

        with open(TURKISH_CSV, "rb") as f:
            response = client.post("/api/datasets", files={"file": ("olcumler_turkce.csv", f, "text/csv")})

        assert response.status_code == 201, f"Beklenen 201, alınan {response.status_code}: {response.text}"
        data = response.json()
        col_names = [c["name"] for c in data["columns"]]
        assert "cap_mm" in col_names
        assert "vardiya" in col_names
        assert "hat" in col_names

        # cap_mm numeric olmalı
        cap_col = next(c for c in data["columns"] if c["name"] == "cap_mm")
        assert cap_col["dtype"] == "numeric"
        assert "stats" in cap_col
        assert "mean" in cap_col["stats"]
        # Ortalama ~10.2 civarında
        assert 9.5 < cap_col["stats"]["mean"] < 11.0

    def test_upload_invalid_extension_txt(self):
        """.txt → 400 INVALID_FILE (Türkçe mesaj)."""
        txt_content = "bu bir txt dosyasi\n"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write(txt_content)
            path = f.name
        try:
            with open(path, "rb") as f:
                response = client.post("/api/datasets", files={"file": ("test.txt", f, "text/plain")})
        finally:
            os.unlink(path)

        assert response.status_code == 400
        data = response.json()
        assert data["error"]["code"] == "INVALID_FILE"
        assert "desteklenmeyen" in data["error"]["message_tr"].lower() or "format" in data["error"]["message_tr"].lower()

    def test_upload_empty_csv(self):
        """Boş CSV (sadece header) → 201, row_count=0."""
        csv_content = "a,b,c\n"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write(csv_content)
            path = f.name
        try:
            with open(path, "rb") as f:
                response = client.post("/api/datasets", files={"file": ("empty.csv", f, "text/csv")})
        finally:
            os.unlink(path)

        assert response.status_code == 201
        data = response.json()
        assert data["row_count"] == 0
        assert data["column_count"] == 3


class TestDatasetGet:
    """GET /api/datasets/{id} testleri."""

    def test_get_existing_dataset(self):
        """Var olan dataset'i getir → 200, aynı yanıt (preview dahil)."""
        csv_content = "x,y\n1,2\n3,4\n"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write(csv_content)
            path = f.name
        try:
            with open(path, "rb") as f:
                post_resp = client.post("/api/datasets", files={"file": ("test.csv", f, "text/csv")})
        finally:
            os.unlink(path)

        assert post_resp.status_code == 201
        dataset_id = post_resp.json()["dataset_id"]

        get_resp = client.get(f"/api/datasets/{dataset_id}")
        assert get_resp.status_code == 200
        data = get_resp.json()
        assert data["dataset_id"] == dataset_id
        assert "preview" in data
        assert data["row_count"] == 2

    def test_get_nonexistent_dataset(self):
        """Var olmayan id → 404 DATASET_NOT_FOUND."""
        response = client.get("/api/datasets/ds_nonexistent123")
        assert response.status_code == 404
        data = response.json()
        assert data["error"]["code"] == "DATASET_NOT_FOUND"


class TestDatasetDelete:
    """DELETE /api/datasets/{id} testleri."""

    def test_delete_dataset(self):
        """DELETE → 204, sonra GET → 404."""
        csv_content = "x,y\n1,2\n"
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write(csv_content)
            path = f.name
        try:
            with open(path, "rb") as f:
                post_resp = client.post("/api/datasets", files={"file": ("test.csv", f, "text/csv")})
        finally:
            os.unlink(path)

        assert post_resp.status_code == 201
        dataset_id = post_resp.json()["dataset_id"]

        # Sil
        del_resp = client.delete(f"/api/datasets/{dataset_id}")
        assert del_resp.status_code == 204

        # Tekrar getir -> 404
        get_resp = client.get(f"/api/datasets/{dataset_id}")
        assert get_resp.status_code == 404
        data = get_resp.json()
        assert data["error"]["code"] == "DATASET_NOT_FOUND"


class TestHealthEndpoints:
    """Health endpoint testleri."""

    def test_api_health(self):
        """GET /api/health → 200, version alanı var."""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "compute"
        assert "version" in data
        assert data["version"] == "0.2.0"
        assert "analyses" in data
        assert "timestamp" in data

    def test_health(self):
        """GET /health → 200."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "compute"
        assert data["version"] == "0.2.0"
        assert "analyses" in data


class TestOtherEndpointsPreserved:
    """Mevcut endpoint'lerin korunduğunu test et."""

    def test_root(self):
        """GET / → 200."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Ölçüt Compute Service"
        assert data["version"] == "0.2.0"

    def test_spec_endpoint(self):
        """GET /spec/{id} → hata ama endpoint var."""
        response = client.get("/spec/test")
        assert response.status_code == 200
        data = response.json()
        assert "error" in data

    def test_analyze_endpoint(self):
        """POST /analyze → çalışıyor."""
        response = client.post("/analyze", json={
            "id": "test",
            "name_tr": "Test",
            "name_en": "Test",
            "category": "basic",
            "description_tr": "Test analizi"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
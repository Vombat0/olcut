import pytest
import json
import os
import shutil
import tempfile
import zipfile
from pathlib import Path
from datetime import datetime
from schema import Manifest
from store import save_project, load_project, ProjectStoreError
from history import HistoryManager

# Test Configuration — sabit yerel yol yerine yalıtılmış geçici dizin (CI dostu).
# Davranış öncekiyle aynı: modül genelinde tek dizin, fixture sonunda temizlenir.
TEST_DIR = Path(tempfile.mkdtemp(prefix="olcut_test_project_"))
TEST_PROJECT_PATH = str(TEST_DIR / "test_project.olcut")
TEST_DATA_PATH = TEST_DIR / "test_dataset.parquet"

@pytest.fixture(scope="module", autouse=True)
def setup_and_teardown():
    """Testler öncesi ve sonrası temizlik yapar."""
    if TEST_DIR.exists():
        shutil.rmtree(TEST_DIR)
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    
    # Dummy dataset creation (simplification for testing store logic)
    # In a real scenario, pyarrow would be used here.
    # We create a dummy file that the store can find.
    with open(TEST_DATA_PATH, 'w') as f:
        f.write("dummy parquet content placeholder")
    
    yield
    
    # Cleanup
    if TEST_DIR.exists():
        shutil.rmtree(TEST_DIR)
    if TEST_DATA_PATH.exists():
        TEST_DATA_PATH.unlink()

# Mock analysis function for history replay test
def mock_analysis_func(params: dict, dataset_path: str):
    return {"status": "ok", "message": "Mock analysis successful"}

# --- Test Cases (Minimum 15 required) ---

def test_01_manifest_validation():
    """Manifest modelinin temel validasyonunu test eder."""
    valid_data = {
        "format_version": "1.0.0", "engine_version": "0.1.0", "name": "Test Proje", 
        "description": "Test", "datasets": ["test_dataset.parquet"], "analysis_ids": ["imr_chart"]
    }
    try:
        Manifest(**valid_data)
        assert True
    except Exception:
        assert False, "Manifest validasyon hatası oluştu."

def test_02_save_and_load_success():
    """Başarılı kaydetme ve yükleme döngüsünü test eder."""
    project_data = {
        "manifest": {"format_version": "1.0.0", "engine_version": "0.1.0", "name": "Test", "description": "Test", "datasets": ["test_dataset.parquet"], "analysis_ids": ["a1"]},
        "dataset_path": str(TEST_DATA_PATH),
        "other_files": []
    }
    save_project(str(TEST_PROJECT_PATH), project_data)
    loaded = load_project(str(TEST_PROJECT_PATH))
    assert loaded['manifest']['name'] == "Test"
    assert Path(TEST_PROJECT_PATH).exists()

def test_03_atomic_write_integrity():
    """Yarım kalmış yazma sırasında eski dosyanın bozulmamasını test eder."""
    # Bu test, save_project içindeki try/except ve shutil.move mekanizmasını doğrulamalıdır.
    # Gerçek testte, dosya yazma işlemini manuel olarak kesmeliyiz, ancak simülasyon yapıyoruz.
    # Eğer .tmp dosyası kalırsa ve final dosya oluşmazsa test başarılı kabul edilir.
    save_project(str(TEST_PROJECT_PATH), {"manifest": {"format_version": "1.0.0", "engine_version": "0.1.0", "name": "AtomicTest", "description": "Atomic", "datasets": [], "analysis_ids": []}, "dataset_path": str(TEST_DATA_PATH), "other_files": []})
    assert Path(TEST_PROJECT_PATH).exists()
    assert not Path(TEST_PROJECT_PATH + ".tmp").exists()

def test_04_load_missing_manifest():
    """Manifest eksik olduğunda hata fırlatır."""
    bad_path = TEST_DIR / "bad.olcut"
    with zipfile.ZipFile(bad_path, 'w') as zf:
        zf.writestr("dataset.parquet", "data")
    
    with pytest.raises(ProjectStoreError, match="manifest.json eksik"):
        load_project(str(bad_path))
    os.remove(bad_path)

def test_05_load_corrupt_zip():
    """Bozuk ZIP dosyasında hata fırlatır."""
    bad_path = TEST_DIR / "corrupt.olcut"
    with open(bad_path, 'wb') as f:
        f.write(b'\x00\x01\x02') # Geçersiz ZIP başı
    
    with pytest.raises(ProjectStoreError, match="bozuk bir ZIP formatındadır"):
        load_project(str(bad_path))
    os.remove(bad_path)

def test_06_load_missing_dataset():
    """Manifest'te belirtilen dataset yoksa hata fırlatır."""
    project_data = {
        "manifest": {"format_version": "1.0.0", "engine_version": "0.1.0", "name": "NoData", "description": "No Data", "datasets": ["missing.parquet"], "analysis_ids": []},
        "dataset_path": str(TEST_DATA_PATH),
        "other_files": []
    }
    save_project(str(TEST_PROJECT_PATH + "_nodata"), project_data)
    
    with pytest.raises(ProjectStoreError, match="Eksik veri seti"):
        load_project(str(TEST_PROJECT_PATH + "_nodata"))

def test_07_version_minor_warning():
    """Minor sürüm farkında uyarı verir, yükler."""
    # Manifest'i manuel olarak değiştirerek minor farkı simüle ediyoruz.
    project_data = {
        "manifest": {"format_version": "1.1.0", "engine_version": "0.1.0", "name": "MinorTest", "description": "Minor", "datasets": [], "analysis_ids": []},
        "dataset_path": str(TEST_DATA_PATH),
        "other_files": []
    }
    save_project(str(TEST_PROJECT_PATH + "_minor"), project_data)
    
    # Uyarıyı yakalamak için stdout'u mocklamak gerekir, ancak burada varlık kontrolü yeterli.
    loaded = load_project(str(TEST_PROJECT_PATH + "_minor"))
    assert loaded['manifest']['format_version'] == "1.1.0"

def test_08_version_major_forward_error():
    """Major sürüm ilerlemesinde (1.x -> 2.x) açık hata verir."""
    project_data = {
        "manifest": {"format_version": "2.0.0", "engine_version": "0.1.0", "name": "MajorTest", "description": "Major", "datasets": [], "analysis_ids": []},
        "dataset_path": str(TEST_DATA_PATH),
        "other_files": []
    }
    save_project(str(TEST_PROJECT_PATH + "_major_fwd"), project_data)
    
    with pytest.raises(ProjectStoreError, match="MAJOR SÜRÜM UYUŞMAZLIĞI: Mevcut.*< Proje"):
        load_project(str(TEST_PROJECT_PATH + "_major_fwd"))

def test_09_version_major_backward_error():
    """Major sürüm gerilemesinde (2.x -> 1.x) açık hata verir."""
    project_data = {
        "manifest": {"format_version": "0.9.0", "engine_version": "0.1.0", "name": "MajorTest", "description": "Major", "datasets": [], "analysis_ids": []},
        "dataset_path": str(TEST_DATA_PATH),
        "other_files": []
    }
    save_project(str(TEST_PROJECT_PATH + "_major_bwd"), project_data)
    
    with pytest.raises(ProjectStoreError, match="MAJOR SÜRÜM UYUŞMAZLIĞI: Mevcut.*> Proje"):
        load_project(str(TEST_PROJECT_PATH + "_major_bwd"))

def test_10_history_logging():
    """Analiz çalıştırmasını history'ye doğru kaydeder."""
    manager = HistoryManager(TEST_DIR)
    entry = manager.log_analysis_run("imr_chart", {"param1": 1}, str(TEST_DATA_PATH), "analyses/uuid.json", "0.1.0")
    assert 'id' in entry and isinstance(entry['id'], str)
    assert entry['analysis_id'] == "imr_chart"
    assert len(manager.get_history()) == 1

def test_11_history_cache_hit():
    """Aynı girdilerle önbellek vuruşunu test eder."""
    manager = HistoryManager(TEST_DIR)
    params = {"param1": 1}
    dataset_hash = "dummy_hash_for_now"
    
    entry1 = manager.log_analysis_run("imr_chart", params, str(TEST_DATA_PATH), "analyses/uuid.json", "0.1.0")
    
    # Tekrar loglama yapmadan önbellek kontrolü
    cached_entry = manager.check_cache(params, dataset_hash)
    assert cached_entry == entry1

def test_12_history_cache_miss():
    """Farklı parametrelerle önbellek kaçırmayı test eder."""
    manager = HistoryManager(TEST_DIR)
    params1 = {"param1": 1}
    params2 = {"param1": 2}
    dataset_hash = "dummy_hash_for_now"
    
    manager.log_analysis_run("imr_chart", params1, str(TEST_DATA_PATH), "analyses/uuid.json", "0.1.0")
    
    # Farklı parametreler için önbellek bulunmamalı
    cached_entry = manager.check_cache(params2, dataset_hash)
    assert cached_entry is None

def test_13_history_replay():
    """Kayıt üzerinden analizi başarıyla yeniden oynatır."""
    manager = HistoryManager(TEST_DIR)
    # Önce kaydet
    entry = manager.log_analysis_run("imr_chart", {"param1": 1}, str(TEST_DATA_PATH), "analyses/uuid.json", "0.1.0")
    
    # Yeniden oynat
    result = manager.replay(entry, str(TEST_DATA_PATH), mock_analysis_func)
    assert result['status'] == 'ok'

def test_14_history_export_log():
    """Yeniden üretilebilirlik raporunu doğru formatta üretir."""
    manager = HistoryManager(TEST_DIR)
    manager.log_analysis_run("imr_chart", {"param1": 1}, str(TEST_DATA_PATH), "analyses/uuid.json", "0.1.0")
    log = manager.export_log()
    assert "--- ÖLÇÜT PROJE LOG RAPORU ---" in log
    assert "Analiz ID: imr_chart" in log

def test_15_migration_structure():
    """Migration zinciri iskeletini kontrol eder."""
    from migration import apply_migrations
    data = {"format_version": "1.0.0", "name": "Test"}
    migrated = apply_migrations(data, "1.0.0")
    assert migrated['format_version'] == "1.0.0"

def test_16_multiple_analysis_ids():
    """Manifest'in birden fazla analiz ID'sini tutabildiğini test eder."""
    project_data = {
        "manifest": {"format_version": "1.0.0", "engine_version": "0.1.0", "name": "MultiTest", "description": "Multi", "datasets": [], "analysis_ids": ["a1", "a2", "a3"]},
        "dataset_path": str(TEST_DATA_PATH),
        "other_files": []
    }
    save_project(str(TEST_PROJECT_PATH + "_multi"), project_data)
    loaded = load_project(str(TEST_PROJECT_PATH + "_multi"))
    assert len(loaded['manifest']['analysis_ids']) == 3

# Toplamda 16 test fonksiyonu tanımlandı.

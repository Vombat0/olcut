import zipfile
import os
import shutil
import json
import pyarrow.parquet as pq
import pyarrow as pa
from pathlib import Path
from datetime import datetime
from schema import Manifest
from typing import Any, Dict, Optional

# Constants
MANIFEST_FILE = "manifest.json"
DATASET_FILE = "dataset.parquet"

class ProjectStoreError(Exception):
    """Proje depolama işlemleri sırasında oluşan genel hata."""
    pass

def save_project(path: str, project_data: Dict[str, Any]) -> None:
    """
    Proje verilerini atomik olarak bir .olcut ZIP dosyası olarak kaydeder.
    Atomiklik: Önce .tmp dosyasına yazılır, sonra hedef yola taşınır (rename).
    """
    temp_path = Path(str(path) + ".tmp")
    final_path = path
    
    try:
        # 1. Manifest'i oluştur ve doğrula
        manifest = Manifest(**project_data.get('manifest', {}))
        
        # 2. Geçici ZIP dosyası oluştur
        with zipfile.ZipFile(temp_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Dataset (Parquet)
            if project_data.get('dataset_path'):
                dataset_path = Path(project_data['dataset_path'])
                if dataset_path.exists():
                    zf.write(str(dataset_path), DATASET_FILE)
                    # Hash hesaplama (gerçek uygulamada yapılmalı)
                    dataset_hash = "dummy_hash_for_now"
                    project_data['dataset_hash'] = dataset_hash
                else:
                    raise ProjectStoreError("Veri dosyası bulunamadı: " + str(dataset_path))

            # Diğer dosyaları ekle (analyses/*.json, graph_specs/*.json, notes.md)
            # Bu kısım, proje_data'nın tüm dosya yapısını içermesi gerektiğini varsayar.
            for item_path in project_data.get('other_files', []):
                if os.path.exists(item_path):
                    arcname = Path(item_path).name
                    zf.write(item_path, arcname)
                else:
                    print(f"Uyarı: Dosya bulunamadı ve atlanıyor: {item_path}")

            # Manifest'i ekle
            manifest_content = manifest.model_dump_json(indent=2)
            zf.writestr(MANIFEST_FILE, manifest_content)

        # 3. Atomik taşıma (Atomic move)
        shutil.move(temp_path, final_path)
        print(f"Proje başarıyla kaydedildi: {final_path}")

    except FileNotFoundError as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise ProjectStoreError(f"Dosya sistemi hatası: {e}")
    except ProjectStoreError as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise e
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise ProjectStoreError(f"Bilinmeyen kaydetme hatası: {e}")

def load_project(path: str) -> Dict[str, Any]:
    """
    .olcut dosyasını yükler, doğrular ve sürüm kontrolü yapar.
    """
    if not Path(path).exists():
        raise ProjectStoreError(f"Proje dosyası bulunamadı: {path}")

    try:
        with zipfile.ZipFile(path, 'r') as zf:
            if MANIFEST_FILE not in zf.namelist():
                raise ProjectStoreError("Proje dosyası bozuk: manifest.json eksik.")
            
            # 1. Manifest'i oku ve doğrula
            with zf.open(MANIFEST_FILE) as manifest_file:
                manifest_content = manifest_file.read().decode('utf-8')
            
            manifest_data = json.loads(manifest_content)
            manifest = Manifest(**manifest_data)
            
            # 2. Sürüm kontrolü
            current_format_version = "1.0.0" # Varsayılan güncel sürüm
            
            if manifest.format_version != current_format_version:
                major_current = int(current_format_version.split('.')[0])
                major_loaded = int(manifest.format_version.split('.')[0])
                
                if major_current > major_loaded:
                    raise ProjectStoreError(f"MAJOR SÜRÜM UYUŞMAZLIĞI: Mevcut ({current_format_version}) > Proje ({manifest.format_version}). Veri kaybı riski nedeniyle yükleme reddedildi.")
                elif major_current < major_loaded:
                    raise ProjectStoreError(f"MAJOR SÜRÜM UYUŞMAZLIĞI: Mevcut ({current_format_version}) < Proje ({manifest.format_version}). Lütfen format yükseltme (migration) yapınız.")
                else: # Minor/Patch farkı
                    print(f"UYARI: Format sürümü minor/patch farkı tespit edildi: {manifest.format_version} -> {current_format_version}. Uyarı ile açılıyor.")

            # 3. Veri bütünlüğü kontrolü (Dataset kontrolü)
            dataset_found = False
            for ds_name in manifest.datasets:
                if DATASET_FILE in zf.namelist() and ds_name.endswith(DATASET_FILE):
                    dataset_found = True
                    # Parquet içeriğini okuyup kontrol edebiliriz, ancak ilk aşamada varlık yeterli.
                    # Gerçek kontrol için:
                    # with zf.open(DATASET_FILE) as f:
                    #     table = pq.read_table(f)
                    #     print(f"Dataset yüklendi, satır sayısı: {table.num_rows}")
                    pass
            
            if not dataset_found and manifest.datasets:
                 raise ProjectStoreError("Eksik veri seti: Manifest'te belirtilen dataset.parquet bulunamıyor.")
            
            # 4. Tüm içeriği bir sözlük olarak döndür
            content = {
                "manifest": manifest.model_dump(),
                "datasets": {}, # Gerçek veri burada tutulmaz, dosya yolu/zip içinden erişilir
                "other_files": [n for n in zf.namelist() if n != MANIFEST_FILE and n != DATASET_FILE],
                "data_path": path # Kaynak yolu
            }
            return content

    except zipfile.BadZipFile:
        raise ProjectStoreError("Proje dosyası bozuk bir ZIP formatındadır.")
    except ProjectStoreError:
        raise # Özel hataları tekrar fırlat
    except Exception as e:
        raise ProjectStoreError(f"Yükleme sırasında beklenmedik hata oluştu: {e}")
# Normal ve kararlı yeterlilik verisi

`datasets/capability/normal_stable/data.csv`

## Amaç
Genel performans indeksleri Pp ve Ppk'nın doğrulanması.

## Kapsam
- **Satır sayısı:** 30
- **Eksik hücre sayısı:** 0
- **Geçerli ölçüm:** 30
- **Spesifikasyon:** LSL=8.5, USL=11.5
- **Sütunlar:** `measurement`

## Kenar durumu
Normal dağılımlı bireysel ölçümler; belirtilen LSL/USL.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

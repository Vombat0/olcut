# Eşleştirilmiş küçük örneklem

`datasets/t-tests/paired_small_n5/data.csv`

## Amaç
Eşleştirilmiş t testinin farklar üzerinden doğrulanması.

## Kapsam
- **Satır sayısı:** 5
- **Eksik hücre sayısı:** 0
- **Sütunlar:** `subject, before, after`

## Kenar durumu
n=5 çift; küçük serbestlik derecesi.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

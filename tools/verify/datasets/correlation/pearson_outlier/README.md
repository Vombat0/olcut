# Pearson korelasyonu ve aykırı değer

`datasets/correlation/pearson_outlier/data.csv`

## Amaç
Pearson katsayısı, p-değeri ve Fisher güven aralığının doğrulanması.

## Kapsam
- **Satır sayısı:** 10
- **Eksik hücre sayısı:** 0
- **Sütunlar:** `x, y`

## Kenar durumu
Korelasyonu güçlü biçimde etkileyen bir aykırı değer.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

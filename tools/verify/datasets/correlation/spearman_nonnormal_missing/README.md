# Spearman korelasyonu ve eksik değer

`datasets/correlation/spearman_nonnormal_missing/data.csv`

## Amaç
Çiftler halinde tam gözlem eleme ile sıra korelasyonunun doğrulanması.

## Kapsam
- **Satır sayısı:** 12
- **Eksik hücre sayısı:** 2
- **Sütunlar:** `x, y`

## Kenar durumu
Normal olmayan monoton ilişki ve iki farklı eksik hücre.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

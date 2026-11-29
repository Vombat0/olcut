# Doğrusal model ve aykırı değer

`datasets/regression/linear_outlier/data.csv`

## Amaç
Basit doğrusal regresyon katsayıları ve çıkarım istatistiklerinin doğrulanması.

## Kapsam
- **Satır sayısı:** 12
- **Eksik hücre sayısı:** 0
- **Sütunlar:** `x, y`

## Kenar durumu
Bir yüksek etkili aykırı gözlem.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

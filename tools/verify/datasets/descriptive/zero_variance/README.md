# Sıfır varyans

`datasets/descriptive/zero_variance/data.csv`

## Amaç
Sabit seride varyans, standart sapma ve ortalama güven aralığının doğrulanması.

## Kapsam
- **Satır sayısı:** 8
- **Eksik hücre sayısı:** 0
- **Geçerli value gözlemi:** 8
- **Sütunlar:** `observation_id, value`

## Kenar durumu
Tüm değerler aynı; sıfır standart hata.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

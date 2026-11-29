# Küçük örneklem

`datasets/descriptive/small_n5/data.csv`

## Amaç
Tanımlayıcı istatistiklerin beş gözlemle doğrulanması.

## Kapsam
- **Satır sayısı:** 5
- **Eksik hücre sayısı:** 0
- **Geçerli value gözlemi:** 5
- **Sütunlar:** `observation_id, value`

## Kenar durumu
n=5; örneklem standart sapmasında ddof=1 hassasiyeti.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

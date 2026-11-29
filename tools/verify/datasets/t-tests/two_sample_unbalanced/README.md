# Dengesiz bağımsız gruplar

`datasets/t-tests/two_sample_unbalanced/data.csv`

## Amaç
Welch iki örneklem t testinin doğrulanması.

## Kapsam
- **Satır sayısı:** 13
- **Eksik hücre sayısı:** 0
- **Grup büyüklükleri:** A=8, B=5
- **Sütunlar:** `group, value`

## Kenar durumu
8 ve 5 gözlümlü dengesiz gruplar; eşit varyans varsayılmaz.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

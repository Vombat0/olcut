# Kaymış X-bar ve R süreci

`datasets/spc/shifted/data.csv`

## Amaç
Süreç kaymasının X-bar kartında yakalanması ve limitlerin doğrulanması.

## Kapsam
- **Satır sayısı:** 25
- **Eksik hücre sayısı:** 0
- **Ölçüm sayısı:** 25 alt grup x 5 = 150 ölçüm
- **Sütunlar:** `subgroup, measurement_1 ... measurement_5`

## Kenar durumu
25 alt grup x 5 ölçüm; 18. alt gruptan itibaren ortalama kayması.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

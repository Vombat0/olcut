# Normal olmayan, aykırı ve eksik

`datasets/descriptive/nonnormal_outlier_missing/data.csv`

## Amaç
Eksik değer eleme ve aykırı değerin tanımlayıcı özetlere etkisinin doğrulanması.

## Kapsam
- **Satır sayısı:** 18
- **Eksik hücre sayısı:** 1
- **Geçerli value gözlemi:** 17
- **Sütunlar:** `observation_id, value`

## Kenar durumu
Lognormal dağılım, büyük aykırı değer ve bir eksik ölçüm.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

# Normal olmayan yeterlilik verisi

`datasets/capability/nonnormal_outlier/data.csv`

## Amaç
Normal varsayımı bozulduğunda indeks hesabının ve uyarının sınanması.

## Kapsam
- **Satır sayısı:** 24
- **Eksik hücre sayısı:** 0
- **Geçerli ölçüm:** 24
- **Spesifikasyon:** LSL=8.5, USL=13.0
- **Sütunlar:** `measurement`

## Kenar durumu
Lognormal dağılım ve bir aykırı değer; normal varsayımlı indeksler yorumlanmamalı.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

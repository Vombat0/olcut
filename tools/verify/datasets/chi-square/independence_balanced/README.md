# Dengeli bağımsızlık testi

`datasets/chi-square/independence_balanced/data.csv`

## Amaç
2 x 3 koşullu olasılık tablosunda ki-kare bağımsızlık testi.

## Kapsam
- **Satır sayısı:** 60
- **Eksik hücre sayısı:** 0
- **Sütunlar:** `line, result`

## Kenar durumu
İki hatta eşit gözlem sayısı; Yates düzeltmesi uygulanmaz.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

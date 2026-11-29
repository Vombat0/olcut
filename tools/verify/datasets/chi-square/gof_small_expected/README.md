# Küçük beklenen frekanslı uyum iyiliği

`datasets/chi-square/gof_small_expected/data.csv`

## Amaç
Verilen beklenen oranlarla ki-kare uyum iyiliği testi.

## Kapsam
- **Satır sayısı:** 20
- **Eksik hücre sayısı:** 0
- **Beklenen oranlar:** A=0.50, B=0.30, C=0.15, D=0.05
- **Sütunlar:** `category`

## Kenar durumu
20 gözlem; bazı beklenen hücre frekansları 5'ten küçük.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

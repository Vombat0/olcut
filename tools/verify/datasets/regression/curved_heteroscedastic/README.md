# Eğrisel ve değişen varyanslı ilişki

`datasets/regression/curved_heteroscedastic/data.csv`

## Amaç
Yanlış doğrusal model altında regresyon hesaplarının sınanması.

## Kapsam
- **Satır sayısı:** 15
- **Eksik hücre sayısı:** 0
- **Sütunlar:** `x, y`

## Kenar durumu
Eğrisellik ve artan artık varyansı; model uyumu kenar durumu.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

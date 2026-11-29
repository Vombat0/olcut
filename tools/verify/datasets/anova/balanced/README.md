# Dengeli tek yönlü ANOVA

`datasets/anova/balanced/data.csv`

## Amaç
Üç grubun eşit örneklem büyüklüğünde varyans analizi.

## Kapsam
- **Satır sayısı:** 18
- **Eksik hücre sayısı:** 0
- **Grup büyüklükleri:** A=6, B=6, C=6
- **Sütunlar:** `group, value`

## Kenar durumu
Dengeli 3 x 6 tasarım.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

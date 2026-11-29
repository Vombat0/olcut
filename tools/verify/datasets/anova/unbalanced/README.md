# Dengesiz tek yönlü ANOVA

`datasets/anova/unbalanced/data.csv`

## Amaç
Farklı grup büyüklüklerinde varyans analizi.

## Kapsam
- **Satır sayısı:** 17
- **Eksik hücre sayısı:** 0
- **Grup büyüklükleri:** A=5, B=8, C=4
- **Sütunlar:** `group, value`

## Kenar durumu
5, 8 ve 4 gözlümlü gruplar.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

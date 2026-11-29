# Dengesiz Mann-Whitney U

`datasets/nonparam/mann_whitney_unbalanced/data.csv`

## Amaç
Bağımsız gruplarda exact Mann-Whitney U testinin doğrulanması.

## Kapsam
- **Satır sayısı:** 14
- **Eksik hücre sayısı:** 0
- **Grup büyüklükleri:** A=6, B=8
- **Sütunlar:** `group, value`

## Kenar durumu
6 ve 8 gözlümlü dengesiz gruplar; bağ (tie) yok.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

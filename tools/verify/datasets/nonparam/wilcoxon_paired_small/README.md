# Küçük Wilcoxon işaretli sıra

`datasets/nonparam/wilcoxon_paired_small/data.csv`

## Amaç
Eşleştirilmiş farklarda exact Wilcoxon testinin doğrulanması.

## Kapsam
- **Satır sayısı:** 5
- **Eksik hücre sayısı:** 0
- **Sütunlar:** `subject, before, after`

## Kenar durumu
n=5; sıfır olmayan ve bağsız farklar.

## Üretim
Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.

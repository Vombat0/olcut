# Golden veri setleri

Toplam **19** veri seti vardır. Her klasörde bir `data.csv` ve veri setine özel `README.md` bulunur.

Yeniden üretmek için proje kökünden (`tools/verify/`) `python datasets/build_datasets.py` komutunu çalıştırın.

| Analiz | Veri seti | Satır | Sayısal sütunlar | Kenar durumu |
|---|---|---:|---|---|
| descriptive | small_n5 | 5 | observation_id, value | n=5; örneklem standart sapmasında ddof=1 hassasiyeti. |
| descriptive | zero_variance | 8 | observation_id, value | Tüm değerler aynı; sıfır standart hata. |
| descriptive | nonnormal_outlier_missing | 18 | observation_id, value | Lognormal dağılım, büyük aykırı değer ve bir eksik ölçüm. |
| t-tests | paired_small_n5 | 5 | before, after | n=5 çift; küçük serbestlik derecesi. |
| t-tests | two_sample_unbalanced | 13 | value | 8 ve 5 gözlümlü dengesiz gruplar; eşit varyans varsayılmaz. |
| anova | balanced | 18 | value | Dengeli 3 x 6 tasarım. |
| anova | unbalanced | 17 | value | 5, 8 ve 4 gözlümlü gruplar. |
| regression | linear_outlier | 12 | x, y | Bir yüksek etkili aykırı gözlem. |
| regression | curved_heteroscedastic | 15 | x, y | Eğrisellik ve artan artık varyansı; model uyumu kenar durumu. |
| correlation | pearson_outlier | 10 | x, y | Korelasyonu güçlü biçimde etkileyen bir aykırı değer. |
| correlation | spearman_nonnormal_missing | 12 | x, y | Normal olmayan monoton ilişki ve iki farklı eksik hücre. |
| chi-square | independence_balanced | 60 |  | İki hatta eşit gözlem sayısı; Yates düzeltmesi uygulanmaz. |
| chi-square | gof_small_expected | 20 |  | 20 gözlem; bazı beklenen hücre frekansları 5'ten küçük. |
| nonparam | mann_whitney_unbalanced | 14 | value | 6 ve 8 gözlümlü dengesiz gruplar; bağ (tie) yok. |
| nonparam | wilcoxon_paired_small | 5 | before, after | n=5; sıfır olmayan ve bağsız farklar. |
| spc | stable | 25 | subgroup, measurement_1, measurement_2, measurement_3, measurement_4, measurement_5 | 25 alt grup x 5 ölçüm; ortalama kayması yok. |
| spc | shifted | 25 | subgroup, measurement_1, measurement_2, measurement_3, measurement_4, measurement_5 | 25 alt grup x 5 ölçüm; 18. alt gruptan itibaren ortalama kayması. |
| capability | normal_stable | 30 | measurement | Normal dağılımlı bireysel ölçümler; belirtilen LSL/USL. |
| capability | nonnormal_outlier | 24 | measurement | Lognormal dağılım ve bir aykırı değer; normal varsayımlı indeksler yorumlanmamalı. |

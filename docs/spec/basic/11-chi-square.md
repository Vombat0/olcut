# Ki-Kare Testi ve Çapraz Tablo Analizi (Chi-Square and Contingency Table)

**Dosya:** `11-chi-square.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz kodu:** `basic/11-chi-square`  
**İlişki:** `00-index.md` §2 (ortak çıkış zarfı), §3 (ortak kontroller), §4 (minimum n)

---

## 1. Amaç

Kategorik verilerde iki soruyu yanıtlar:

- **Bağımsızlık (independence):** İki kategorik değişken arasında ilişki var mı?
- **Uyum iyiliği (goodness-of-fit, GOF):** Gözlenen frekanslar belirtilen dağılıma uyuyor mu?

Yöntemler:

- Ki-kare bağımsızlık testi (`chi-square test of independence`).
- Ki-kare uyum iyiliği testi (`chi-square goodness-of-fit test`).
- 2×2 tabloda Fisher kesin testi (`Fisher exact test`).
- 2×2 tabloda Yates süreklilik düzeltmesi (`continuity correction`).

Kalite mühendisi örnekleri: ürün tipi ile hata tipi ilişkisi; vardiya ile ret oranı; üretim hattı ve tedarikçi arasındaki sapma.

## 2. Girdiler

| Girdi | Tip | Zorunlu | Açıklama |
|-------|-----|---------|----------|
| `table` / `contingency` | 2B sayı dizisi | Bağımsızlık için | Satır × sütun gözlenen frekansları; tam sayı, negatif değer yok |
| `observed` | 1B sayı dizisi | GOF için | Kategori gözlem sayıları |
| `expected_probs` | 1B olasılık dizisi | GOF için | Sum=1 olan referans dağılım |
| `category_labels` | metin dizisi | Hayır | Satır/sütun veya kategori etiketleri |
| `alpha` | float | Hayır | Varsayılan `0.05` |
| `alternative` | string | Hayır | Bağımsızlık/Fisher için yön; GOF yalnız `two-sided`; varsayılan `two-sided` |

- Her hücre `0 ≤ count` ve `count` tam sayı olmalıdır.
- Boş kenar (row/column) toplamı `0` ise hata; yapısal boş kategori varsa hata mesajı verilir.
- `CTRL-MISSING`: eksik hücre/veri listwise silinir; `n_dropped > 0` → `warn`.
- Sıralı kategori etiketleri mümkünse kodlanmış tabloya dönüştürülür; sıra bilgisi testi değiştirmez.

## 3. Seçenekler

| Seçenek | Değerler | Varsayılan | Davranış |
|---------|---------|-----------|----------|
| `test_type` | `independence`, `goodness_of_fit` | `independence` | Analiz türü |
| `method` | `auto`, `chi_square`, `fisher` | `auto` | `auto`: 2×2 ve `E<1` ise Fisher; diğer tablolarda ki-kare |
| `correction` | `true`, `false` | `true` | Yalnız 2×2 ki-karede Yates düzeltmesi |
| `alternative` | `two-sided`, `less`, `greater` | `two-sided` | Fisher için yön; ki-kare/GOF iki yönlüdür |
| `ci_level` | `(0,1)` | `0.95` | Odds ratio güven aralığı |

## 4. Varsayımlar ve kontroller

| CTRL ID | Kontrol | Kesin eşik / eylem |
|---------|---------|-------------------|
| `CTRL-MISSING` | Listwise silme | `n_dropped > 0` → `warn`; silinen satır `data_summary` içinde |
| `CTRL-MIN-N` | Hesaplanabilir tablo | `N ≥ 1` ve `df ≥ 1`; aksi halde hesap yapılmaz, hata |
| `CTRL-INDEP` | Gözlemlerin bağımsızlığı | `timestamp` varsa runs testi `p >= 0.05` → `pass`; `timestamp` varsa runs testi `p < 0.05` → `warn` (otokorelasyon işareti, sonucu dikkatli yorumla); `timestamp` yoksa ve kullanıcı beyanı yoksa → `warn` (bağımsızlık teyit edilemez, beyan edilmesi önerilir); `timestamp` yoksa ve kullanıcı "bağımsız" beyan ettiyse → `pass` |
| `CTRL-EXP-COUNT` | Beklenen frekans | `E ≥ 5` → `pass`; `1 ≤ E < 5` → `warn`; `E < 1` → `fail`; 2×2'de Fisher zorunlu |
| `CTRL-OUTLIER` | Hücre aykırılığı | Uygulanmaz: frekans tablosunda Grubbs testi uygulanmaz; tek hücre silinmez |

- GOF'ta `E_i = n · p_i`; bağımsızlıkta `E_ij = (satır toplamı_i × sütun toplamı_j) / N`.
- 2×2 tabloda herhangi bir `E < 5` ise Fisher önerilir; `E < 1` ise Fisher zorunludur.
- `E < 1` bulunan r×c tabloda standart Fisher 2×2 uygulanamaz; sonuç `reference_only: true` olur ve exact/Monte Carlo yöntem önerilir.
- Herhangi bir `fail`, ortak zarf kuralı gereği sonucu `reference_only: true` yapar.
- Gözlemler bağımsız değilse p-değeri güvenilmez; hücreleri birleştirmek yalnız alan uzmanı kararıyla önerilir.

## 5. Hesap

### 5.1 Ki-kare bağımsızlık testi

`χ² = Σ (O_ij − E_ij)² / E_ij`, `df = (r − 1)(c − 1)`.

- `p = P(χ²_df ≥ χ²_observed)`.
- 2×2 ve `correction=true` ise: `χ²_Yates = Σ (|O_ij − E_ij| − 0.5)² / E_ij`.
- Yates düzeltmesi yalnız `df=1` için uygulanır; r×c tabloda uygulanmaz.

### 5.2 Ki-kare uyum iyiliği

`χ² = Σ (O_i − E_i)² / E_i`, `E_i = n · p_i`, `df = k − 1 − m`.

- `m`: veriden tahmin edilen parametre sayısı; kullanıcı sabit olasılık verirse `m=0`.
- `p = P(χ²_df ≥ χ²_observed)`.

### 5.3 Cramér's V

`V = sqrt(χ² / (N · min(r−1, c−1)))`, aralık `[0,1]`.

Etiket: `V < 0.10` → `zayıf`; `0.10 ≤ V < 0.30` → `orta`; `V ≥ 0.30` → `güçlü`.

### 5.4 Odds ratio ve güven aralığı

2×2 tablo `[[a,b],[c,d]]` için:

`OR = (a·d) / (b·c)`.

Wald log güven aralığı:

`log(OR) ± z_(1−α/2) · sqrt(1/a + 1/b + 1/c + 1/d)`;

`CI = exp(log(OR) ± z_(1−α/2) · SE_logOR)`.

- Sıfır hücre varsa log-Wald tanımsızdır; her hücreye `0.5` ekleyen Haldane–Anscombe düzeltmesi kullanılır ve yöntem `method` alanında belirtilir.
- OR `>1`: grup/satır 1'in olay riski daha yüksek; `OR=1`: fark yok; `OR<1`: daha düşük.
- `ci_low`, `ci_high` 2×2 için OR sınırlarıdır; r×c ve GOF için `null`.

### 5.5 Fisher kesin testi

- Sabit kenar toplamları koşullu olasılıkla dağılımın tüm olası tabloları üzerinden iki taraflı p hesaplanır.
- Tercih sırası: `p_two_sided`, Fisher'ın iki taraflı tanımı; tek yönlü seçeneklerde küçük olasılık kuyruğu.
- `method: "fisher"` ise `statistic=null`, odds ratio `results.odds_ratio` alanındadır.
- Fisher 2×2 dışındaki tablolar için doğrudan uygulanmaz.

### 5.6 Grafik önerisi

- **100% yığılmış bar grafik (stacked bar chart):** Her sütunda satır yüzdeleri gösterilir; sütunlar %100'e normalize edilir.
- **Mozaik grafik (mosaic plot):** Her hücrein alanı gözlenen frekansla orantılıdır; artıklar (residuals) ayrı renklenirse sapma görünür.
- Grafikler test sonucunu değiştirmez; ham frekans ve yüzde etiketleri birlikte gösterilir.

## 6. Çıktı şeması

Ortak zarf: `00-index.md` §2. `results` içindeki skaler anahtarlar:

| Anahtar | Tip | Açıklama |
|---------|-----|----------|
| `statistic` | float/null | Ki-kare `χ²`; Fisher için `null` |
| `p` | float | Ham p-değeri |
| `df` | float | Ki-kare serbestlik derecesi; Fisher için `null` |
| `effect_size` | float/null | Bağımsızlıkta Cramér's V; GOF'ta `null` |
| `effect_size_label` | string/null | `zayıf` / `orta` / `güçlü` |
| `ci_low`, `ci_high` | float/null | 2×2 odds ratio CI sınırları |
| `power`, `n_required` | null | Bu analizde hesaplanmaz |

Ek alanlar: `method`, `statistic_name`, `odds_ratio`, `odds_ratio_ci_low`, `odds_ratio_ci_high`, `expected_counts`, `cell_percentages`, `n_used`, `n_dropped`, `reference_only`.

Tüm floatlar `round(x, 6)`; `p_display` ortak kuralıyla üretilir.

## 7. Kenar durumlar

| Durum | Davranış |
|-------|----------|
| `df=0` veya negatif | Hesaplama yapılmaz; hata |
| Sıfır kenar toplamı | Hata; hücre sessizce silinmez |
| `E=0` | Yapısal boşluk veya uyuşmazlık; `CTRL-EXP-COUNT` `fail` |
| 2×2, `1≤E<5` | Ki-kare hesaplanır, `warn`; Fisher önerilir |
| 2×2, `E<1` | Fisher zorunlu; `CTRL-EXP-COUNT` `fail`, `reference_only=true` |
| r×c, `E<1` | Standart ki-kare `reference_only`; exact/Monte Carlo önerilir |
| Sıfır hücreli 2×2 | OR ve Wald CI için `+0.5` düzeltmesi; düzeltme yöntemi raporlanır |
| Çok büyük N | Ki-kare istatistiği duyarlı olabilir; OR ve CI ile birlikte raporlanır |
| `expected_probs` toplamı 1 değil | `abs(sum−1) > 1e-12` → hata |
| `n_dropped > 0` | Sonuç üretilir; `warn` ve silinen sayı raporlanır |

## 8. Yorum şablonu

- **p `< 0.05`, E≥5:** “*Kategorik değişkenler arasında istatistiksel olarak anlamlı bir ilişki bulundu* (χ²(df)=…, p=…, Cramér's V=…). Bu sonuç nedensellik kanıtı değildir.”
- **p `< 0.05`, 1≤E<5:** “*İlişki yönde ve p-değeri anlamlıdır; ancak küçük beklenen frekans nedeniyle Fisher kesin testi ile doğrulanmalıdır.*”
- **p `< 0.05`, E<1:** “*Ki-kare sonucu referans niteliğindedir; 2×2 için Fisher kesin sonucu esas alınmalıdır.*”
- **p `≥ 0.05`:** “*Bu örneklemde ilişki bulunamadı; bu, ilişkinin yokluğunun kanıtı değildir.*”
- **GOF, p `< 0.05`:** “*Gözlenen frekanslar referans dağılımdan anlamlı biçimde sapmaktadır.*”
- **GOF, p `≥ 0.05`:** “*Gözlenen frekanslarla referans dağılım arasında anlamlı uyuşmazlık bulunmadı.*”
- **Odds ratio CI 1'i içeriyorsa:** “*Etki yönü güven aralığında anlamlı değildir.*”

## 9. Referans

- Agresti, A., *An Introduction to Categorical Data Analysis*, 3rd Ed., Wiley, 2013.
- Cochran, W.G., “Some Methods of Significance Testing for Contingency Tables”, *Biometrics*, 1954.
- Fisher, R.A., “The Mathematical Utilisation of Multiple Measurements”, *Annals of Eugenics*, 1922.
- Yates, F., “The Analysis of Contingency Tables”, 2nd Ed., Griffin, 1949.
- Cramér, H., *Mathematical Methods of Statistics*, Princeton University Press, 1946.
- NIST/SEMATECH e-Handbook of Statistical Methods, §1.3.5 ve §7.
- `scipy.stats.chi2_contingency` ve `scipy.stats.fisher_exact` resmi dokümantasyonu.

---

## Geliştirici Notları

Önerilen saf Python arayüzleri:

```python
chi_square_independence(table, *, method="auto", correction=True, alpha=0.05, ci_level=0.95)
chi_square_goodness_of_fit(observed, expected_probs, *, alpha=0.05)
fisher_exact_2x2(table, *, alternative="two-sided", alpha=0.05, ci_level=0.95)
```

- `table`: tam sayı 2B dizi; `observed`: tam sayı 1B dizi; oranlar `[0,1]` aralığında olmalıdır.
- Uygulama sırası: şema doğrula → kenar toplamları → E hesapla → `CTRL-EXP-COUNT` → yöntem seç → test → OR/CI → zarf.
- `method="auto"` 2×2 ve herhangi bir `E<1` ise Fisher'ı seçer; 2×2 ve `1≤E<5` ise Yates'li ki-kareyi `warn` ile üretir ve Fisher'ı önerir.
- Eşlik testi toleransı: istatistik `atol=1e-10, rtol=1e-7`; p `atol=1e-10`; df tam sayı; E `atol=1e-12`; OR ve V `atol=1e-10`.
- `scipy.stats.chi2_contingency` çıktısıyla istatistik/p karşılaştırmasında `atol=1e-10`; Fisher çıktısıyla p karşılaştırmasında `atol=1e-12`.
- `p_display` yalnız UI katmanında üretilir; API ham `p` döner.

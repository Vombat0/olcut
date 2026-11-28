# Eşleştirilmiş t Testi (Paired Samples t-Test)

**Dosya:** `05-paired-t.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz kodu:** `basic/05-paired-t`  
**İlişki:** `00-index.md` §2 (ortak çıkış zarfı), §3 (ortak kontrol bileşenleri), §4 (minimum n)

---

## 1. Amaç

İki bağlı (eşleştirilmiş) ölçüm arasında ortalama farkın sıfırdan farklı olup olmadığını test eder. Kalite mühendisi şu iş sorusunu yanıtlar: *"İki farklı ölçüm yöntemi, iki işlem veya iki zaman noktası arasındaki fark sistematik mi, yoksa rastgele değişim mi?"*

Kullanım senaryoları:

- Ön-sonra (before/after) ölçümler: kalite geliştirmesi öncesi ve sonrası çap parcalarda aynı critical boyutun ölçülmesi.
- İki farklı operatör / iki farklı cihaz ile aynı parçaların tekrarlı ölçümü (gauge repeatability bağlamında).
- Aynı parçanın iki farklı sıcaklıkta veya iki farklı koşulta ölçümü.

Girdi: tek bir noktadan iki değer çifti (paired / repeated measures). Her gözlem aynı birimden iki kez ölçülür.

Bağımsızlık kuralı: çiftler birbirinden bağımsızdır; çiftin içindeki iki ölçüm bağımlı olması beklenir ve bu Durum testin gücünü artırır.

---

## 2. Girdiler

| Kolon rolü | Ad (örnek) | Veri tipi | Açıklama |
|------------|------------|-----------|----------|
| Değer kolonu 1 | `before` | Sayısal (continuous) | İlk ölçüm (pre / baseline) |
| Değer kolonu 2 | `after` | Sayısal (continuous) | İkinci ölçüm (post / treatment) |
| Kimlik kolonu (opsiyonel) | `part_id` | Kategorik / metin | Aynı parçanın iki ölçümünü eşleştirmek için anahtar; kolon yoksa sıra numarasıyla eşleştirilir |

- Her iki kolon da aynı uzunlukta olmalıdır (eşleşen satır sayısı eşittir).
- Eksik değer: iki değerden biri eksikse o çift listwise silinir (`CTRL-MISSING`).
- Minimum örneklem: **çift sayısı n ≥ 2** (`CTRL-MIN-N`, index §4). df = n − 1 ≥ 1 gerekir.
- Eksik varsa: `n_raw` (toplam çift) ve `n_used` (kullanılan çift) raporlanır.

---

## 3. Seçenekler

| Seçenek | Varsayılan | Açıklama |
|---------|------------|----------|
| `alpha` | 0.05 | Anlamlılık düzeyi (Type I error riski) |
| `alternative` | `"two-sided"` | `"two-sided"` (fark ≠ 0), `"less"` (fark < 0), `"greater"` (fark > 0) |
| `ci_level` | 0.95 | Güven aralığı düzeyi |
| `effect_size_method` | `"cohen_d_z"` | `"cohen_d_z"` (farkların SD'sine göre), `"cohen_d_rm"` (korelasyon düzeltmeli tekrarlı Ölçüm, seçenek) |

---

## 4. Varsayımlar ve Kontroller

En ayrıntılı bölüm. Her varsayım için: kontrol yöntemi, kesin eşik, geçti/uyarı/kaldı sınıflandırması, Türkçe uyarı metni, çözüm önerisi.

### 4.1 Ortak Kontrol Bileşenleri (index §3)

| ID | İçerir mi? | Not |
|----|-----------|-----|
| `CTRL-MISSING` | Evet | Listwise silme; `n_raw`, `n_used`, `n_dropped`, `drop_reason` raporu |
| `CTRL-MIN-N` | Evet | n ≥ 2 çift; sağlamazsa hesaplama yapılmaz, hata döner |
| `CTRL-INDEP` | Evet | `timestamp` varsa runs testi; yoksa kullanıcı teyidi; cf. 02-normality §4 |
| `CTRL-NORM` | Evet | Farkların normallik bataryası (AD birincil n≥8, SW 3≤n≤5000, RJ 4≤n≤1000) |
| `CTRL-OUTLIER` | Evet | Grubbs, G_max > G_krit → `warn`, değer atılmaz |

### 4.2 Varsayım CTRL-NORM — Farkların Normalligi (Paired Difference Normality)

- **Kontrol yöntemi:** Farklar `dᵢ = afterᵢ − beforeᵢ` oluşturulur. Anderson-Darling (birincil, n ≥ 8) + Shapiro-Wilk (3 ≤ n ≤ 5000) + Ryan-Joiner (4 ≤ n ≤ 1000). Ayrıntı `02-normality.md` §4.
- **Kesin eşik:** AD / SW / RJ p ≥ 0.05 → normal kabul edilir.
- **Sınıflandırma:**
  - Tüm p ≥ 0.05 → `pass`.
  - En az biri 0.01 ≤ p < 0.05, biri p < 0.01 yok → `warn`.
  - En az biri p < 0.01 → `fail`.
- **Türkçe uyarı metni (`fail`):** `"Farkların dağılımı normal değildir (p < 0,01). Eşleştirilmiş t testi sonuçları güvenilmez olabilir; Wilcoxon signed-rank testi önerilir."`
- **Türkçe uyarı metni (`warn`):** `"Farkların normalliği sınırlıdır (0,01 ≤ p < 0,05). Küçük örneklemde t testi dayanıklıdır, ancak dikkatli yorumlayın."`
- **Çözüm önerisi:** Wilcoxon signed-rank testi (`12-nonparametric.md`), veri dönüşümü, veya genişletilmiş örneklem.

### 4.3 Varsayım CTRL-INDEP — Çiftler Arası Bağımsızlık

- **Kontrol yöntemi:** `timestamp` varsa zaman serisine göre runs testi (Wald-Wolfowitz); yoksa kullanıcı teyidi (veri giriş sırası = ölçüm sırası kabul edilir).
- **Kesin eşik:** Runs testi p ≥ 0.05 → bağımsız kabul edilir.
- **Sınıflandırma:**
  - p ≥ 0.05 → `pass`.
  - 0.01 ≤ p < 0.05 → `warn`.
  - p < 0.01 → `fail`.
- **Türkçe uyarı metni (`fail`):** `"Çiftler arasında otomatik korelasyon tespit edildi (runs testi p < 0,01). Bağımsızlık ihlali p-değerini otturabilir."`
- **Türkçe uyarı metni (`warn`):** `"Çiftler arasında zayıf otomatik korelasyon işareti var (0,01 ≤ p < 0,05)."`
- **Çözüm önerisi:** Zaman sırasına dizebilirseniz bloklaştırılmış analiz; yoksa kullanıcı onayıyla devam edilir ve yorumda kısıtlama notu eklenir.

### 4.4 Varsayım CTRL-OUTLIER — Farklardaki Aykırı Değer

- **Kontrol yöntemi:** Grubus testi farklar `dᵢ` üzerinde; G_max > G_krit → `warn`.
- **Kesin eşik:** G_krit = (n−1) / √n × √[ t²_(α/(2n), n−2) / (n−2 + t²_(α/(2n), n−2)) ], α = 0.05.
- **Sınıflandırma:** G_max > G_krit → `warn`; aksi → `pass`. (Hiçbir zaman `fail` değil.)
- **Türkçe uyarı metni:** `"Farkların arasında aykırı değer tespit edildi (Grubbs testi). Değer atılmaz, yalnızca işaretlenir."`
- **Çözüm önerisi:** Değerin ölçüm hatası olup olmadığı kontrol edilir; hataysa düzeltülür veya çıkarılır, işlem tekrarlanır.

---

## 5. Hesap

Farklar: `dᵢ = x₂ᵢ − x₁ᵢ` (i = 1 … n)

### 5.1 Temel istatistikler

- Farkların ortalaması: `d̄ = (1/n) × Σ dᵢ`
- Farkların örneklem standart sapması: `s_d = √[ Σ(dᵢ − d̄)² / (n − 1) ]`
- Standart hata: `SE_d = s_d / √n`

### 5.2 Test istatistiği

- **t istatistiği:** `t = d̄ / SE_d = d̄ × √n / s_d`
- **Serbestlik derecesi:** `df = n − 1`
- **p-değeri:** t dağılımı, df serbestliği, iki yönlü (alternative `"two-sided"`); tek yönlü için tek tail.

### 5.3 Güven Aralığı (CI) — d̄ için

- Kritik değer: `t_crit = t_(1 − α/2, df)` (iki yönlü)
- `ci_low = d̄ − t_crit × SE_d`
- `ci_high = d̄ + t_crit × SE_d`
- Tek yönlü ise ilgili tek taraf sınırı kullanılır.

### 5.4 Etki Büyüklüğü — Cohen's d_z (zorunlu)

- `d_z = d̄ / s_d` (fark ortalaması / farkların standart sapması)
- Eşikler (Cohen, 1988): |d| < 0.20 → yok/saçma; 0.20 ≤ |d| < 0.50 → `küçük`; 0.50 ≤ |d| < 0.80 → `orta`; |d| ≥ 0.80 → `büyük`.
- `effect_size_label` = `"küçük"` / `"orta"` / `"büyük"`.
- İsteğe bağlı (korelasyon düzeltmeli): `d_rm = d_z × √[ 2(1 − r) ]`, burada r = x₁ ile x₂ arasındaki Pearson korelasyonu.

### 5.5 Tam formül seti (birebir uygulanabilir)

```
d_i      = x2_i − x1_i
d_bar    = mean(d)
s_d      = std(d, ddof=1)
SE_d     = s_d / sqrt(n)
t        = d_bar / SE_d
df       = n − 1
p        = 2 × (1 − CDF_t(|t|, df))        [two-sided]
t_crit   = PPF_t(1 − α/2, df)
ci_low   = d_bar − t_crit × SE_d
ci_high  = d_bar + t_crit × SE_d
d_z      = d_bar / s_d
```

---

## 6. Çıktı Şeması

Aşağıdaki JSON yapısı `00-index.md` §2 ortak zarfına uygun olarak doldurulur.

### 6.1 Skaler anahtarlar (results)

| Anahtar | Anlamı | Biçim / Örnek |
|--------|--------|--------------|
| `statistic` | t istatistiği | float, 6 hane, ör. `2.314567` |
| `p` | Ham p-değeri | float, 6 hane, ör. `0.023456` |
| `p_display` | UI gösterimi | `"<0,001"` veya `"0,023"` |
| `df` | n − 1 | float, ör. `29.0` |
| `effect_size` | Cohen's d_z | float, 6 hane |
| `effect_size_label` | `"küçük"` / `"orta"` / `"büyük"` | string |
| `ci_low` | CI alt sınırı (d̄) | float, 6 hane |
| `ci_high` | CI üst sınırı (d̄) | float, 6 hane |
| `ci_level` | Güven düzeyi | float, ör. `0.95` |
| `alpha` | Anlamlılık | float, ör. `0.05` |
| `alternative` | Yön | `"two-sided"` / `"less"` / `"greater"` |

### 6.2 Tablolar

| Tablo ID | Sütunlar (onaylı ondalık hane) | Satır içeriği |
|----------|--------------------------------|---------------|
| `difference_stats` | `n` (0), `mean_diff` (4), `sd_diff` (4), `se_diff` (4), `t` (4), `df` (1), `p` (4), `ci_low` (4), `ci_high` (4) | tek satır |
| `effect_size` | `metric` (metin), `value` (3), `label` (metin), `interpretation` (metin) | tek satır |

### 6.3 Uyarılar (`warnings`)

- `n_dropped > 0`: `"X çift eksik değer nedeniyle silindi."`
- `CTRL-NORM` warn/fail: uygun metin §4.2'dan.
- `CTRL-INDEP` warn/fail: uygun metin §4.3'dan.
- `CTRL-OUTLIER` warn: uygun metin §4.4'dan.

### 6.4 Yorum (`interpretation`)

| Şablon ID | Koşul | Metin kalıbı (Türkçe) |
|-----------|-------|----------------------|
| `T05-SIG` | p < α ve CI 0'ı içermiyor | `"İki ölçüm arasında istatistiksel olarak anlamlı bir fark tespit edildi (t = {t}, p {p_display}, 95% CI [{ci_low}, {ci_high}]). Etki büyüklüğü {label}."` |
| `T05-NS` | p ≥ α veya CI 0'ı içeriyor | `"İki ölçüm arasında istatistiksel olarak anlamlı bir fark tespit edilmedi (t = {t}, p {p_display}, 95% CI [{ci_low}, {ci_high}])."` |
| `T05-ASSUMP-FAIL` | CTRL-NORM = fail | `"Farkların normalliği ihlal edildiği için sonuç yalnızca referans sayılır; Wilcoxon signed-rank testi önerilir."` |

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| **Sıfır varyans** (tüm farklar aynı, s_d = 0) | `SE_d = 0` → `t` tanımsız. `p = null`, `statistic = null`, `reference_only: true`, uyarı: `"Tüm farklar aynı; varyans sıfır, t testi hesaplanamaz."` |
| **Tek gözlem** (n = 1) | df = 0. Minimum n sağlanmaz → hesaplama yapılmaz, hata döner (index §4). |
| **Aynı değerler** (x₁ = x₂ tüm çiftlerde) | d̄ = 0, s_d = 0 → sıfır varyans kuralı uygulanır. |
| **Aşırı küçük p** | p < 0.001 → `p_display = "<0,001"`, ham `p` 6 hane tutulur. |
| **Çok büyük n** | Sınır yok; n ≥ 2 yeterli. Büyük n'de küçük farklar da anlamlı çıkabilir (etki büyüklüğe bakın). |
| **Eksik veri** | İki değerden biri eksikse çift silinir; `n_used` güncellenir. Tüm çiftler eksikse hata. |
| **np < 5** | Bu testte geçerli değil (oran testine aittir). |

---

## 8. Yorum Şablonu

Düz Türkçe cümle kalıpları, koşullu varyantlarla.

### 8.1 Anlamlı sonuç (p < α)

- `"İki ölçüm arasında istatistiksel olarak anlamlı bir fark var (p {p_display}). Ortalama fark {mean_diff} ve 95% güven aralığı [{ci_low}, {ci_high}]. Bu aralık sıfırı içermiyor, bu yüzden fark sıfırdan farklı."`
- Etki varyantı:
  - `|d_z| < 0.20`: `"Ancak etki büyüklüğü çok küçük (d = {d_z}), pratik önemi sınırlı olabilir."`
  - `0.20 ≤ |d_z| < 0.50`: `"Etki büyüklüğü küçük (d = {d_z})."`
  - `0.50 ≤ |d_z| < 0.80`: `"Etki büyüklüğü orta (d = {d_z})."`
  - `|d_z| ≥ 0.80`: `"Etki büyüklüğü büyük (d = {d_z})."`

### 8.2 Anlamlı değil (p ≥ α)

- `"İki ölçüm arasında istatistiksel olarak anlamlı bir fark yok (p {p_display}). Ortalama fark {mean_diff} ve 95% güven aralığı [{ci_low}, {ci_high}]. Bu aralık sıfırı içeriyor."`

### 8.3 Varsayım ihlali var (CTRL-NORM = fail)

- `"Farkların normal dağılma varsayımı ihlallenmiş. Sonuç参照 (reference_only) sayılır; Wilcoxon signed-rank testi önerilir."`
- `"Varsayım ihlali var, ancak örneklem büyükse (n ≥ 30) t testi dayanıklıdır; sonuç dikkatli yorumlanabilir."`

### 8.4 Varsayım ihlali yok

- `"Varsayımlar sağlandı. Sonuç güvenilir."`

---

## 9. Referans

- Montgomery, D.C. & Runger, G.C., *Applied Statistics and Probability for Engineers*, 7th Ed., Wiley — paired t-test tanımları.
- Cohen, J., *Statistical Power Analysis for the Behavioral Sciences*, 2nd Ed. (1988) — Cohen's d_z etki büyüklüğü eşikleri.
- NIST/SEMATECH e-Handbook of Statistical Methods, §7.4.4 — paired t test.
- Hogg, R.V., McKean, J.W., Craig, A.T., *Introduction to Mathematical Statistics*, 8th Ed. — t dağılımı ve güven aralıkları.
- Wilcoxon signed-rank testi alternatifi: Siegel & Castellan, *Nonparametric Statistics for the Behavioral Sciences*, 2nd Ed.

---

## Geliştirici Notları

- **Python eşlik testi:** `scipy.stats.ttest_rel(x1, x2, alternative=...)`, `nan_policy='omit'` ile eksik çiftleri siler; sonuç `statistic` ve `pvalue` döndürür. `df = n_used − 1` manuel hesaplanır.
- **Güven aralığı:** `d̄ ± t_crit × SE_d` formülüyle hesaplanır; `scipy.stats.t.interval` ile karşılaştırılmalı (aynı sonuç).
- **Cohen's d_z:** `d̄ / s_d`; `scipy.stats` doğrudan sağlanmadığı için elle hesaplanır ve `02-normality.md` / `12-nonparametric.md` ile tutarlı tutulur.
- **Wilcoxon alternatifi:** `scipy.stats.wilcoxon(x1, x2, alternative=...)` (CTRL-NORM = fail olduğunda önerilir).
- **Sayısal eşlik:** `statistic`, `p`, `df`, `ci_low`, `ci_high` değerleri `scipy.stats.ttest_rel` ile birebir eşleşmeli; `p_display` UI tarafında Türkçe virgülle biçimlendirilir.
- Tüm floatlar `round(x, 6)`; CI uçları 6 ondalık, UI'da 4 ondalık.

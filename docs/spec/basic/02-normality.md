# Normallik Testleri Spesifikasyonu

**Dosya:** `02-normality.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz ID:** `basic/02-normality`  
**Referans:** Shapiro & Wilk (1965); Ryan & Joiner (1976); D'Agostino & Stephens (1986) *Goodness-of-Fit Techniques*, Ch. 9; Stephens (1974) "EDF Statistics for Goodness of Fit"; NIST e-Handbook §1.3.5.14; AIAG SPC 2nd Ed. §3.3

---

## 1. Amaç

Bu analiz, **tek bir sayısal değişkenin** normal dağılıma uyup uymadığını test eder. Kalite mühendisi şu durumlarda kullanır:

- SPC kartı (X̄-R, X̄-S) kurulumundan önce alt grup verilerinin normallik varsayımını doğrulamak için
- t testi, ANOVA, regresyon gibi parametrik testlerin varsayım kontrolü için (03, 04, 05, 07, 09, 10)
- Süreç yeterlilik indeksleri (Cp/Cpk) hesaplamadan önce
- Veri dönüşümü (Box-Cox, log, sqrt) gerekip gerekmediğine karar vermek için

**Cevapladığı iş sorusu:** "Bu ölçümler normal dağılımdan geliyor mu? Parametrik yöntemler güvenli mi?"

---

## 2. Girdiler

| Parametre | Tip | Zorunlu | Açıklama |
|-----------|-----|---------|----------|
| `value_col` | string | Evet | Sayısal ölçüm kolonu |
| `group_col` | string | Hayır | İsteğe bağlı gruplama; her grup için ayrı test |

**Veri tipi:** `float64`  
**Minimum örneklem:** `n ≥ 3` (Shapiro-Wilk), `n ≥ 4` (Ryan-Joiner), `n ≥ 8` önerilir (Anderson-Darling gücü için)  
**Eksik veri:** `CTRL-MISSING`  
**Aykırı değer:** `CTRL-OUTLIER` (Grubbs, işaretleme ama atma)

---

## 3. Seçenekler

| Seçenek | Tip | Varsayılan | Açıklama |
|---------|-----|------------|----------|
| `alpha` | float | `0.05` | Anlamlılık düzeyi; `p < alpha` → normallik reddedilir |
| `tests` | array[string] | `["anderson_darling", "shapiro_wilk", "ryan_joiner"]` | Çalıştırılacak testler; en az biri seçilmeli |
| `ad_version` | string | `"stephens_1974"` | AD p-değeri hesaplama yöntemi: `"stephens_1974"` (modifiye A²*), `"marsaglia_2004"` (yüksek hassasiyet) |
| `sw_method` | string | `"exact"` | SW yöntemi: `"exact"` (n≤5000), `"approx"` (n>5000, Royston) |
| `rj_method` | string | `"exact"` | RJ yöntemi: `"exact"` (n≤1000), `"approx"` (n>1000) |
| `report_all` | boolean | `true` | `true` → üç testin hepsi raporlanır; `false` → sadece birincil (AD) |

---

## 4. Varsayımlar ve Kontroller

Bu analiz **kendi başına bir varsayım testidir**; diğer analizler bu bataryayı `CTRL-NORM` ID'siyle çağırır.

| ID | Adı | Kontrol Yöntemi | Eşik | Durum | Uyarı Metni (TR) | Çözüm Önerisi (TR) |
|----|-----|-----------------|------|-------|------------------|-------------------|
| `CTRL-MISSING` | Eksik veri | Listwise silme | `n_dropped > 0` | `warn` | `"{n_dropped} satır eksik veri nedeniyle çıkarıldı."` | `"Eksik veri mekanizmasını inceleyin; MCAR ise listwise kabul edilebilir."` |
| `CTRL-MIN-N` | Minimum n | `n_used ≥ 3` | `n_used < 3` | `fail` | `"Gözlem sayısı n={n_used} < 3; normallik testi yapılamaz."` | `"En az 3 gözlem toplayın; n ≥ 8 önerilir (AD gücü için)."` |
| `CTRL-MIN-N-AD` | AD için n yeterliliği | `n_used ≥ 8` | `n_used < 8` | `warn` | `"Anderson-Darling testi için n={n_used} < 8; test gücü düşüktür, sonuçlara dikkatli yorumlayın."` | `"Mümkünse n ≥ 8 toplayın; n < 8'de Shapiro-Wilk birincil kabul edin."` |
| `CTRL-NORM-AD` | Anderson-Darling (birincil) | Modifiye A²* (Stephens 1974) | `p ≥ 0.05` → `pass`<br>`0.01 ≤ p < 0.05` → `warn`<br>`p < 0.01` → `fail` | `pass\|warn\|fail` | `"Anderson-Darling: A²*={A2star:.4f}, p={p:.4f}. Normallik {reddediliyor/şüpheli/sağlanıyor}."` | `"p < 0.01: Veri dönüşümü (log, sqrt, Box-Cox) deneyin; nonparametrik yöntem kullanın."`<br>`0.01 ≤ p < 0.05: Sonuçlara dikkat; parametrik testlerde robust/SE düzeltmesi kullanın."` |
| `CTRL-NORM-SW` | Shapiro-Wilk | W istatistiği (Royston 1992 approx n>5000) | Aynı eşikler (p vs alpha) | `pass\|warn\|fail` | `"Shapiro-Wilk: W={W:.4f}, p={p:.4f}. Normallik {durum}."` | AD ile aynı |
| `CTRL-NORM-RJ` | Ryan-Joiner (Minitab benzeri) | r korelasyon katsayısı (Q-Q eğimi) | Aynı eşikler | `pass\|warn\|fail` | `"Ryan-Joiner: r={r:.4f}, p={p:.4f}. Normallik {durum}."` | AD ile aynı |
| `CTRL-NORM-CONSISTENCY` | Testler arası tutarlılık | 3 testin p-değerleri | Hepsi aynı durum → `pass`<br>2/3 uyuşmazlık → `warn`<br>1/3 (tek test farklı) → `pass` (çoğunluk kuralı) | `pass\|warn` | `"Testler arası tutarsızlık: AD={p_ad:.4f}, SW={p_sw:.4f}, RJ={p_rj:.4f}. Birincil (AD) esas alınır."` | `"Aykırı değer kontrolü yapın (CTRL-OUTLIER); küçük n'de SW, büyük kuyrukta AD daha güçlüdür."` |

**Kural:** Birincil test **Anderson-Darling** (n ≥ 8), ikincil **Shapiro-Wilk** (3 ≤ n ≤ 5000), üçüncül **Ryan-Joiner** (4 ≤ n ≤ 1000). Diğer analizlerde `CTRL-NORM` çağrıldığında bu batarya çalıştırılır; durum en kötü olan (fail > warn > pass) alır, ancak `CTRL-NORM-CONSISTENCY` uyarısı ayrı raporlanır.

---

## 5. Hesap

### 5.1 Anderson-Darling (A²*)

Veri sıralı: $x_{(1)} \leq x_{(2)} \leq ... \leq x_{(N)}$

**Modifiye A²* (Stephens 1974, D'Agostino & Stephens Eq. 9.4):**

$$A^2 = -N - \frac{1}{N}\sum_{i=1}^N (2i-1)\left[\ln\Phi(z_i) + \ln(1-\Phi(z_{N+1-i}))\right]$$

$$z_i = \frac{x_{(i)} - \bar{x}}{s}$$

**Küçük örneklem düzeltmesi (n < 40):**

$$A^{*2} = A^2 \left(1 + \frac{0.75}{N} + \frac{2.25}{N^2}\right)$$

**p-değeri (Stephens 1974, Tablo 4.7 / interp. formül):**

Eğer $A^{*2} \leq 0.2$: $p = 1 - \exp(-13.436 + 101.14 A^{*2} - 223.73 {A^{*2}}^2)$

Eğer $0.2 < A^{*2} \leq 0.34$: $p = 1 - \exp(-8.318 + 42.796 A^{*2} - 59.938 {A^{*2}}^2)$

Eğer $0.34 < A^{*2} \leq 0.6$: $p = \exp(0.9177 - 4.279 A^{*2} - 1.38 {A^{*2}}^2)$

Eğer $A^{*2} > 0.6$: $p = \exp(1.2937 - 5.709 A^{*2} + 0.0186 {A^{*2}}^2)$

> **Not:** `ad_version="marsaglia_2004"` seçilirse Marsaglia & Marsaglia (2004) yüksek hassasiyetli AD p-değeri algoritması kullanılır (scipy `anderson_ksamp` içinde değil; `statsmodels.stats.diagnostic.normal_ad` veya özel implementasyon).

### 5.2 Shapiro-Wilk (W)

$n \leq 5000$ için tam/approx (Royston 1992):

$$W = \frac{\left(\sum_{i=1}^n a_i x_{(i)}\right)^2}{\sum_{i=1}^n (x_i - \bar{x})^2}$$

$k = \lfloor n/2 \rfloor$, $a_i$ = normal sıralı istatistiklerin beklenen değerlerinden türetilen katsayılar (tablo/algoritmik).

$n > 5000$: Royston approx (logit dönüşümü).

p-değeri: $\ln(1-W)$ üzerinden approx (Royston 1992 Eq. 8).

### 5.3 Ryan-Joiner (r)

Q-Q grafiği korelasyonu:

$$r = \frac{\sum_{i=1}^n (x_{(i)} - \bar{x})(m_i - \bar{m})}{\sqrt{\sum (x_{(i)} - \bar{x})^2 \sum (m_i - \bar{m})^2}}$$

$m_i = \Phi^{-1}\left(\frac{i - 3/8}{n + 1/4}\right)$ (Blom beklenebilir normal skorları)

$n \leq 1000$: Tablo/kritik değerlerden p (Ryan & Joiner 1976 approx).

$n > 1000$: Normale dayalı approx ($r$ Fisher z dönüşümü).

### 5.4 Birleşik Karar (CTRL-NORM için)

| Test | Ağırlık | Not |
|------|---------|-----|
| AD | 1.0 (birincil) | n ≥ 8'de en güçlü; kuyruk hassasiyeti en yüksek |
| SW | 0.8 | n ≤ 5000'de güçlü; simetrik sapmalarda iyi |
| RJ | 0.6 | Minitab varsayılanı; Q-Q eğimi korelasyonu |

**Genel durum:** `worst(AD_status, SW_status, RJ_status)` — `fail > warn > pass`  
**Tutarlılık uyarısı:** `CTRL-NORM-CONSISTENCY` ayrı raporlanır (bkz. §4).

---

## 6. Çıktı Şeması

### 6.1 Skaler Anahtarlar (results)

| Anahtar | Açıklama | Biçim |
|---------|----------|-------|
| `n_used` | Kullanılan gözlem | int |
| `ad_statistic` | A²* (modifiye) | float, 6 hane |
| `ad_p` | AD p-değeri | float, 6 hane |
| `sw_statistic` | W | float, 6 hane |
| `sw_p` | SW p-değeri | float, 6 hane |
| `rj_statistic` | r korelasyon | float, 6 hane |
| `rj_p` | RJ p-değeri | float, 6 hane |
| `overall_status` | `pass` / `warn` / `fail` | string |
| `consistency_warning` | boolean | bool |

### 6.2 Tablolar

| Tablo ID | Sütunlar |
|----------|----------|
| `normality_tests` | `test`, `statistic`, `p`, `p_display`, `status`, `method` |
| `assumptions` | `id`, `name_tr`, `status`, `evidence`, `message_tr`, `solution_tr` |

### 6.3 p_display Kuralı

`p < 0.001` → `"<0,001"`, aksi `f"{p:.3f}".replace(".", ",")`

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| `n_used < 3` | Hata: `"Minimum 3 gözlem gerekli (Shapiro-Wilk için)"` — hesaplanmaz |
| `n_used = 3` | SW çalışır (p approx); AD `warn` (güç düşük); RJ `n≥4` gerekir → atlanır |
| `n_used = 4..7` | AD `warn` + hesaplanır; SW + RJ çalışır |
| `n_used > 5000` | SW Royston approx; RJ approx; AD tam |
| `n_used > 1000` | RJ approx; AD + SW tam |
| `std = 0` (sabit veri) | Tüm testler `p = 0` → `fail`; `warnings`: `"Sıfır varyans: normallik tanımsızdır"` |
| Çok büyük n (N > 10⁶) | AD hesaplanabilir ama p ≈ 0 olacak; `warn`: `"Büyük n'de küçük sapmalar da anlamlı çıkar; pratik anlamlılık (etki büyüklüğü) değerlendirin."` |

---

## 8. Yorum Şablonu

Şablon ID: `T02-NORM`

**Temel cümle:**
> "`{value_col}` değişkeni (n={n_used}) için normallik bataryası çalıştırıldı. Birincil test Anderson-Darling (A²*={ad_stat_fmt}, p={ad_p_fmt}) → **{ad_status_tr}**."

**Test detayları (report_all=true ise):**
> "Shapiro-Wilk: W={sw_stat_fmt}, p={sw_p_fmt} → **{sw_status_tr}**. Ryan-Joiner: r={rj_stat_fmt}, p={rj_p_fmt} → **{rj_status_tr}**."

**Durum çevirisi:**
- `pass` → "sağlanıyor"
- `warn` → "şüpheli (sınırda)"
- `fail` → "reddediliyor"

**Genel yorum (overall_status):**
- `pass`: `"Üç test de normallik varsayımını destekliyor. Parametrik yöntemler (t, ANOVA, regresyon, Cp/Cpk) güvenle kullanılabilir."`
- `warn`: `"Testlerden en az biri sınırda/bir uyarı verdi. Parametrik testlerde dikkatli olun; robust standart hata / nonparametrik alternatif değerlendirin."`
- `fail`: `"Normallik reddediliyor. Parametrik test sonuçları **yalnızca referans** olarak kabul edilmeli (reference_only=true). Veri dönüşümü (log, sqrt, Box-Cox) veya nonparametrik yöntemler (12-nonparametric.md) önerilir."`

**Tutarlılık uyarısı (varsa):**
> `"Not: Testler arası tutarsızlık var (AD={ad_p_fmt}, SW={sw_p_fmt}, RJ={rj_p_fmt}). Birincil (AD) esas alındı. Aykırı değerleri ve çarpıklığı inceleyin."`

**Güven Kartı:** `overall_status` → `ok` / `warn` / `risk` (bkz. 00-index.md §2.3)

---

## 9. Referans

- Shapiro, S.S. & Wilk, M.B. (1965). "An Analysis of Variance Test for Normality (Complete Samples)". *Biometrika*, 52(3/4), 591–611.
- Ryan, T.A. & Joiner, B.L. (1976). "Normal Probability Plots and Tests for Normality". *Minitab Technical Report*.
- D'Agostino, R.B. & Stephens, M.A. (Eds.) (1986). *Goodness-of-Fit Techniques*. Marcel Dekker, Ch. 9 (Stephens).
- Stephens, M.A. (1974). "EDF Statistics for Goodness of Fit and Some Comparisons". *J. Am. Stat. Assoc.*, 69(347), 730–737.
- Marsaglia, G. & Marsaglia, J. (2004). "Evaluating the Anderson-Darling Distribution". *J. Stat. Softw.*, 9(2).
- Royston, P. (1992). "Approximating the Shapiro-Wilk W-test for Non-Normality". *Statistics and Computing*, 2(3), 117–119.
- NIST/SEMATECH e-Handbook, §1.3.5.14 (Anderson-Darling), §1.3.5.15 (Shapiro-Wilk).
- AIAG SPC Manual 2nd Ed., Section 3.3 (Normality Assessment).
- scipy.stats.shapiro, scipy.stats.anderson, statsmodels.stats.diagnostic.normal_ad dokümantasyonu.

---

## Geliştirici Notları

| Bileşen | Python Fonksiyonu / Kütüphane | Sayısal Eşlik Testi |
|---------|-------------------------------|---------------------|
| Anderson-Darling (Stephens 1974 A²*) | `scipy.stats.anderson(x, dist='norm')` → döner `statistic` (A²), `critical_values`, `significance_levels` | **UYARI:** `scipy.stats.anderson` **modifiye A²* DEĞİL**, ham A² döner. Küçük n düzeltmesi (1+0.75/n+2.25/n²) **manuel uygulanmalı**. p-değeri için Stephens 1974 formülleri (§5.1) **birebir kodlanmalı**. |
| Anderson-Darling (Marsaglia 2004) | `statsmodels.stats.diagnostic.normal_ad(x)` → `(A2, p)` | Bu fonksiyon Marsaglia 2004 p-değeri verir; `ad_version="marsaglia_2004"` seçilirse bu kullanılır. |
| Shapiro-Wilk | `scipy.stats.shapiro(x)` → `(W, p)` | n ≤ 5000 exact; n > 5000 approx (Royston). `sw_method="exact"` default. |
| Ryan-Joiner | `scipy.stats.probplot(x, dist='norm', fit=False)` → `(theoretical, sample)` → `np.corrcoef` | Minitab RJ p-değeri tablosu yok; approx: Fisher z = 0.5*ln((1+r)/(1-r)), se = 1/sqrt(n-3), z ~ N(0,1). p = 2*(1-Φ(|z|)). |
| Eşikler (pass/warn/fail) | `alpha=0.05` default; `warn` eşiği `0.01` | `fail`: p < 0.01; `warn`: 0.01 ≤ p < 0.05; `pass`: p ≥ 0.05 |

**Kritik Uyarı:** `scipy.stats.anderson` **p-değeri döndürmez**; sadece kritik değerler. Stephens 1974 p-değeri formülleri (§5.1) **manuel implementasyon zorunludur**.  
**Test:** NIST StRD "Normals" veri setleri (örn. `Lottery`, `Michelson`) ile AD A²* ve p karşılaştır. Tolerans: `rtol=1e-6` (p için `atol=1e-4`).  
**CTRL-NORM entegrasyonu:** Diğer analiz dosyaları (03, 04, 05, 07, 09, 10) bu dosyanın §5 formüllerini **çağırır/kopyalar**; bağımsız yeniden yazım yok.
# Tek Örneklem t Testi Spesifikasyonu

**Dosya:** `03-one-sample-t.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz ID:** `basic/03-one-sample-t`  
**Referans:** Montgomery & Runger Ch. 8; NIST e-Handbook §1.3.5.3, §7.2.3; Cohen (1988) Ch. 2; ISO 22514-2:2017 Annex B

---

## 1. Amaç

Bu analiz, **tek bir sayısal değişkenin popülasyon ortalamasının (μ)** belirli bir referans değerden (μ₀) anlamlı derecede farklı olup olmadığını test eder. Kalite mühendisi şu durumlarda kullanır:

- Süreç hedef değerine (target) dayalı olarak merkezlenip merkezlenmediğini kontrol etmek (örn. nominal 10.00 mm)
- Yeni bir süreç/makine/operatör için muayene ölçümlerinin hedeften sapma testi
- Kalibrasyon doğrulaması: standart referans değerine karşı bias testi
- SPC kartı merkez çizgisi (CL) hedefe oturmuş mu kontrolü

**Cevapladığı iş sorusu:** "Bu süreç hedef değerden (μ₀) istatistiksel olarak anlamlı derecede sapmış mı?"

---

## 2. Girdiler

| Parametre | Tip | Zorunlu | Açıklama |
|-----------|-----|---------|----------|
| `value_col` | string | Evet | Sayısal ölçüm kolonu |
| `mu0` | float | Evet | Test edilecek referans ortalama (H₀: μ = μ₀) |
| `group_col` | string | Hayır | İsteğe bağlı gruplama; her grup için ayrı test |

**Veri tipi:** `float64`  
**Minimum örneklem:** `n ≥ 2` (df = n−1 ≥ 1) — `CTRL-MIN-N`  
**Eksik veri:** `CTRL-MISSING`  
**Aykırı değer:** `CTRL-OUTLIER` (Grubbs, işaretleme ama atma)

---

## 3. Seçenekler

| Seçenek | Tip | Varsayılan | Açıklama |
|---------|-----|------------|----------|
| `alpha` | float | `0.05` | Anlamlılık düzeyi |
| `alternative` | string | `"two-sided"` | `"two-sided"` (μ ≠ μ₀), `"less"` (μ < μ₀), `"greater"` (μ > μ₀) |
| `ci_level` | float | `0.95` | Güven aralığı düzeyi (alpha ile bağımsız ayarlanabilir) |
| `mu0` | float | (zorunlu) | H₀ değer; seçenek olarak da geçebilir (girdi öncelikli) |

---

## 4. Varsayımlar ve Kontroller

| ID | Adı | Kontrol Yöntemi | Eşik | Durum | Uyarı Metni (TR) | Çözüm Önerisi (TR) |
|----|-----|-----------------|------|-------|------------------|-------------------|
| `CTRL-MISSING` | Eksik veri | Listwise silme | `n_dropped > 0` | `warn` | `"{n_dropped} satır eksik veri çıkarıldı."` | `"Eksik veri mekanizmasını inceleyin."` |
| `CTRL-MIN-N` | Minimum n | `n_used ≥ 2` | `n_used < 2` | `fail` | `"Gözlem sayısı n={n_used} < 2; t testi yapılamaz (df ≥ 1 gerekli)."` | `"En az 2 gözlem toplayın; n ≥ 30 önerilir (CLT)."` |
| `CTRL-NORM` | Normallik | `CTRL-NORM` bataryası (02-normality.md §4) — AD birincil | `p ≥ 0.05` → `pass`<br>`0.01 ≤ p < 0.05` → `warn`<br>`p < 0.01` → `fail` | `pass\|warn\|fail` | `"Normallik {sağlanıyor/şüpheli/reddediliyor} (AD p={p:.4f})."` | `"fail: n ≥ 30 ise CLT güvenilir; n < 30 ise Wilcoxon signed-rank (12-nonparametric.md) kullanın veya veri dönüşümü deneyin."`<br>`warn: Sonuçları dikkatli yorumlayın; bootstrap CI ekleyin."` |
| `CTRL-OUTLIER` | Aykırı değer | Grubbs G_max (α=0.05) | `G_max > G_crit` | `warn` | `"{k} olası aykırı değer (Grubbs p={p:.4f}). Test sonucu bu değerlerden etkilenebilir."` | `"Aykırı değerlerin nedenini araştırın; Duyarlılık analizi (varsa/yoksa) raporlayın."` |
| `CTRL-INDEP` | Bağımsızlık | `timestamp` varsa Runs testi (Wald-Wolfowitz); yoksa kullanıcı teyidi | Runs p < 0.05 → `warn` | `pass\|warn` | `"Veriler zaman bağımlı olabilir (Runs p={p:.4f}). Bağımsızlık varsayımı şüpheli."` | `"Zaman sıralı verilerde SPC kartı (XmR) kullanın; etkileşimli modelleme (ARIMA) değerlendirin."` |

---

## 5. Hesap

### 5.1 Test İstatistiği

$$\bar{x} = \frac{1}{n}\sum_{i=1}^n x_i, \quad s = \sqrt{\frac{1}{n-1}\sum_{i=1}^n (x_i - \bar{x})^2}$$

$$t = \frac{\bar{x} - \mu_0}{s / \sqrt{n}}$$

**Serbestlik derecesi:** $df = n - 1$

### 5.2 p-Değeri

- `two-sided`: $p = 2 \cdot P(T_{df} \geq |t|) = 2 \cdot (1 - F_{df}(|t|))$
- `less`: $p = P(T_{df} \leq t) = F_{df}(t)$
- `greater`: $p = P(T_{df} \geq t) = 1 - F_{df}(t)$

$F_{df}$: t-dağılımı CDF (scipy `t.cdf` / `t.sf`)

### 5.3 Güven Aralığı (iki taraflı, `ci_level`)

$$\bar{x} \pm t_{1-\alpha/2, df} \cdot \frac{s}{\sqrt{n}}$$

Tek taraflı alternatif için:
- `less`: $(-\infty,\; \bar{x} + t_{1-\alpha, df} \cdot s/\sqrt{n}]$
- `greater`: $[\bar{x} - t_{1-\alpha, df} \cdot s/\sqrt{n},\; \infty)$

### 5.4 Etki Büyüklüğü — Cohen's d (Tek Örneklem)

$$d = \frac{\bar{x} - \mu_0}{s}$$

**Etki büyüklüğü etiketleri (Cohen 1988):**
- `|d| < 0.2` → `negligible` (ihmal edilebilir)
- `0.2 ≤ |d| < 0.5` → `küçük`
- `0.5 ≤ |d| < 0.8` → `orta`
- `|d| ≥ 0.8` → `büyük`

> Not: Tek örneklemde payda **örneklem standart sapması (s)**dır; pooled SD yok.

### 5.5 Güven Aralığı — Etki Büyüklüğü (d)

Non-central t dağılımı yöntemi (Steiger 2004 / MBESS paketi approach):

- Non-centrality parameter: $\lambda = d \sqrt{n}$
- $CI_{\lambda}$: nct dağılımı quantile'ları ile
- $CI_d = CI_{\lambda} / \sqrt{n}$

Basit approx (Hedges & Olkin 1985): $d \pm t_{1-\alpha/2, df} \cdot \sqrt{\frac{1}{n} + \frac{d^2}{2n}}$ — **varsayılan yöntem bu approx'tır**; `exact_nct` seçeneği eklenebilir.

---

## 6. Çıktı Şeması

### 6.1 Skaler Anahtarlar (results)

| Anahtar | Açıklama | Biçim |
|---------|----------|-------|
| `n_used` | Kullanılan gözlem | int |
| `n_dropped` | Atılan eksik | int |
| `mean` | Örneklem ortalaması | float, 6 hane |
| `std` | Örneklem standart sapması | float, 6 hane |
| `se_mean` | Ortalama standart hatası | float, 6 hane |
| `mu0` | H₀ referans değeri | float, 6 hane |
| `statistic` | t istatistiği | float, 6 hane |
| `df` | Serbestlik derecesi | float (int) |
| `p` | Ham p-değeri | float, 6 hane |
| `p_display` | UI p gösterimi | string |
| `ci_low`, `ci_high` | Ortalama CI uçları | float, 6 hane |
| `ci_level` | CI düzeyi | float |
| `effect_size` | Cohen's d | float, 6 hane |
| `effect_size_label` | `negligible` / `küçük` / `orta` / `büyük` | string |
| `ci_d_low`, `ci_d_high` | d güven aralığı | float, 6 hane |

### 6.2 Tablolar

| Tablo ID | Sütunlar |
|----------|----------|
| `t_test` | `parameter`, `value` — satırlar: mean, std, se, mu0, t, df, p, p_display, ci_low, ci_high, ci_level, d, d_label, ci_d_low, ci_d_high |
| `assumptions` | `id`, `name_tr`, `status`, `evidence`, `message_tr`, `solution_tr` |

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| `n_used < 2` | Hata: `"Minimum 2 gözlem gerekli (df = n-1 ≥ 1)"` — hesaplanmaz |
| `n_used = 2` | df=1; t dağılımı çok ağır kuyruklu; `warnings`: `"n=2: test gücü çok düşük, sonuçlara güvenmeyin"` |
| `std = 0` (tüm değerler eşit μ₀'ya) | `t = 0/0` → NaN; `p = 1.0` (H₀ tam uyum); `d = 0`; `warnings`: `"Sıfır varyans: tüm gözlemler μ₀'ya eşit"` |
| `std = 0` ama değerler μ₀'dan farklı | `t = ±∞` (işaretli); `p = 0`; `d = ±∞`; `warnings`: `"Sıfır varyans ama μ₀'dan farklı: sonsuz etki büyüklüğü"` |
| Çok büyük n (N > 10⁶) | `t` çok büyük olur; `p ≈ 0`; `warnings`: `"Büyük n: pratik anlamlılık (d ve CI) odaklanın, p-değeri değil"` |
| `mu0` NaN/Inf | Hata: `"mu0 sayısal olmalı"` |
| `alternative` tek taraflı + `ci_level` ≠ 1-alpha | CI tek taraflı hesaplanır; `warnings`: `"Tek taraflı test: CI tek taraflı (ci_level={ci_level})"` |

---

## 8. Yorum Şablonu

Şablon ID: `T03-ONE-SAMPLE-T`

**Temel cümle:**
> "`{value_col}` (n={n_used}) için tek örneklem t testi: H₀: μ = {mu0_fmt} vs H₁: μ {≠/< />} {mu0_fmt}. t({df_fmt}) = {t_fmt}, p = {p_display}."

**Anlamlılık (p vs alpha):**
- `p < alpha`: `"Sonuç **istatistiksel olarak anlamlı** (p < {alpha_fmt}). Süreç ortalaması hedeften ({mu0_fmt}) farklı."`
- `p ≥ alpha`: `"Sonuç **anlamlı değil** (p ≥ {alpha_fmt}). Hedeften sapma kanıtı yok."`

**Etki büyüklüğü (d):**
- `negligible`: `"Etki büyüklüğü d = {d_fmt} → **ihmal edilebilir**. Pratikte fark yok sayılabilir."`
- `küçük`: `"Etki büyüklüğü d = {d_fmt} → **küçük**. Pratik anlamlılık sınırda."`
- `orta`: `"Etki büyüklüğü d = {d_fmt} → **orta**. Pratikte dikkate değer fark."`
- `büyük`: `"Etki büyüklüğü d = {d_fmt} → **büyük**. Pratikte ciddi sapma."`

**Güven aralığı yorumu:**
> `"{ci_level_pct}% CI [{ci_low_fmt}, {ci_high_fmt}] {mu0_fmt} değerini {içeriyor/içermiyor}. Ortalama bu aralıkta."`

**Varsayım ihlali (CTRL-NORM):**
- `fail` varsa: `"⚠ Normallik varsayımı **başarısız** (AD p={ad_p_fmt}). Bu sonuç **yalnızca referans** olarak kabul edilmeli (reference_only=true). n ≥ 30 ise CLT güvenilir; değilse Wilcoxon signed-rank (12-nonparametric.md) önerilir."`
- `warn` varsa: `"⚠ Normallik **sınırda** (AD p={ad_p_fmt}). Sonuçları dikkatli yorumlayın; bootstrap CI ekleyin."`

**Aykırı değer (CTRL-OUTLIER warn varsa):**
> `"⚠ {k} aykırı değer tespit edildi. Duyarlılık analizi: aykırı değerler hariç t({df2_fmt}) = {t2_fmt}, p = {p2_display}, d = {d2_fmt}."`

**Güven Kartı:** `trust_card` = `ok` (hepsi pass) / `warn` (en az bir warn, fail yok) / `risk` (en az bir fail) — bkz. 00-index.md §2.3

---

## 9. Referans

- Montgomery, D.C. & Runger, G.C., *Applied Statistics and Probability for Engineers*, 7th Ed., Ch. 8 (One-Sample t Test).
- NIST/SEMATECH e-Handbook, §1.3.5.3 (One-Sample t-Test), §7.2.3 (Confidence Intervals).
- Cohen, J. (1988). *Statistical Power Analysis for the Behavioral Sciences*, 2nd Ed. — d thresholds.
- Steiger, J.H. (2004). "Beyond the F test: Effect size confidence intervals and tests of close fit in the analysis of variance and contrast analysis". *Psychol. Methods*, 9(2), 164–182.
- Hedges, L.V. & Olkin, I. (1985). *Statistical Methods for Meta-Analysis*. Academic Press — d CI approx.
- ISO 22514-2:2017, Annex B — Süreç yeterliliği bağlamında tek örneklem test.
- scipy.stats.ttest_1samp, scipy.stats.t.interval, scipy.stats.nct dokümantasyonu.

---

## Geliştirici Notları

| Bileşen | Python Fonksiyonu / Kütüphane | Sayısal Eşlik Testi |
|---------|-------------------------------|---------------------|
| t istatistiği & p | `scipy.stats.ttest_1samp(x, mu0, alternative=alt)` → `(t, p)` | `np.allclose(t_calc, t_scipy, rtol=1e-12)` |
| df | `n - 1` | — |
| CI (ortalama) | `scipy.stats.t.interval(ci_level, df, loc=mean, scale=se)` | — |
| Cohen's d | `d = (mean - mu0) / std` (std ddof=1) | — |
| d CI (approx) | `d ± t_{1-α/2,df} * sqrt(1/n + d²/(2n))` | MBESS `ci.sm(Mean=mean, SD=std, N=n, conf.level=ci_level)` ile karşılaştır |
| d CI (exact, nct) | `scipy.stats.nct.ppf([α/2, 1-α/2], df, nc=d*sqrt(n)) / sqrt(n)` | — |
| Grubbs aykırı | `scipy.stats.outlier_test` (yoksa manuel) | NIST Table 1.3.5.1 |
| Runs testi | `scipy.stats.runstest_1samp` (yoksa `statsmodels.sandbox.stats.runs.runstest_1samp`) | — |

**Önemli:**
- `scipy.stats.ttest_1samp` `alternative` parametresi scipy 1.7+ da vardır; eski sürümde `p/2` mantığıyla manuel ayarlama gerekir.
- `ddof=1` (örneklem std) **her yerde** tutarlı.
- `p_display`: `p < 0.001` → `"<0,001"`, aksi `f"{p:.3f}".replace(".", ",")`.
- `effect_size_label` Türkçe: `negligible` → `"ihmal edilebilir"`, `small` → `"küçük"`, `medium` → `"orta"`, `large` → `"büyük"`.
- `CTRL-NORM` bataryası `02-normality.md` §5 formülleriyle birebir aynı olmalı (kod paylaşımı veya ortak fonksiyon).
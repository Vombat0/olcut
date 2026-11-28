# Tanımlayıcı İstatistikler + Grafiksel Özet Spesifikasyonu

**Dosya:** `01-descriptive.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz ID:** `basic/01-descriptive`  
**Referans:** Montgomery & Runger Ch. 6; NIST e-Handbook §1.3.5; Cleveland (1993) *Visualizing Data*; Tukey (1977) *EDA*

---

## 1. Amaç

Bu analiz, **tek bir sayısal değişkenin** merkezi eğilim, yayılım, şekil ve aykırı değer yapısını özetler. Kalite mühendisi şu durumlarda kullanır:

- Yeni bir süreç/ürün verisi ilk kez incelendiğinde (veri keşfi)
- SPC kartı kurulumundan önce süreç dağılımını anlamak için
- Normallik, varyans homojenliği gibi sonraki testlerin varsayımlarını ön değerlendirmek için
- Raporlarda "veri özeti" tablosu ve histogram/boxplot/Q-Q grafikleri üretmek için

**Cevapladığı iş sorusu:** "Bu ölçümlerin tipik değeri nedir, ne kadar dağınık, simetrik mi, kuyrukları ağır mı, aykırı değer var mı?"

---

## 2. Girdiler

| Parametre | Tip | Zorunlu | Açıklama |
|-----------|-----|---------|----------|
| `value_col` | string | Evet | Sayısal ölçüm kolonu (örn. `cap`, `weight_mm`, `hardness_hrc`) |
| `group_col` | string | Hayır | İsteğe bağlı gruplama kolonu; verildiğinde her grup için ayrı özet üretilir |
| `by_time` | boolean | Hayır | `true` ise zaman sıralı çalışma (run chart için sıralama kontrolü) |

**Veri tipi:** `value_col` → `float64` (tam sayı da kabul, float'a çevrilir)  
**Minimum örneklem:** `n ≥ 1` (tek gözlemde varyans/standart hata `null` + uyarı)  
**Eksik veri:** `CTRL-MISSING` (listwise silme, sayım raporlanır)  
**Aykırı değer:** `CTRL-OUTLIER` (Grubbs, işaretleme ama **atma**)

---

## 3. Seçenekler

| Seçenek | Tip | Varsayılan | Açıklama |
|---------|-----|------------|----------|
| `alpha` | float | `0.05` | Normallik testi (AD/SW/RJ) için anlamlılık düzeyi; sadece uyarı metninde kullanılır |
| `ci_level` | float | `0.95` | Ortalama ve standart sapma için güven aralığı düzeyi |
| `percentiles` | array[float] | `[0.01, 0.05, 0.10, 0.25, 0.5, 0.75, 0.90, 0.95, 0.99]` | Çeyrekler ve kuyruk yüzdeleri |
| `histogram_bins` | string \| int | `"auto"` | `"auto"` (Freedman-Diaconis), `"sturges"`, `"sqrt"`, veya pozitif tamsayı |
| `qq_line` | string | `"theoretical"` | Q-Q grafiği çizgi tipi: `"theoretical"`, `"45"`, `"robust"` |
| `outlier_policy` | string | `"flag_only"` | `"flag_only"` (varsayılan, Grubbs işaretler), `"none"` (hiç işaretleme) |
| `group_order` | array[string] | `null` | Grupların rapor sıralaması; verilmezse veri sırası/alfabetik |

---

## 4. Varsayımlar ve Kontroller

Her varsayım için: **kontrol yöntemi**, **kesin eşik**, **geçti/uyarı/kaldı** sınıflandırması, **Türkçe uyarı metni**, **çözüm önerisi**.

| ID | Adı | Kontrol Yöntemi | Eşik | Durum | Uyarı Metni (TR) | Çözüm Önerisi (TR) |
|----|-----|-----------------|------|-------|------------------|-------------------|
| `CTRL-MISSING` | Eksik veri | Listwise silme sayımı | `n_dropped > 0` | `warn` | `"{n_dropped} satır eksik veri nedeniyle çıkarıldı (listwise)."` | `"Eksik veri mekanizmasını (MCAR/MAR/MNAR) inceleyin; gerekiyorsa çoklu dolgu (multiple imputation) uygulayın."` |
| `CTRL-MIN-N` | Minimum n | `n_used ≥ 1` | `n_used < 2` | `warn` | `"Gözlem sayısı n={n_used}; varyans, standart hata ve güven aralıkları hesaplanamaz."` | `"Daha fazla veri toplayın; n ≥ 30 önerilir (merkezi limit teoremi için)."` |
| `CTRL-NORM` | Normallik | `anderson_darling` (n≥8), `shapiro_wilk` (3≤n≤5000), `ryan_joiner` (4≤n≤1000) | `p ≥ 0.05` → `pass`<br>`0.01 ≤ p < 0.05` → `warn`<br>`p < 0.01` → `fail` | `pass\|warn\|fail` | `"Normallik reddedildi (AD p={p:.4f}). Dağılım {skew_dir} çarpık / ağır kuyruklu."` | `"Veri dönüşümü (log, sqrt, Box-Cox) deneyin; nonparametrik yöntemleri (012-nonparametric.md) kullanın; SPC için bireysel kart (XmR) tercih edin."` |
| `CTRL-OUTLIER` | Aykırı değer | Grubbs G_max (tek yönlü, α=0.05) | `G_max > G_crit` | `warn` | `"{k} olası aykırı değer tespit edildi (Grubbs p={p:.4f}). Değerler atılmadı."` | `"Aykırı değerlerin nedenini (ölçüm hatası, özel neden) araştırın; Duyarlılık analizi (varsa/ yoksa) yapın."` |
| `CTRL-SKEW` | Çarpıklık | Örneklem çarpıklık katsayısı (g₁) | `\|g₁\| < 0.5` → `pass`<br>`0.5 ≤ \|g₁\| < 1.0` → `warn`<br>`\|g₁\| ≥ 1.0` → `fail` | `pass\|warn\|fail` | `"Dağılım {sağa/sola} çarpık (g₁={g1:.3f}). Ortalama merkezi eğilim için güvenilir olmayabilir."` | `"Medyan ve çeyrekler (IQR) raporlayın; log/sqrt dönüşümü deneyin."` |
| `CTRL-KURT` | Basıklık | Örneklem basıklık katsayısı (g₂, excess kurtosis) | `\|g₂\| < 1.0` → `pass`<br>`1.0 ≤ \|g₂\| < 2.0` → `warn`<br>`\|g₂\| ≥ 2.0` → `fail` | `pass\|warn\|fail` | `"Dağılım {ağır/hafif} kuyruklu (g₂={g2:.3f}). Standart sapma güven aralığı genişleyebilir."` | `"Trimmed mean / Winsorized mean raporlayın; bootstrapped CI kullanın."` |

**Not:** `CTRL-NORM` bataryası `02-normality.md` §4'te tam tanımlıdır; buradan ID ile referans verilir. `CTRL-SKEW` ve `CTRL-KURT` bu dosyaya özgü ek kontroldür.

---

## 5. Hesap

### 5.1 Temel İstatistikler (n_used = N)

| İstatistik | Sembol | Formül | Not |
|------------|--------|--------|-----|
| Ortalama | $\bar{x}$ | $\frac{1}{N}\sum_{i=1}^N x_i$ | — |
| Standart sapma (örneklem) | $s$ | $\sqrt{\frac{1}{N-1}\sum_{i=1}^N (x_i - \bar{x})^2}$ | $N=1$ → `null` |
| Varyans | $s^2$ | $\frac{1}{N-1}\sum_{i=1}^N (x_i - \bar{x})^2$ | $N=1$ → `null` |
| Standart hata (ortalama) | $SE_{\bar{x}}$ | $s / \sqrt{N}$ | $N=1$ → `null` |
| Medyan | $\tilde{x}$ | Sıralı veri ortası (n tek) veya iki orta değer ort. (n çift) | — |
| MAD (Medyan mutlak sapma) | $MAD$ | $1.4826 \times \text{median}(|x_i - \tilde{x}|)$ | Normalde σ tahmincisi |
| Çarpıklık (Fisher g₁) | $g_1$ | $\frac{N}{(N-1)(N-2)} \sum \left(\frac{x_i - \bar{x}}{s}\right)^3$ | $N<3$ → `null` |
| Basıklık (Fisher g₂, excess) | $g_2$ | $\frac{N(N+1)}{(N-1)(N-2)(N-3)} \sum \left(\frac{x_i - \bar{x}}{s}\right)^4 - \frac{3(N-1)^2}{(N-2)(N-3)}$ | $N<4$ → `null` |
| Min / Max | — | $\min(x_i), \max(x_i)$ | — |
| Aralık (Range) | $R$ | $\max - \min$ | — |
| IQR | $Q_3 - Q_1$ | Percentil 75 − Percentil 25 | Lineer interpolasyon |
| CV (Değişim katsayısı) | $CV$ | $s / |\bar{x}| \times 100\%$ | $\bar{x}=0$ → `null` |

### 5.2 Güven Aralıkları

| Parametre | Yöntem | Formül |
|-----------|--------|--------|
| Ortalama CI | t-dağılımı (iki taraflı) | $\bar{x} \pm t_{1-\alpha/2, N-1} \cdot \frac{s}{\sqrt{N}}$ |
| Standart sapma CI | χ²-dağılımı | $\left[ \sqrt{\frac{(N-1)s^2}{\chi^2_{1-\alpha/2, N-1}}}, \sqrt{\frac{(N-1)s^2}{\chi^2_{\alpha/2, N-1}}} \right]$ |
| Varyans CI | χ²-dağılımı | $\left[ \frac{(N-1)s^2}{\chi^2_{1-\alpha/2, N-1}}, \frac{(N-1)s^2}{\chi^2_{\alpha/2, N-1}} \right]$ |
| Medyan CI | Binom (exact, sıralı istatistik) | $[x_{(k_l)}, x_{(k_u)}]$, $k_l = \lfloor N/2 - z_{\alpha/2}\sqrt{N}/2 \rfloor$, $k_u = \lceil N/2 + z_{\alpha/2}\sqrt{N}/2 \rceil$ |

### 5.3 Yüzdeler (Percentile)

Hesaplama yöntemi: **Lineer interpolasyon** (R-7 / scipy default `method="linear"`), `percentiles` dizisindeki her $p$ için.

### 5.4 Histogram Bin Sayısı (Freedman-Diaconis)

$h = 2 \cdot \text{IQR} \cdot N^{-1/3}$, $\text{bins} = \lceil \frac{\max - \min}{h} \rceil$, minimum 5, maksimum 100.

### 5.5 Q-Q Grafiği Noktaları

Teorik kuantiller: $q_i = \Phi^{-1}\left(\frac{i - 0.5}{N}\right)$, $i=1..N$ (normal için). `qq_line="robust"` ise çizgi: $(Q_1, Q_3)$ üzerinden geçen çizgi.

### 5.6 Boxplot İstatistikleri

- Alt uç: $Q_1 - 1.5 \times \text{IQR}$
- Üst uç: $Q_3 + 1.5 \times \text{IQR}$
- Uzak aykırı: $Q_1 - 3 \times \text{IQR}$, $Q_3 + 3 \times \text{IQR}$
- Whisker: uç değerler içinde kalan min/max

---

## 6. Çıktı Şeması

### 6.1 Skaler Anahtarlar (results)

| Anahtar | Açıklama | Biçim |
|---------|----------|-------|
| `n_used` | Kullanılan gözlem sayısı | int |
| `n_dropped` | Eksik/NaN/Inf atılan sayısı | int |
| `mean` | Ortalama | float, 6 hane |
| `std` | Standart sapma | float, 6 hane |
| `var` | Varyans | float, 6 hane |
| `se_mean` | Ortalama standart hatası | float, 6 hane |
| `median` | Medyan | float, 6 hane |
| `mad` | MAD (1.4826 ölçekli) | float, 6 hane |
| `skewness` | Çarpıklık g₁ | float, 6 hane |
| `kurtosis` | Basıklık g₂ (excess) | float, 6 hane |
| `min`, `max` | Min / Max | float, 6 hane |
| `range` | Aralık | float, 6 hane |
| `iqr` | IQR | float, 6 hane |
| `cv` | Değişim katsayısı (%) | float, 4 hane |
| `ci_mean_low`, `ci_mean_high` | Ortalama CI | float, 6 hane |
| `ci_std_low`, `ci_std_high` | Standart sapma CI | float, 6 hane |
| `ci_level` | CI düzeyi | float |

### 6.2 Tablolar

| Tablo ID | Sütunlar | Ondalık |
|----------|----------|---------|
| `summary` | `metric`, `value` | metric-specific (mean: 6, skewness: 4, cv: 2) |
| `percentiles` | `percentile`, `value` | 6 hane |
| `histogram` | `bin_low`, `bin_high`, `count`, `density`, `cum_count`, `cum_pct` | count: int, diğerleri: 6 |
| `boxplot` | `whisker_low`, `q1`, `median`, `q3`, `whisker_high`, `outliers[]` | 6 hane |
| `qq_points` | `theoretical`, `sample` | 6 hane |
| `assumptions` | `id`, `name_tr`, `status`, `evidence`, `message_tr`, `solution_tr` | — |

### 6.3 Grup Bazlı Çıktı (group_col varsa)

Yukarıdaki `summary`, `percentiles`, `histogram`, `boxplot`, `qq_points` her grup için tekrarlanır; `tables[].id` öneki `group_{value}_` olur.

---

## 7. Kenar Durumlar

| Durum | Davranış | Çıktı |
|-------|----------|-------|
| `n_used = 1` | Varyans, SE, CI, çarpıklık, basıklık → `null` | `warnings`: `"n=1: varyans, güven aralığı ve şekil istatistikleri hesaplanamaz"` |
| `n_used = 2` | Varyans/SE hesaplanır; çarpıklık/basıklık `null` | `warnings`: `"n=2: çarpıklık ve basıklık tanımsız"` |
| `std = 0` (tüm değerler eşit) | `cv = null`, `skewness = 0`, `kurtosis = -2` (tanım gereği) | `warnings`: `"Sıfır varyans: tüm gözlemler aynı değer ({val})"` |
| Çok büyük n (N > 10⁶) | Histogram bin sayısı 100'e sabitlenir; Q-Q noktaları 10000'e downsample | `warnings`: `"Büyük veri: histogram/Q-Q örnekleme yapıldı"` |
| `group_col` var ama bir grubun n=0 | O grup atlanır, `warnings` eklenir | — |
| Eksik veri oranı > 50% | `CTRL-MISSING` → `fail` (örneklem yetersiz) | `reference_only: true` |

---

## 8. Yorum Şablonu

Şablon ID: `T01-DESC`

**Temel cümle (her zaman):**
> "Analiz edilen `{value_col}` değişkeninde `{n_used}` gözlem bulundu ({n_dropped} eksik atıldı). Ortalama `{mean_fmt}`, medyan `{median_fmt}`, standart sapma `{std_fmt}` (CV %{cv_fmt})."

**Şekil durumu (koşullu):**
- `CTRL-SKEW = pass` + `CTRL-KURT = pass`: `"Dağılım yaklaşık simetrik ve normal benzeri kuyruk yapısındadır."`
- `CTRL-SKEW = warn/fail` (sağa): `"Dağılım sağa çarpık (g₁={skew_fmt}); ortalama medyanın sağındadır, merkezi eğilim için medyan tercih edilmelidir."`
- `CTRL-SKEW = warn/fail` (sola): `"Dağılım sola çarpık (g₁={skew_fmt}); ortalama medyanın solundadır."`
- `CTRL-KURT = warn/fail` (ağır kuyruk, g₂ > 0): `"Ağır kuyruklu dağılım (g₂={kurt_fmt}); aykırı değer olasılığı normalden yüksektir."`
- `CTRL-KURT = warn/fail` (hafif kuyruk, g₂ < 0): `"Hafif kuyruklu/platıkurtik dağılım (g₂={kurt_fmt}); değerler merkeze yoğunlaşmıştır."`

**Normallik (CTRL-NORM):**
- `pass`: `"Normallik varsayımı sağlanıyor (AD p={p_fmt}). Parametrik testler ve SPC kartları uygundur."`
- `warn`: `"Normallik şüpheli (AD p={p_fmt}). Parametrik testlerde dikkat; nonparametrik alternatif değerlendirin."`
- `fail`: `"Normallik reddediliyor (AD p={p_fmt}). Parametrik test sonuçları 'yalnızca referans' kabul edilmelidir."`

**Aykırı değer (CTRL-OUTLIER):**
- `warn`: `"{k} olası aykırı değer tespit edildi. Bunların süreçteki özel nedenlere mi, yoksa ölçüm hatalarına mı dayandığını araştırın."`

**Güven Kartı metni (trust_card → UI etiketi):**
- `ok` → **Tamam**: "Tüm kontroller geçti; özet güvenilir."
- `warn` → **Dikkat**: "Bazı kontroller uyarı verdi; yorumda dikkatli olun."
- `risk` → **Risk**: "En az bir kritik varsayım başarısız; sonuçlar yalnızca referans için."

---

## 9. Referans

- Montgomery, D.C. & Runger, G.C., *Applied Statistics and Probability for Engineers*, 7th Ed., Ch. 6.
- NIST/SEMATECH e-Handbook of Statistical Methods, §1.3.5 (Descriptive Statistics).
- Cleveland, W.S., *Visualizing Data*, 1993 — histogram bin rules, Q-Q plot.
- Tukey, J.W., *Exploratory Data Analysis*, 1977 — boxplot, five-number summary.
- Hyndman, R.J. & Fan, Y. (1996), "Sample Quantiles in Statistical Packages", *Am. Stat.* — percentile methods.
- scipy.stats.describe, scipy.stats.mstats.hdquantiles, numpy.percentile dokümantasyonu.

---

## Geliştirici Notları

| Bileşen | Python Fonksiyonu / Kütüphane | Sayısal Eşlik Testi |
|---------|-------------------------------|---------------------|
| Temel istatistikler | `scipy.stats.describe(ddof=1)` + `numpy.mean/std/var(ddof=1)` | `np.allclose(calc, scipy, rtol=1e-10)` |
| Çarpıklık / Basıklık | `scipy.stats.skew(bias=False)`, `scipy.stats.kurtosis(bias=False, fisher=True)` | Aynı tolerans |
| Medyan / MAD | `numpy.median`, `scipy.stats.median_abs_deviation(scale=1.4826)` | — |
| Percentile (R-7) | `numpy.percentile(q, method="linear")` | — |
| t-CI (ortalama) | `scipy.stats.t.interval(confidence, df=N-1, loc=mean, scale=se)` | — |
| χ²-CI (std/var) | `scipy.stats.chi2.interval(confidence, df=N-1)` → formül uygula | — |
| Histogram bin (FD) | `scipy.stats.freedman_diaconis_bins` (veya manuel formül) | — |
| Q-Q noktaları | `scipy.stats.probplot(dist="norm", fit=False)` → theoretical quantiles | — |
| Grubbs aykırı | `scipy.stats.outlier_test` (yoksa manuel: `G = max|xi-mean|/s`, kritik `scipy.stats.t.isf(alpha/(2N), N-2)`) | NIST Table 1.3.5.1 ile karşılaştır |
| Boxplot stats | `matplotlib.cbook.boxplot_stats` (veya manuel IQR*1.5) | — |

**Önemli:** `ddof=1` (örneklem varyansı) her yerde tutarlı olmalı. `numpy.var` default `ddof=0` — **mutlaka `ddof=1` ver**.  
**Tolerans:** Tüm float karşılaştırmalarında `rtol=1e-10, atol=1e-12`.  
**p_display kuralı:** `p < 0.001` → `"<0,001"`, aksi `f"{p:.3f}".replace(".", ",")`.
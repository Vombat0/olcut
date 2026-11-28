# İki Örneklem t Testi Spesifikasyonu

**Dosya:** `04-two-sample-t.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz ID:** `basic/04-two-sample-t`  
**Referans:** Montgomery & Runger Ch. 10; NIST e-Handbook §1.3.5.3, §7.2.4; Welch (1947); Satterthwaite (1946); Cohen (1988) Ch. 2; Delacre et al. (2017) "Why Hedges' g*s is better"; ISO 22514-2:2017

---

## 1. Amaç

Bu analiz, **iki bağımsız grubun popülasyon ortalamalarının (μ₁, μ₂)** birbirinden anlamlı derecede farklı olup olmadığını test eder. Kalite mühendisi şu durumlarda kullanır:

- İki makine/şift/operatör/مالزeme/ метод arasındaki fark testi (örn. Makine A vs Makine B)
- Yeni süreç vs mevcut süreç karşılaştırması (A/B test)
- Tedarikçi karşılaştırması: malzeme özelliği (sertlik, kalınlık) farkı
- Deneysel tasarımda iki işlem koşulunun etkisi

**Cevapladığı iş sorusu:** "Bu iki grubun ortalamaları istatistiksel olarak farklı mı? Fark pratikte anlamlı mı?"

---

## 2. Girdiler

| Parametre | Tip | Zorunlu | Açıklama |
|-----------|-----|---------|----------|
| `value_col` | string | Evet | Sayısal ölçüm kolonu |
| `group_col` | string | Evet | İki seviyeli kategori kolonu (tam olarak 2 grup) |
| `group_order` | array[string] | Hayır | Grup sıralaması; ilk grup = Grup 1 (referans), ikinci = Grup 2 |

**Veri tipi:** `value_col` → `float64`, `group_col` → `category` / `string`  
**Minimum örneklem:** Her grupta `n ≥ 2` (df ≥ 1) — `CTRL-MIN-N`  
**Eksik veri:** `CTRL-MISSING` (listwise, grup içinde)  
**Aykırı değer:** `CTRL-OUTLIER` (grup bazlı Grubbs)

---

## 3. Seçenekler

| Seçenek | Tip | Varsayılan | Açıklama |
|---------|-----|------------|----------|
| `alpha` | float | `0.05` | Anlamlılık düzeyi |
| `alternative` | string | `"two-sided"` | `"two-sided"` (μ₁ ≠ μ₂), `"less"` (μ₁ < μ₂), `"greater"` (μ₁ > μ₂) |
| `ci_level` | float | `0.95` | Güven aralığı düzeyi |
| `equal_var` | string | `"welch"` | `"welch"` (varsayılan, eşit varyans **varsayılmaz**), `"pooled"` (eşit varyans varsayılır), `"auto"` (Levene p ≥ 0.05 → pooled, aksi → Welch) |
| `var_test` | string | `"levene_bf"` | Eşit varyans testi: `"levene_bf"` (Levene median/Brown-Forsythe), `"bartlett"` (sadece normallik sağlanıyorsa) |

> **Tasarım kararı:** Varsayılan **Welch** (`equal_var="welch"`). Pooled sadece kullanıcı isteyip eşit varyans sağlandığında. "Auto" seçeneği Levene sonucuna göre karar verir ama kullanıcıya şeffaf raporlanır.

---

## 4. Varsayımlar ve Kontroller

| ID | Adı | Kontrol Yöntemi | Eşik | Durum | Uyarı Metni (TR) | Çözüm Önerisi (TR) |
|----|-----|-----------------|------|-------|------------------|-------------------|
| `CTRL-MISSING` | Eksik veri | Listwise silme | `n_dropped > 0` | `warn` | `"{n_dropped} satır eksik veri çıkarıldı."` | `"Eksik veri mekanizmasını inceleyin."` |
| `CTRL-MIN-N` | Minimum n | Her grupta `n ≥ 2` | Herhangi bir grupta `n < 2` | `fail` | `"Grup {g} gözlem sayısı n={n} < 2; test yapılamaz."` | `"Her gruptan en az 2 gözlem toplayın."` |
| `CTRL-NORM` | Normallik | `CTRL-NORM` bataryası (her grup için) | `p ≥ 0.05` → `pass`<br>`0.01 ≤ p < 0.05` → `warn`<br>`p < 0.01` → `fail` | `pass\|warn\|fail` | `"Grup {g}: Normallik {durum} (AD p={p:.4f})."` | `"fail: n₁,n₂ ≥ 30 ise CLT güvenilir; değilse Mann-Whitney U (12-nonparametric.md) kullanın."`<br>`warn: Sonuçları dikkatli yorumlayın."` |
| `CTRL-EQ-VAR` | Eşit varyans | Levene (median, Brown-Forsythe) | `p ≥ 0.05` → `pass`<br>`0.01 ≤ p < 0.05` → `warn`<br>`p < 0.01` → `fail` | `pass\|warn\|fail` | `"Eşit varyans {sağlanıyor/şüpheli/reddediliyor} (Levene p={p:.4f}, var oranı={ratio:.2f})."` | `"fail/warn: **Welch t testi** kullanın (varsayılan zaten Welch). Pooled t testi yanlış sonuç verebilir."`<br>`Ek kural: Varyans oranı (max/min) 4–10 → `warn`, >10 → `fail` hatta Levene pass olsa bile."` |
| `CTRL-OUTLIER` | Aykırı değer | Grubbs (her grup ayrı) | `G_max > G_crit` | `warn` | `"Grup {g}: {k} aykırı değer (Grubbs p={p:.4f})."` | `"Aykırı değer nedenini araştırın; Duyarlılık analizi raporlayın."` |
| `CTRL-INDEP` | Bağımsızlık | `timestamp` varsa Runs testi; yoksa kullanıcı teyidi; grup ataması rastgele/deneysel mi? | Runs p < 0.05 → `warn` | `pass\|warn` | `"Veriler zaman bağımlı olabilir (Runs p={p:.4f})."` | `"Bağımsız olmayan verilerde paired t (05-paired-t.md) veya zaman serisi yöntemi kullanın."` |

---

## 5. Hesap

### 5.1 Grup İstatistikleri

Grup 1: $n_1$, $\bar{x}_1$, $s_1^2$, $s_1$  
Grup 2: $n_2$, $\bar{x}_2$, $s_2^2$, $s_2$

Fark: $\Delta = \bar{x}_1 - \bar{x}_2$

### 5.2 Pooled t Testi (`equal_var="pooled"`)

**Pooled varyans:**

$$s_p^2 = \frac{(n_1-1)s_1^2 + (n_2-1)s_2^2}{n_1 + n_2 - 2}$$

**Test istatistiği:**

$$t = \frac{\Delta}{s_p \sqrt{\frac{1}{n_1} + \frac{1}{n_2}}}$$

**Serbestlik derecesi:**

$$df = n_1 + n_2 - 2$$

**Standart hata (fark):**

$$SE_{\Delta} = s_p \sqrt{\frac{1}{n_1} + \frac{1}{n_2}}$$

### 5.3 Welch t Testi (`equal_var="welch"` — **varsayılan**)

**Test istatistiği:**

$$t = \frac{\Delta}{\sqrt{\frac{s_1^2}{n_1} + \frac{s_2^2}{n_2}}}$$

**Satterthwaite (Welch-Satterthwaite) serbestlik derecesi — TAM FORMÜL:**

$$df = \frac{\left(\frac{s_1^2}{n_1} + \frac{s_2^2}{n_2}\right)^2}{\frac{(s_1^2/n_1)^2}{n_1-1} + \frac{(s_2^2/n_2)^2}{n_2-1}} = \frac{(v_1 + v_2)^2}{\frac{v_1^2}{n_1-1} + \frac{v_2^2}{n_2-1}}$$

$v_1 = s_1^2/n_1$, $v_2 = s_2^2/n_2$

**Standart hata (fark):**

$$SE_{\Delta} = \sqrt{\frac{s_1^2}{n_1} + \frac{s_2^2}{n_2}}$$

> **Not:** `df` genelde tamsayı **değildir**; float olarak hesaplanır ve t-dağılımı CDF'sinde doğrudan kullanılır (scipy `t.cdf`/`t.sf` float df kabul eder).

### 5.4 p-Değeri

- `two-sided`: $p = 2 \cdot P(T_{df} \geq |t|) = 2 \cdot t_{df}.sf(|t|)$
- `less`: $p = P(T_{df} \leq t) = t_{df}.cdf(t)$
- `greater`: $p = P(T_{df} \geq t) = t_{df}.sf(t)$

### 5.5 Güven Aralığı (Fark: $\mu_1 - \mu_2$)

İki taraflı: $\Delta \pm t_{1-\alpha/2, df} \cdot SE_{\Delta}$

Tek taraflı:
- `less`: $(-\infty,\; \Delta + t_{1-\alpha, df} \cdot SE_{\Delta}]$
- `greater`: $[\Delta - t_{1-\alpha, df} \cdot SE_{\Delta},\; \infty)$

### 5.6 Etki Büyüklüğü — Cohen's d

**Pooled d (Hedges' g*s için pooled SD):**

$$d_{\text{pooled}} = \frac{\Delta}{s_p}, \quad s_p = \sqrt{\frac{(n_1-1)s_1^2 + (n_2-1)s_2^2}{n_1 + n_2 - 2}}$$

**Welch d (Hedges' g*s için Welch SD — Delacre et al. 2017 önerisi):**

$$d_{\text{welch}} = \frac{\Delta}{\sqrt{\frac{(n_1-1)s_1^2 + (n_2-1)s_2^2}{n_1 + n_2 - 2}}} \quad \text{(aynı pooled SD)}$$

> **Önemli:** Etki büyüklüğü **her zaman pooled SD ile** hesaplanır (meta-analiz standardı). Test istatistiği Welch/pooled olabilir ama d paydası pooled SD'dir. Raporlama da `effect_size_method: "pooled_sd"` olarak belirtilir.

**Hedges' g (küçük örneklem düzeltmesi):**

$$g = d \cdot J(df), \quad J(df) = 1 - \frac{3}{4df - 1}$$

`df` = pooled df ($n_1+n_2-2$) veya Welch df (yaklaşık).

**Etki büyüklüğü etiketleri (Cohen 1988):**
- `|d| < 0.2` → `negligible` (ihmal edilebilir)
- `0.2 ≤ |d| < 0.5` → `küçük`
- `0.5 ≤ |d| < 0.8` → `orta`
- `|d| ≥ 0.8` → `büyük`

### 5.7 Güven Aralığı — Etki Büyüklüğü (d)

Non-central t (exact) veya approx (Hedges & Olkin):

$$d \pm t_{1-\alpha/2, df_{pooled}} \cdot \sqrt{\frac{n_1+n_2}{n_1 n_2} + \frac{d^2}{2(n_1+n_2-2)}}$$

`df_{pooled} = n_1 + n_2 - 2` kullanılır.

### 5.8 Levene Testi (Eşit Varyans — Brown-Forsythe)

Merkez: Medyan (Brown-Forsythe, robust)

$$W = \frac{(N-k) \sum_{j=1}^k n_j (\bar{Z}_{j\cdot} - \bar{Z}_{\cdot\cdot})^2}{(k-1) \sum_{j=1}^k \sum_{i=1}^{n_j} (Z_{ij} - \bar{Z}_{j\cdot})^2}$$

$Z_{ij} = |x_{ij} - \tilde{x}_j|$, $\tilde{x}_j$ = grup j medyanı  
$k=2$, $N=n_1+n_2$, $df_1 = k-1 = 1$, $df_2 = N-k$

$p = F_{1, N-2}.sf(W)$

---

## 6. Çıktı Şeması

### 6.1 Skaler Anahtarlar (results)

| Anahtar | Açıklama | Biçim |
|---------|----------|-------|
| `n1`, `n2` | Grup gözlem sayıları | int |
| `mean1`, `mean2` | Grup ortalamaları | float, 6 hane |
| `std1`, `std2` | Grup standart sapmaları | float, 6 hane |
| `var1`, `var2` | Grup varyansları | float, 6 hane |
| `mean_diff` | $\bar{x}_1 - \bar{x}_2$ | float, 6 hane |
| `equal_var_used` | `"welch"` \| `"pooled"` | string |
| `levene_statistic` | Levene W | float, 6 hane |
| `levene_p` | Levene p | float, 6 hane |
| `levene_df1`, `levene_df2` | Levene df | int |
| `var_ratio` | $\max(s_1^2,s_2^2) / \min(s_1^2,s_2^2)$ | float, 4 hane |
| `statistic` | t istatistiği | float, 6 hane |
| `df` | Serbestlik derecesi (float) | float, 6 hane |
| `p` | Ham p-değeri | float, 6 hane |
| `p_display` | UI p gösterimi | string |
| `se_diff` | Fark standart hatası | float, 6 hane |
| `ci_low`, `ci_high` | Fark CI uçları | float, 6 hane |
| `ci_level` | CI düzeyi | float |
| `effect_size` | Cohen's d (pooled SD) | float, 6 hane |
| `effect_size_label` | `negligible` / `küçük` / `orta` / `büyük` | string |
| `hedges_g` | Hedges' g (düzeltmeli) | float, 6 hane |
| `ci_d_low`, `ci_d_high` | d CI uçları | float, 6 hane |

### 6.2 Tablolar

| Tablo ID | Sütunlar |
|----------|----------|
| `group_summary` | `group`, `n`, `mean`, `std`, `var`, `se`, `ci_low`, `ci_high` |
| `t_test` | `method` (welch/pooled), `t`, `df`, `p`, `p_display`, `mean_diff`, `se_diff`, `ci_low`, `ci_high`, `ci_level`, `d`, `d_label`, `g`, `ci_d_low`, `ci_d_high` |
| `variance_test` | `test`, `statistic`, `df1`, `df2`, `p`, `p_display`, `var_ratio`, `status` |
| `assumptions` | `id`, `name_tr`, `status`, `evidence`, `message_tr`, `solution_tr` |

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| Herhangi bir grupta `n < 2` | Hata: `"Her grupta en az 2 gözlem gerekli"` — hesaplanmaz |
| `n1 = n2 = 2` | df (pooled) = 2; Welch df ≈ 2; `warnings`: `"Çok küçük örneklem: test gücü kritik derecede düşük"` |
| `std1 = 0` VE `std2 = 0` | Her iki grup da sabit; `mean_diff` = fark; `t = 0/0` → NaN; `p = 1.0` (fark 0) veya `p = 0` (fark ≠ 0); `warnings`: `"Sıfır varyans: pooled t tanımsız, Welch SE=0"` |
| Tek grup `std = 0`, diğer `std > 0` | Welch: $SE = s_{>0}/\sqrt{n_{>0}}$; Pooled: $s_p > 0$; `var_ratio = ∞` → `CTRL-EQ-VAR` `fail` |
| Çok büyük n (her grup > 10⁶) | `t` çok büyük; `p ≈ 0`; `warnings`: `"Büyük n: pratik anlamlılık (d, CI) odaklanın"` |
| `equal_var="auto"` | Levene p ≥ 0.05 → pooled, aksi → Welch; `warnings`: `"Auto mod: Levene p={p:.4f} → {method} kullanıldı"` |
| `group_col` 2'den fazla seviye | Hata: `"İki örneklem t testi tam 2 grup gerektirir; ANOVA (07-anova-tukey.md) kullanın"` |

---

## 8. Yorum Şablonu

Şablon ID: `T04-TWO-SAMPLE-T`

**Temel cümle:**
> "`{value_col}` için iki örneklem t testi ({method_tr}): `{group1}` (n={n1}) vs `{group2}` (n={n2}). Ortalama fark = {diff_fmt} ({group1} - {group2}). t({df_fmt}) = {t_fmt}, p = {p_display}."

**Yöntem çevirisi:** `welch` → "Welch (eşit varyans varsayılmaz)", `pooled` → "Pooled (eşit varyans varsayılır)"

**Anlamlılık:**
- `p < alpha`: `"Sonuç **istatistiksel olarak anlamlı** (p < {alpha_fmt}). İki grubun ortalamaları farklı."`
- `p ≥ alpha`: `"Sonuç **anlamlı değil** (p ≥ {alpha_fmt}). Fark kanıtı yok."`

**Etki büyüklüğü (d):**
- `negligible`: `"Etki büyüklüğü d = {d_fmt} → **ihmal edilebilir**. Pratikte fark yok."`
- `küçük`: `"Etki büyüklüğü d = {d_fmt} → **küçük**. Pratik anlamlılık sınırda."`
- `orta`: `"Etki büyüklüğü d = {d_fmt} → **orta**. Pratikte dikkate değer fark."`
- `büyük`: `"Etki büyüklüğü d = {d_fmt} → **büyük**. Pratikte ciddi fark."`

**Güven aralığı:**
> `"{ci_level_pct}% CI [{ci_low_fmt}, {ci_high_fmt}] 0 değerini {içeriyor/içermiyor}. Fark bu aralıkta."`

**Eşit varyans (CTRL-EQ-VAR):**
- `pass`: `"Eşit varyans varsayımı sağlanıyor (Levene p={levene_p_fmt}, var oranı={ratio_fmt}). Pooled t testi de kullanılabilirdi."`
- `warn`: `"Eşit varyans **sınırda** (Levene p={levene_p_fmt}). Welch tercih edilmiştir; pooled sonuçları dikkatli yorumlanmalı."`
- `fail`: `"Eşit varyans **reddediliyor** (Levene p={levene_p_fmt}, var oranı={ratio_fmt}). **Welch t testi kullanıldı (varsayılan)**. Pooled t testi yanıltıcı olabilir."`

**Normallik (CTRL-NORM):**
- `fail` (herhangi bir grup): `"⚠ Normallik varsayımı başarısız (Grup {g}: AD p={p_fmt}). n₁,n₂ ≥ 30 ise CLT güvenilir; değilse Mann-Whitney U (12-nonparametric.md) önerilir. Bu sonuç **yalnızca referans** (reference_only=true)."`
- `warn`: `"⚠ Normallik sınırda. Sonuçları dikkatli yorumlayın."`

**Aykırı değer (CTRL-OUTLIER):**
> `"⚠ Grup {g}: {k} aykırı değer. Duyarlılık: aykırı hariç t({df2_fmt}) = {t2_fmt}, p = {p2_display}, d = {d2_fmt}."`

**Güven Kartı:** `ok` / `warn` / `risk` — bkz. 00-index.md §2.3

---

## 9. Referans

- Montgomery, D.C. & Runger, G.C., *Applied Statistics and Probability for Engineers*, 7th Ed., Ch. 10 (Two-Sample t Test).
- Welch, B.L. (1947). "The generalization of 'Student's' problem when several different population variances are involved". *Biometrika*, 34(1/2), 28–35.
- Satterthwaite, F.E. (1946). "An approximate distribution of estimates of variance components". *Biometrics Bulletin*, 2(6), 110–114.
- NIST/SEMATECH e-Handbook, §1.3.5.3 (Two-Sample t-Test), §7.2.4.
- Cohen, J. (1988). *Statistical Power Analysis for the Behavioral Sciences*, 2nd Ed. — d thresholds.
- Delacre, M., Lakens, D., & Leys, C. (2017). "Why Hedges' g*s based on the non-pooled standard deviation should be reported with Welch's t-test". *PsyArXiv*. — Welch d paydası tartışması.
- Hedges, L.V. & Olkin, I. (1985). *Statistical Methods for Meta-Analysis*. — d CI approx.
- ISO 22514-2:2017 — Süreç yeterliliği bağlamında iki örneklem karşılaştırması.
- scipy.stats.ttest_ind, scipy.stats.levene, scipy.stats.t.interval dokümantasyonu.

---

## Geliştirici Notları

| Bileşen | Python Fonksiyonu / Kütüphane | Sayısal Eşlik Testi |
|---------|-------------------------------|---------------------|
| Welch t testi | `scipy.stats.ttest_ind(x1, x2, equal_var=False, alternative=alt)` → `(t, p)` | `np.allclose(t_calc, t_scipy, rtol=1e-12)` |
| Pooled t testi | `scipy.stats.ttest_ind(x1, x2, equal_var=True, alternative=alt)` | — |
| Welch df (Satterthwaite) | `scipy.stats.ttest_ind(..., equal_var=False)` **df döndürmez** (scipy < 1.11). **Manuel formül (§5.3) zorunlu.** | NIST `dftest` veri setiyle karşılaştır; `rtol=1e-10` |
| Levene (Brown-Forsythe) | `scipy.stats.levene(x1, x2, center='median')` → `(W, p)` | `center='median'` = Brown-Forsythe; `center='mean'` = klasik Levene |
| Bartlett | `scipy.stats.bartlett(x1, x2)` — **sadece normallik sağlanıyorsa** | — |
| Cohen's d (pooled SD) | `d = (mean1 - mean2) / sqrt(((n1-1)*var1 + (n2-1)*var2) / (n1+n2-2))` | `pingouin.compute_effsize(x1, x2, eftype='cohen')` ile karşılaştır |
| Hedges' g | `g = d * (1 - 3/(4*(n1+n2-2) - 1))` | `pingouin.compute_effsize(..., eftype='hedges')` |
| d CI (approx) | `d ± t_{1-α/2, n1+n2-2} * sqrt((n1+n2)/(n1*n2) + d²/(2*(n1+n2-2)))` | MBESS `ci.smd(ncp=d*sqrt(n1*n2/(n1+n2)), n1=n1, n2=n2, conf.level=ci_level)` |
| Grubbs (grup bazlı) | Her grup için ayrı `scipy.stats.outlier_test` veya manuel | — |
| Runs testi | `statsmodels.sandbox.stats.runs.runstest_1samp` (veya manuel) | — |

**Kritik Uyarılar:**
1. **Welch df:** `scipy.stats.ttest_ind(equal_var=False)` **df döndürmez** (scipy 1.11 öncesi). Satterthwaite formülü (§5.3) **manuel hesaplanmalı**. Scipy 1.11+ `df` döndürüyorsa (`.df` attribute) yine de formülle doğrula.
2. **Etki büyüklüğü paydası:** Test Welch olsa bile **d pooled SD ile** hesaplanır (meta-analiz standardı; Delacre et al. 2017 tartışmasına bak). `effect_size_method: "pooled_sd"` raporlanmalı.
3. **Levene default:** `center='median'` (Brown-Forsythe) — bu **varsayılandır**; `center='mean'` opsiyonel.
4. **`equal_var="auto"` mantığı:** Levene p ≥ 0.05 → pooled, aksi → Welch. Bu karar `warnings` içinde şeffaf raporlanır.
5. **Varyans oranı ek kuralı:** `max(var1,var2)/min(var1,var2) > 4` → `CTRL-EQ-VAR` `warn` (hatta Levene pass olsa bile). Bu kural `CTRL-EQ-VAR` evidence içine eklenir.
6. **p_display:** `p < 0.001` → `"<0,001"`, aksi `f"{p:.3f}".replace(".", ",")`.
7. **CTRL-NORM:** `02-normality.md` §5 formülleriyle birebir aynı; grup bazlı çalıştırılır.
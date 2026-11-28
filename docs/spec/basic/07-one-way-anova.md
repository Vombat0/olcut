# Tek Yönlü ANOVA (One-Way ANOVA) + Tukey HSD

**Dosya:** `07-one-way-anova.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz kodu:** `basic/07-anova-tukey` (00-index.md §1 ile uyumlu)  
**İlişki:** `00-index.md` §2 (ortak çıkış zarfı), §3 (ortak kontrol bileşenleri), §4 (minimum n), §5 (çoklu karşılaştırma)

---

## 1. Amaç

İki veya daha fazla bağımsız gruptaki ortalamalar arasında istatistiksel olarak anlamlı fark olup olmadığını test eder. Kalite mühendisi şu iş sorusunu yanıtlar: *"İki veya daha fazla iş hattı / makine / operatör / lots arasındaki kalite ölçümü ortalamaları arasında fark var mı?"*

Kullanım senaryoları:

- Üç farklı makineden alınan parça boyutlarının karşılaştırılması.
- Dört farklı lot arasındaki yükleme güçlerinin karşılaştırılması.
- Üç farklı işçi / şiftteki defekt oranlarının (sayısal ölçüm olarak) karşılaştırılması.

ANOVA sadece "en az bir grup diğerlerinden farklı" cevabını verir. Hangi çiftin farklı olduğu Tukey HSD (veya Games-Howell) ile belirlenir.

---

## 2. Girdiler

| Kolon rolü | Ad (örnek) | Veri tipi | Açıklama |
|------------|------------|-----------|----------|
| Değer kolonu | `value` | Sayısal (continuous) | Kalite ölçümü (boyut, ağırlık, güç vb.) |
| Grup kolonu | `group` | Kategorik | Grup etiketi (makine A, lot 1, vb.) |

- `group` içinde en az **2 farklı grup** (`k ≥ 2`) olmalıdır.
- Her grupta en az **2 gözlem** (`nᵢ ≥ 2`).
- Toplam gözlem: `N = Σ nᵢ`, ve `N ≥ k + 1` (`df_w = N − k ≥ 1`).
- Eksik değer: `value` veya `group` eksikse o satır listwise silinir (`CTRL-MISSING`).
- `n_raw`, `n_used`, `n_dropped`, `drop_reason` raporlanır.

---

## 3. Seçenekler

| Seçenek | Varsayılan | Açıklama |
|---------|------------|----------|
| `alpha` | 0.05 | Anlamlılık düzeyi |
| `ci_level` | 0.95 | Güven aralığı düzeyi |
| `posthoc` | `"tukey_hsd"` | `"tukey_hsd"` (eşit varyans varsa), `"games_howell"` (eşit varyans yok / Welch alternatifi) |
| `equal_var` | `False` | ANOVA için eşit varyans varsayımı kontrolü (`CTRL-EQ-VAR`);True → klasik ANOVA, False → Welch ANOVA (önerilen) |
| `multicomp_method` | `"tukey"` | Tukey HSD (varsayılan); seçenekler Bonferroni / Holm (00-index §5) |

---

## 4. Varsayımlar ve Kontroller

### 4.1 Ortak Kontrol Bileşenleri (index §3)

| ID | İçerir mi? | Not |
|----|-----------|-----|
| `CTRL-MISSING` | Evet | Listwise silme |
| `CTRL-MIN-N` | Evet | k ≥ 2 grup, nᵢ ≥ 2, N ≥ k+1 |
| `CTRL-INDEP` | Evet | Gruplar arası bağımsızlık; kullanıcı teyidi |
| `CTRL-NORM` | Evet | Her grubun içinde normallik bataryası (AD/SW/RJ) |
| `CTRL-OUTLIER` | Evet | Grubbs, her grubun içinde ayrı ayrı |
| `CTRL-EQ-VAR` | Evet | Levene (median, Brown-Forsythe) varsayılan; Bartlett seçenek; varyans oranı 4–10 => warn, >10 => fail |

### 4.2 Varsayım CTRL-NORM — Gruba Göre Normallik

- **Kontrol yöntemi:** Her grup için ayrı ayrı Anderson-Darling (birincil, n ≥ 8) + Shapiro-Wilk (3 ≤ n ≤ 5000) + Ryan-Joiner (4 ≤ n ≤ 1000). Ayrıntı `02-normality.md` §4.
- **Kesin eşik:** Her grupta tüm p ≥ 0.05 → normal.
- **Sınıflandırma:**
  - Tüm gruplar pass → `pass`.
  - En az bir grup warn, fail yok → `warn`.
  - En az bir grup fail → `fail`.
- **Türkçe uyarı metni (`fail`):** `"En az bir gruptaki değerler normal dağılmıyor (p < 0,01). ANOVA sonucu güvenilmez olabilir; Kruskal-Wallis testi önerilir."`
- **Türkçe uyarı metni (`warn`):** `"En az bir gruptaki normallik sınırlıdır (0,01 ≤ p < 0,05). ANOVA n fazla olduğu kadar dayanıklıdır."`
- **Çözüm önerisi:** Veri dönüşümü (log, kök), veya Kruskal-Wallis (`12-nonparametric.md`).

### 4.3 Varsayım CTRL-EQ-VAR — Eşit Varyans (Homojenlik)

- **Kontrol yöntemi:** Levene testi (merkez = median, Brown-Forsythe), varsayılan. Bartlett seçenek (normallik hassas). `08-equal-variance.md` §4'e bakın.
- **Kesin eşik:** Levene p ≥ 0.05 → eşit varyans. Varyans oranı (max/min) 4–10 → `warn`; > 10 → `fail` (ek kural, index §3).
- **Sınıflandırma:**
  - p ≥ 0.05 ve varyans oranı ≤ 4 → `pass`.
  - 0.01 ≤ p < 0.05 veya varyans oranı 4–10 → `warn`.
  - p < 0.01 veya varyans oranı > 10 → `fail`.
- **Türkçe uyarı metni (`fail`):** `"Gruplar arasında varyans eşit değil (Levene p < 0,01 veya varyans oranı > 10). Welch ANOVA ve Games-Howell önerilir."`
- **Türkçe uyarı metni (`warn`):** `"Varyans homojenliği sınırlıdır (0,01 ≤ p < 0,05). Welch ANOVA önerilir."`
- **Çözüm önerisi:** `equal_var=False` → Welch ANOVA; `posthoc="games_howell"`.

### 4.4 Varsayım CTRL-INDEP — Bağımsızlık

- **Kontrol yöntemi:** Kullanıcı teyidi (gruplar bağımsız mı?). `timestamp` varsa grup içi runs testi.
- **Kesin eşik:** Kullanıcı onayı → `pass`; yoksa `warn`.
- **Türkçe uyarı metni (`warn`):** `"Gruplar arası bağımsızlık kullanıcı tarafından onaylanmadı."`
- **Çözüm önerisi:** Bağımlı ölçümler için tekrarlı Ölçüm ANOVA veya eşleştirilmiş analizler.

### 4.5 Varsayım CTRL-OUTLIER — Aykırı Değer (Her Grubun İçinde)

- **Kontrol yöntemi:** Grubbs testi her grup için ayrı ayrı.
- **Kesin eşik:** G_max > G_krit → `warn` (değer atılmaz).
- **Türkçe uyarı metni:** `"En az bir grupta aykırı değer tespit edildi. Değer atılmaz, yalnızca işaretlenir."`
- **Çözüm önerisi:** Ölçüm hatası kontrolü.

---

## 5. Hesap

### 5.1 Temel istatistikler (gruplar: i = 1 … k, gözlemler: j = 1 … nᵢ)

- Grup ortalaması: `x̄ᵢ = (1/nᵢ) × Σ xᵢⱼ`
- Genel ortalama: `x̄.. = (1/N) × Σ Σ xᵢⱼ`
- Grup standart sapması: `sᵢ` (örneklem, ddof=1)

### 5.2 Varyans Analizi Tablosu (zorunlu)

| Kaynak | SS (Toplam Kareler) | df | MS (Ortalama Kare) | F | p |
|--------|---------------------|----|--------------------|---|---|
| Arası gruplar (between) | `SSB = Σ nᵢ(x̄ᵢ − x̄..)²` | `dfB = k − 1` | `MSB = SSB / dfB` | `F = MSB / MSW` | `p = 1 − CDF_F(F, dfB, dfW)` |
| İçinde gruplar (within) | `SSW = Σ Σ (xᵢⱼ − x̄ᵢ)²` | `dfW = N − k` | `MSW = SSW / dfW` | — | — |
| Toplam | `SST = SSB + SSW` | `dfT = N − 1` | — | — | — |

- **F istatistiği:** `F = MSB / MSW`
- **Serbestlik dereceleri:** `df1 = k − 1`, `df2 = N − k`
- **p-değeri:** F dağılımı, df1 ve df2.

### 5.3 Etki Büyüklüğü (zorunlu: her iki metriğin de hesitaplanması)

#### A) Eta-kare (η²)

`η² = SSB / SST`

Eşikler: η² < 0.01 → çok küçük; 0.01 ≤ η² < 0.06 → `küçük`; 0.06 ≤ η² < 0.14 → `orta`; η² ≥ 0.14 → `büyük`.

#### B) Omega-kare (ω²) — gerekli (daha az पक्षपatılı)

`ω² = (SSB − dfB × MSW) / (SST + MSW)`

Eşikler: η² ile aynı (Cohen, 1988 üzerinden uyarlanmış).

`effect_size` = ω² (ana etki metriği), `effect_size_label` = `"küçük"` / `"orta"` / `"büyük"`.

### 5.4 Güven Aralığı

- Grup ortalamaları için: `ci_low = x̄ᵢ − t_crit × sᵢ/√nᵢ`, `ci_high = x̄ᵢ + t_crit × sᵢ/√nᵢ` (t_crit dfW).
- Bu CI'ler `tables` içinde raporlanır (görselleştirme için).

### 5.5 Tukey HSD (iki yönlü çiftli karşılaştırma, varsayılan)

- **q istatistiği:** `q = |x̄ᵢ − x̄ⱼ| / √(MSW / n)` (eşit n için); eşsiz n için harmonik ortalama n kullanılır: `SE = √(MSW/2 × (1/nᵢ + 1/nⱼ))`, `q = |x̄ᵢ − x̄ⱼ| / SE`.
- **Kritik değer:** Tukey dağıtımından (studentized range), k grup, dfW, α.
- **p-adj:** Tukey dağıtımından kesin p-değeri.
- **Güven aralığı:** `(x̄ᵢ − x̄ⱼ) ± q_crit × SE` (simultaneous CI, ailevi güven düzeyi).
- Tüm çiftler: `k(k−1)/2` karşılaştırma.
- `p_raw` ve `p_adj` birlikte raporlanır (00-index §5).

### 5.6 Games-Howell (eşit varyans yok / Welch alternatifi)

- **Welch ANOVA:** `F_W = [ Σ wᵢ(x̄ᵢ − x̄_w)² / (k−1) ] / [ 1 + (2(k−2)/(k²−1)) × Σ (1 − wᵢ/Σw)² / (nᵢ−1) ]`, `wᵢ = nᵢ / sᵢ²`.
- **Welch df:** Satterthwaite aproximasyonu.
- **Games-Howell q:** `q = |x̄ᵢ − x̄ⱼ| / √(sᵢ²/nᵢ + sⱼ²/nⱼ)`.
- **df Games-Howell:** `df_GH = (sᵢ²/nᵢ + sⱼ²/nⱼ)² / [ (sᵢ²/nᵢ)²/(nᵢ−1) + (sⱼ²/nⱼ)²/(nⱼ−1) ) ]`.
- p-değeri: studentized range dağıtımı, df_GH.

### 5.7 Tam formül seti

```
x̄ᵢ    = mean(grup i)
x̄..    = grand mean
SSB    = Σ nᵢ (x̄ᵢ − x̄..)²
SSW    = Σ Σ (xᵢⱼ − x̄ᵢ)²
SST    = SSB + SSW
dfB    = k − 1
dfW    = N − k
MSB    = SSB / dfB
MSW    = SSW / dfW
F      = MSB / MSW
p      = 1 − CDF_F(F, dfB, dfW)
η²     = SSB / SST
ω²     = (SSB − dfB × MSW) / (SST + MSW)
Tukey: q = |x̄ᵢ − x̄ⱼ| / √(MSW/2 × (1/nᵢ + 1/nⱼ))
Games-Howell: q = |x̄ᵢ − x̄ⱼ| / √(sᵢ²/nᵢ + sⱼ²/nⱼ)
```

---

## 6. Çıktı Şeması

### 6.1 Skaler anahtarlar (results)

| Anahtar | Anlamı | Biçim / Örnek |
|--------|--------|--------------|
| `statistic` | F istatistiği | float, 6 hane |
| `p` | Ham p-değeri (ANOVA) | float, 6 hane |
| `p_display` | UI gösterimi | `"<0,001"` veya `"0,023"` |
| `df1` | k − 1 | float |
| `df2` | N − k | float |
| `effect_size` | Ω² (omega-kare) | float, 6 hane |
| `effect_size_label` | `"küçük"` / `"orta"` / `"büyük"` | string |
| `ci_low` | null (ANOVA tek ortalama CI'si tablo içinde) | null |
| `ci_high` | null | null |
| `ci_level` | 0.95 | float |
| `alpha` | 0.05 | float |

### 6.2 Tablolar

| Tablo ID | Sütunlar (onaylı ondalık hane) | İçerik |
|----------|--------------------------------|--------|
| `anova_table` | `kaynak` (metin), `SS` (4), `df` (1), `MS` (4), `F` (4), `p` (4) | 3 satır: Between, Within, Total |
| `group_summary` | `grup` (metin), `n` (0), `ortalama` (4), `std` (4), `ci_low` (4), `ci_high` (4) | k satır |
| `tukey_hsd` | `grup1` (metin), `grup2` (metin), `fark_ort` (4), `ci_low` (4), `ci_high` (4), `q` (3), `p_raw` (4), `p_adj` (4), `anlamli` (metin) | k(k−1)/2 satır |
| `games_howell` (opsiyonel) | Tukey ile aynı sütunlar | k(k−1)/2 satır |

### 6.3 Uyarılar (`warnings`)

- `CTRL-NORM` fail: `"Normallik ihlal edildi; Kruskal-Wallis önerilir."`
- `CTRL-EQ-VAR` fail: `"Varyans eşit değil; Welch ANOVA ve Games-Howell kullanıldı."`
- `CTRL-OUTLIER` warn: aykırı değer işareti.
- `nᵢ < 5` uyarısı: küçük gruplar Tukey'de güç düşüklüğü.

### 6.4 Yorum (`interpretation`)

| Şablon ID | Koşul | Metin kalıbı |
|-----------|-------|--------------|
| `T07-SIG` | p < α | `"En az bir grup ortalaması diğerlerinden farklı (F = {F}, p {p_display}, df1={df1}, df2={df2}). Etki büyüklüğü {label} (ω² = {ω²})."` |
| `T07-NS` | p ≥ α | `"Grup ortalamaları arasında istatistiksel olarak anlamlı fark yok (p {p_display})."` |
| `T07-ASSUMP-FAIL` | CTRL-EQ-VAR = fail | `"Varyans homojenliği ihlal edildi; sonuç Welch ANOVA / Games-Howell baz alınarak yorumlanmalı."` |
| `T07-TUKEY-SIG` | Tukey p_adj < α | `"Çiftli karşılaştırma: {grup1} vs {grup2} farkı anlamlı (q = {q}, p_adj {p_display}, 95% CI [{ci_low}, {ci_high}])."` |

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| **Sıfır varyans** (bir ya da daha fazla grupta tüm değerler aynı) | MSW → 0, F tanımsız veya sonsuz. `reference_only: true`, uyarı: `"Bir veya daha fazla grupta varyans sıfır; ANOVA hesaplanamaz."` |
| **Tek gözlem bir grupta** (nᵢ = 1) | O grup için sᵢ tanımsız; `CTRL-MIN-N` (nᵢ ≥ 2) failsa hata döner. |
| **Tüm değerler aynı** (tüm gruplarda) | SSB = 0, F = 0, p = 1.0, anlamlı değil, ω² = 0. |
| **Aşırı küçük p** | p < 0.001 → `p_display = "<0,001"`. |
| **Çok büyük n** | Sınır yok; büyük n'de çok küçük farklar anlamlı çıkabilir (ω²'ye bakın). |
| **Eksik veri** | Satır bazlı silme; `n_used` güncellenir. |
| **np < 5** | Bu testte geçerli değil (oran testine aittir). |

---

## 8. Yorum Şablonu

### 8.1 Anlamlı ANOVA (p < α)

- `"k grup arasında en az birinin ortalaması diğerlerinden farklı (p {p_display}). ω² = {ω²}, etki büyüklüğü {label}."`
- `"Hangi çiftlerin farklı olduğu Tukey HSD tablosunda gösterilmiştir."`

### 8.2 Anlamlı değil (p ≥ α)

- `"Grup ortalamaları arasında istatistiksel olarak anlamlı fark yok (p {p_display})."` 

### 8.3 Tukey HSD çiftli sonuç (anlamlı çift)

- `"{grup1} ile {grup2} arasında ortalama fark {fark_ort} ve 95% eş zamanlı CI [{ci_low}, {ci_high}]. Aralık sıfırı içermiyor → anlamlı."`

### 8.4 Tukey HSD çiftli sonuç (anlamlı değil)

- `"{grup1} ile {grup2} arasında fark anlamlı değil (p_adj {p_display}). CI [{ci_low}, {ci_high}] sıfırı içeriyor."`

### 8.5 Varsayım ihlali var (CTRL-EQ-VAR = fail)

- `"Varyans homojenliği ihlal edildi. Klasik ANOVA sonucu reference_only sayılır; Welch ANOVA + Games-Howell sonuçları baz alınmalı."`

### 8.6 Varsayım ihlali yok

- `"Varsayımlar sağlandı. ANOVA sonucu güvenilir."`

---

## 9. Referans

- Montgomery, D.C., *Design and Analysis of Experiments*, 10th Ed. — tek yönlü ANOVA, Tukey HSD.
- Cohen, J., *Statistical Power Analysis for the Behavioral Sciences*, 2nd Ed. (1988) — η², ω² etki büyüklüğü eşikleri.
- Games, P.A. & Howell, J.F. (1976), *"Pairwise multiple comparison procedures with unequal N's and/or variances: a Monte Carlo study"*, Journal of Educational Statistics — Games-Howell.
- Tukey, J.W. (1949/1953) — Studentized range, HSD.
- Howell, D.C., *Statistical Methods for Psychology* — omega-kare, güven aralıkları.
- NIST/SEMATECH e-Handbook, §7.4.3 — one-way ANOVA.

---

## Geliştirici Notları

- **Python eşlik testi:**
  - ANOVA: `scipy.stats.f_oneway(*groups)` → `statistic` (F) ve `pvalue`. df1 = k−1, df2 = N−k manuel.
  - Welch ANOVA: `scipy.stats.f_oneway` klasiktir; Welch için `statsmodels.stats.oneway.anova_oneway` (Welch ve Brown-Forsythe seçenekleri ile) veya elle formül §5.6.
  - Tukey HSD: `statsmodels.stats.multicomp.pairwise_tukeyhsd(endog=values, groups=groups, alpha=0.05)` → `reject`, `pvalues`, `confint` (simultaneous), `meandiffs`, `std_pairs`. `q` istatistiği elle: `|meandiff| / std_pair`.
  - Games-Howell: `scipy` doğrudan sağlamaz; `statsmodels` içinde `games_howell` yok, §5.6 formülleriyle elle hesaplanır ve `scipy.stats.studentized_range` ile p-değeri elde edilebilir.
- **Sayısal eşlik:** `statistic`, `p`, `df1`, `df2` değerleri `scipy.stats.f_oneway` ile birebir eşleşmeli. Tukey `p_adj` ve `confint` değerleri `pairwise_tukeyhsd` ile karşılaştırılmalı.
- **Effect size:** ω² ana metriktir; η² de `tables` içinde raporlanabilir.
- **p_display:** p < 0.001 → `"<0,001"`.
- Tüm floatlar `round(x, 6)`; CI uçları 6 ondalık, UI'da 4 ondalık; q 3 ondalık.

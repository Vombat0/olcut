# Eşit Varyans Testleri (Equal Variance / Homogeneity of Variance Tests)

**Dosya:** `08-equal-variance.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz kodu:** `basic/08-variance-tests` (00-index.md §1 ile uyumlu)  
**İlişki:** `00-index.md` §2 (ortak çıkış zarfı), §3 (ortak kontrol bileşenleri), §4 (minimum n)

---

## 1. Amaç

İki veya daha fazla grubun varyanslarının (dağılım genişliklerinin) eşit olup olmadığını test eder. Kalite mühendisi şu iş sorusunu yanıtlar: *"İki veya daha fazla iş hattı / makine / lot arasındaki ölçümların genişlikleri (varyasyonları) aynı mı, yoksa bazı hatlar daha daha değişken mi?"*

Kullanım senaryoları:

- İki iş hattının kalite tutarlılığının karşılaştırılması (hangisi daha tutarlı/daha az değişken?).
- ANOVA'dan önceki kontrollü gerekkilik kontrolü (eşit varyans varsayımı).
- Gage R&R'de operatörler arası repeatability karşılaştırması.

Bu test **merkezleri (ortalamalar) karşılaştırmaz**, sadece dağılım genişliklerini karşılaştırır.

---

## 2. Girdiler

| Kolon rolü | Ad (örnek) | Veri tipi | Açıklama |
|------------|------------|-----------|----------|
| Değer kolonu | `value` | Sayısal (continuous) | Kalite ölçümü |
| Grup kolonu | `group` | Kategorik | Grup etiketi (hat A, lot 1, vb.) |

- En az **2 farklı grup** (`k ≥ 2`).
- Her grupta en az **2 gözlem** (`nᵢ ≥ 2`).
- F-test sadece **k = 2** için geçerlidir. Bartlett ve Levene k ≥ 2 için.
- Eksik değer: `value` veya `group` eksikse o satır listwise silinir (`CTRL-MISSING`).
- `n_raw`, `n_used`, `n_dropped`, `drop_reason` raporlanır.

---

## 3. Seçenekler

| Seçenek | Varsayılan | Açıklama |
|---------|------------|----------|
| `alpha` | 0.05 | Anlamlılık düzeyi |
| `ci_level` | 0.95 | Güven aralığı düzeyi |
| `method` | `"levene"` | `"levene"` (varsayılan, Brown-Forsythe / median), `"bartlett"`, `"f_test"` (sadece k=2) |
| `levene_center` | `"median"` | `"median"` (Brown-Forsythe, önerilen) veya `"mean"` (klasik Levene) |
| `alternative` | `"two-sided"` | `"two-sided"` (≠), `"less"` (<), `"greater"` (>) — F-test için |

---

## 4. Varsayımlar ve Kontroller

### 4.1 Ortak Kontrol Bileşenleri (index §3)

| ID | İçerir mi? | Not |
|----|-----------|-----|
| `CTRL-MISSING` | Evet | Listwise silme |
| `CTRL-MIN-N` | Evet | k ≥ 2, nᵢ ≥ 2 |
| `CTRL-INDEP` | Evet | Gruplar arası bağımsızlık |
| `CTRL-NORM` | Hayır (Bartlett hariç) | Bartlett normallik hassas; Levene ve F-test (k=2) normallik varsayar |

### 4.2 Varsayım CTRL-NORM — Gruba Göre Normallik (Sadece Bartlett için Kritik)

- **Kontrol yöntemi:** Her grup için Anderson-Darling / Shapiro-Wilk / Ryan-Joiner (`02-normality.md` §4).
- **Kesin eşik:** Bartlett kullanılıyorsa tüm gruplar p ≥ 0.05 olmalı.
- **Sınıflandırma:**
  - Tüm gruplar pass → `pass`.
  - En az bir grup warn → `warn`.
  - En az bir grup fail → `fail`.
- **Türkçe uyarı metni (`fail`):** `"Bartlett testi normallik hassasıdır ve en az bir grupta normallik ihlal edildi (p < 0,01). Levene (Brown-Forsythe) tercih edin."`
- **Türkçe uyarı metni (`warn`):** `"Normallik sınırlıdır; Bartlett sonucu dikkatli yorumlayın."`
- **Çözüm önerisi:** Normallik ihlal varsa Levene (median) veya Brown-Forsythe kullanın.

### 4.3 Varsayım CTRL-INDEP — Bağımsızlık

- **Kontrol yöntemi:** Kullanıcı teyidi.
- **Kesin eşik:** Kullanıcı onayı → `pass`; yoksa `warn`.
- **Türkçe uyarı metni (`warn`):** `"Gruplar arası bağımsızlık onaylanmadı."`
- **Çözüm önerisi:** Bağımlı ölçümler için farklı analiz.

---

## 5. Hesap

### 5.1 Temel istatistikler (gruplar: i = 1 … k, gözlemler: j = 1 … nᵢ)

- Grup ortalaması: `x̄ᵢ = (1/nᵢ) × Σ xᵢⱼ`
- Grup varyansı: `sᵢ² = Σ(xᵢⱼ − x̄ᵢ)² / (nᵢ − 1)`
- Genel ortalama: `x̄.. = (1/N) × Σ Σ xᵢⱼ`
- Toplam N: `N = Σ nᵢ`

### 5.2 Bartlett Testi (k ≥ 2, normallik hassas)

- Pooled varyans: `s_p² = Σ (nᵢ − 1)sᵢ² / (N − k)`
- Test istatistiği:
  `T = (N − k) × ln(s_p²) − Σ (nᵢ − 1) × ln(sᵢ²)`
- Correction factor: `C = 1 + [ Σ(1/(nᵢ − 1)) − 1/(N − k) ] / [ 3(k − 1) ]`
- `χ² = T / C`
- Serbestlik: `df = k − 1`
- `p = 1 − CDF_χ²(χ², df)`

### 5.3 Levene Testi (k ≥ 2, merkez = median → Brown-Forsythe)

- Her gözlem için merkezden mutlak sapma: `Zᵢⱼ = |xᵢⱼ − x̃ᵢ|` (x̃ᵢ = grup medyanı; `"mean"` seçilirse x̄ᵢ kullanılır)
- Z değerleri üzerinde tek yönlü ANOVA:
  - `Z̄ᵢ = (1/nᵢ) × Σ Zᵢⱼ`, `Z̄.. = (1/N) × Σ Zᵢⱼ`
  - `SSB_Z = Σ nᵢ(Z̄ᵢ − Z̄..)²`, `dfB = k − 1`
  - `SSW_Z = Σ Σ (Zᵢⱼ − Z̄ᵢ)²`, `dfW = N − k`
  - `W = (SSB_Z / dfB) / (SSW_Z / dfW)`
- `p = 1 − CDF_F(W, dfB, dfW)`

### 5.4 F-Testi (sadece k = 2, iki grup varyans oranı)

- `F = s₁² / s₂²` (büyük varyans payaya konur, bu yüzden F ≥ 1)
- Serbestlik: `df1 = n₁ − 1`, `df2 = n₂ − 1`
- İki yönlü p: `p = 2 × min(1 − CDF_F(F, df1, df2), CDF_F(F, df1, df2))`, sınır 1'e eşitlenir.
- Tek yönlü (`greater`): `p = 1 − CDF_F(F, df1, df2)`
- Güven aralığı varyans oranı için: `(s₁²/s₂²) / F_crit` … `(s₁²/s₂²) × F_crit` (F dağılımı temel).

### 5.5 Güven Aralığı (varyans oranı, k = 2)

- `ratio = s₁² / s₂²`
- `ci_low = ratio / F_(1 − α/2, df1, df2)`
- `ci_high = ratio × F_(1 − α/2, df2, df1)`
- (F dağılımı asimetrik olduğu için üst ve alt kritik değerler farklıdır.)

### 5.6 Etki Büyüklüğü (varyans testi için standartlaşmış metrik yoktur)

Bu testte klasik Cohen's d benzeri etkisi yoktur. Bunun yerine:

- **Varyans oranı (Variance Ratio):** `VR = max(sᵢ²) / min(sᵢ²)`.
- `effect_size` = `VR` (float).
- `effect_size_label`:
  - `VR < 1.5` → `"küçük"` (neredeyse eşit)
  - `1.5 ≤ VR < 4.0` → `"orta"` (dikkat)
  - `4.0 ≤ VR < 10.0` → `"büyük"` (şüphe, eşit varyans ihlali riski — warn seviyesi)
  - `VR ≥ 10.0` → `"büyük"` (şüphe, eşit varyans ihlali — fail seviyesi)

Bu eşikler 00-index §3`'teki "varyans oranı 4–10 => warn, >10 => fail" kuralıyla uyumludur.

---

## 6. Çıktı Şeması

### 6.1 Skaler anahtarlar (results)

| Anahtar | Anlamı | Biçim / Örnek |
|--------|--------|--------------|
| `statistic` | χ² (Bartlett), W (Levene), F (F-test) | float, 6 hane |
| `p` | Ham p-değeri | float, 6 hane |
| `p_display` | UI gösterimi | `"<0,001"` veya `"0,023"` |
| `df` | k − 1 (Bartlett/Levene); F-test için `df1`, `df2` | float |
| `df1`, `df2` | F-test serbestlikleri | float |
| `effect_size` | Varyans oranı VR | float, 6 hane |
| `effect_size_label` | `"küçük"` / `"orta"` / `"büyük"` | string |
| `ci_low` | Varyans oranı CI alt sınırı | float, 6 hane |
| `ci_high` | Varyans oranı CI üst sınırı | float, 6 hane |
| `ci_level` | 0.95 | float |
| `alpha` | 0.05 | float |

### 6.2 Tablolar

| Tablo ID | Sütunlar (onaylı ondalık hane) | İçerik |
|----------|--------------------------------|--------|
| `group_variance_summary` | `grup` (metin), `n` (0), `ortalama` (4), `varyans` (4), `std` (4) | k satır |
| `variance_test_result` | `test` (metin), `statistic` (4), `df` (1) veya `df1`,`df2` (1), `p` (4), `method` (metin) | tek satır |
| `variance_ratio_ci` (k=2) | `ratio` (4), `ci_low` (4), `ci_high` (4), `df1` (1), `df2` (1) | tek satır |

### 6.3 Uyarılar (`warnings`)

- Bartlett + normallik fail: `"Bartlett normallik hassas; Levene önerilir."`
- Varyans oranı > 4: `"Varyans oranı 4'ü aştı; eşit varyans varsayımı şüpheli."`
- F-test k ≠ 2: hata (F-test sadece iki grup için).

### 6.4 Yorum (`interpretation`)

| Şablon ID | Koşul | Metin kalıbı |
|-----------|-------|--------------|
| `T08-PASS` | p ≥ α | `"Gruplar arasında varyans farkı istatistiksel olarak anlamlı değil (p {p_display}). Eşit varyans varsayımı kabul edilebilir."` |
| `T08-FAIL` | p < α | `"Gruplar arasında varyans farkı istatistiksel olarak anlamlı (p {p_display}). Eşit varyans varsayımı ihlal edilmiş."` |
| `T08-VR-BUYUK` | VR ≥ 4 | `"Varyans oranı {VR} (büyük); en değişken grup en sabitinden {VR} kat daha değişken."` |
| `T08-METHOD` | method = levene | `"Levene (Brown-Forsythe) testi kullanıldı; normallik ihlaline karşı dayanıklıdır."` |

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| **Sıfır varyans** (bir ya da daha fazla grupta tüm değerler aynı) | sᵢ² = 0 → Bartlett ln(0) tanımsız; Levene Z = 0 → W tanımsız; F-test payda sıfır. `reference_only: true`, uyarı: `"Bir veya daha fazla grupta varyans sıfır; varyans testi hesaplanamaz."` |
| **Tek gözlem bir grupta** (nᵢ = 1) | sᵢ² tanımsız (df = 0). `CTRL-MIN-N` failsa hata döner. |
| **Tüm değerler aynı** (tüm gruplarda) | Tüm sᵢ² = 0 → aynı sıfır varyans kuralı. |
| **Aşırı küçük p** | p < 0.001 → `p_display = "<0,001"`. |
| **Çok büyük n** | Sınır yok; büyük n'de çok küçük varyans farkları da anlamlı çıkar (VR'ye bakın). |
| **Eksik veri** | Satır bazlı silme; `n_used` güncellenir. |
| **np < 5** | Bu testte geçerli değil (oran testine aittir). |
| **F-test k ≠ 2** | Hata: F-test sadece iki grup için. Bartlett veya Levene kullanın. |

---

## 8. Yorum Şablonu

### 8.1 Eşit varyans (p ≥ α)

- `"Gruplar arasında varyans farkı istatistiksel olarak anlamlı değil (p {p_display}). Eşit varyans varsayımı sağlanmış sayılır."`
- `"VR = {VR}, etki {label}."`

### 8.2 Eşit değil (p < α)

- `"Gruplar arasında varyans farkı istatistiksel olarak anlamlı (p {p_display}). Eşit varyans varsayımı ihlal edilmiş."`
- `"Bu durumda klasik ANOVA (pooled) yerine Welch ANOVA ve Games-Howell post-hoc önerilir."`

### 8.3 Varyans oranı yorumu

- `VR < 1.5`: `"Varyans oranı {VR}; gruplar neredeyse eşit varyansa sahiptir."`
- `1.5 ≤ VR < 4.0`: `"Varyans oranı {VR}; orta ölçüde farklılık var, dikkatli olun."`
- `VR ≥ 4.0`: `"Varyans oranı {VR} ≥ 4; eşit varyans varsayımı şüpheli."`

### 8.4 Method varyantı

- Bartlett + normallik var: `"Bartlett testi kullanıldı; normallik varsayımı sağlandı."`
- Levene (median): `"Levene (Brown-Forsythe) testi kullanıldı; normallik ihlaline karşı dayanıklıdır."`
- F-test: `"F-testi kullanıldı (sadece iki grup için)."`

### 8.5 Varsayım ihlali var

- `"Normallik ihlal edildiği için Bartlett sonucu reference_only sayılır; Levene tercih edilmelidir."`

### 8.6 Varsayım ihlali yok

- `"Varsayımlar sağlandı. Sonuç güvenilir."`

---

## 9. Referans

- Bartlett, M.S. (1937), *"Properties of sufficiency and statistical tests of homogeneity of variances"*, Proceedings of the Royal Society of Edinburgh — Bartlett testi.
- Levene, H. (1960), *"Robust tests for equality of variances"*, in Ingram Olkin et al. (eds.), *Contributions to Probability and Statistics* — Levene testi.
- Brown, M.B. & Forsythe, A.B. (1974), *"Robust tests for the equality of variances"*, Journal of the American Statistical Association — Brown-Forsythe (merkez = median).
- Snedecor, G.W. & Cochran, W.G., *Statistical Methods* — F-testi varyans oranı için.
- Montgomery, D.C. & Runger, G.C., *Applied Statistics and Probability for Engineers*, 7th Ed. — varyans homojenliği, ANOVA önkoşulu.
- NIST/SEMATECH e-Handbook, §7.4.4.2 — Levene ve Bartlett testleri.

---

## Geliştirici Notları

- **Python eşlik testi:**
  - Bartlett: `scipy.stats.bartlett(*groups)` → `statistic` (χ², correction uygulanmış), `pvalue`. df = k − 1 manuel.
  - Levene: `scipy.stats.levene(*groups, center='median')` → `statistic` (W), `pvalue`. `center='mean'` klasik Levene.
  - F-test (iki grup): `scipy.stats.f_var(s1², s2², dfn=n1−1, dfd=n2−1)` veya `F = s1²/s2²` ile `scipy.stats.f.cdf`; df1, df2 manuel.
- **Sayısal eşlik:** `statistic`, `p` değerleri `scipy.stats.bartlett` / `scipy.stats.levene` ile birebir eşleşmeli. Bartlett corrected χ² kullanılır (scipy varsayılanı corrected'tır).
- **Varyans oranı CI:** `scipy.stats.f.interval` ile F kritik değerleri alınır, oran üzerinden çarpım/bölümle CI hesaplanır.
- **Effect size:** VR = max(sᵢ²)/min(sᵢ²); eşikler 1.5 / 4.0.
- **p_display:** p < 0.001 → `"<0,001"`.
- Tüm floatlar `round(x, 6)`; CI uçları 6 ondalık, UI'da 4 ondalık.

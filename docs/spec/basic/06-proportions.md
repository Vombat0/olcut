# Tek ve İki Oran Testi (One- and Two-Proportion Tests)

**Dosya:** `06-proportions.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz kodu:** `basic/06-proportion` (00-index.md §1 ile uyumlu)  
**İlişki:** `00-index.md` §2 (ortak çıkış zarfı), §3 (ortak kontrol bileşenleri), §4 (minimum n), §5 (çoklu karşılaştırma)

---

## 1. Amaç

Bir veya iki bağımsız gruptaki olay oranını (proportion / rate) hipotetik bir değerle karşılaştırır veya iki grup oranını birbirleriyle karşılaştırır. Kalite mühendisi şu iş sorularını yanıtlar:

- Tek oran: *"Bozuk oran %5'in üzerinde mi?"* (örnek: lot kalitesi, defekt oranı, geçiş/kalma testi)
- İki oran: *"İki iş hattındaki boşluk oranları arasında fark var mı?"* (örnek: A hattı vs B hattı, işçi A vs işçi B, yeni vs eski Süreç)

Yöntemler:

- **Normal yaklaşım (normal approximation / z testi):** n büyük olduğunda.
- **Süreklilik düzeltmesi (continuity correction / Yates):** 2×2 ki-kare ve iki oran testi için varsayılan açıktır.
- **Kesin/binomial yöntem (exact binomial):** küçük örneklem veya np < 5 olduğunda; tek oran için tek yönlü veya iki yönlü kesin binomial testi.
- **Fisher kesin testi (Fisher exact):** 2×2 çapraz tabloda, özellikle küçük beklenen sıklıkta.
- **Ki-kare testi:** iki oran karşılaştırmasında büyük örneklemde alternatif.

Güven aralığı: her oran için **Wilson güven aralığı** (varsayılan), iki oran farkı için Wilson/Newcombe veya normal'approximation CI.

---

## 2. Girdiler

### 2.1 Tek Oran Testi

| Kolon rolü | Ad (örnek) | Veri tipi | Açıklama |
|------------|------------|-----------|----------|
| Olay sayısı | `x` / `count` | Tamsayı (integer) | Olayın meydana geldiği gözlem sayısı (boşluk, defekt vb.) |
| Toplam gözlem | `n` | Tamsayı (integer) | Toplam deneme / üretilen parça sayısı |
| Hipotez oranı | `p0` | Ondalık (float) | Karşılaştırılacak referans oran (0 < p0 < 1) |

### 2.2 İki Oran Testi

| Kolon rolü | Ad (örnek) | Veri tipi | Açıklama |
|------------|------------|-----------|----------|
| Grup 1 olay | `x1` | Tamsayı | Grup 1'deki olay sayısı |
| Grup 1 toplam | `n1` | Tamsayı | Grup 1'deki toplam gözlem |
| Grup 2 olay | `x2` | Tamsayı | Grup 2'deki olay sayısı |
| Grup 2 toplam | `n2` | Tamsayı | Grup 2'deki toplam gözlem |

- Eksik değer: `x` veya `n` eksikse o satır listwise silinir (`CTRL-MISSING`).
- Geçerlilik: `0 ≤ x ≤ n`, `n > 0`, `0 < p0 < 1`. Aksi halde hata.
- Minimum örneklem: `n ≥ 1` (`CTRL-MIN-N`). Normal yöntem için ek koşul: `n·p0 ≥ 5` ve `n·(1−p0) ≥ 5` (tek oran); iki oran için her grupta bu koşul veya kombineli beklenen sayı kuralı (`CTRL-EXP-COUNT`).

---

## 3. Seçenekler

| Seçenek | Varsayılan | Açıklama |
|---------|------------|----------|
| `alpha` | 0.05 | Anlamlılık düzeyi |
| `alternative` | `"two-sided"` | `"two-sided"` (≠), `"less"` (<), `"greater"` (>) |
| `ci_level` | 0.95 | Güven aralığı düzeyi |
| `method` | `"normal+CC"` | Tek oran: `"exact"` / `"normal"` / `"normal+CC"`; İki oran: `"normal+CC"` / `"normal"` / `"chi2"` / `"fisher"` |
| `continuity_correction` | `True` | Yates sürekli düzeltilmesi (2×2 ve iki oran z testi) |
| `pooled` | `True` | İki oran testi için pooled standart hata kullanımını kontrol eder |
| `effect_size_metric` | `"cohen_h"` | `"cohen_h"` (Cohen's h) veya `"risk_difference"` |

---

## 4. Varsayımlar ve Kontroller

### 4.1 Ortak Kontrol Bileşenleri (index §3)

| ID | İçerir mi? | Not |
|----|-----------|-----|
| `CTRL-MISSING` | Evet | Listwise silme |
| `CTRL-MIN-N` | Evet | n ≥ 1; normal yöntem için np₀ ≥ 5 ve n(1−p₀) ≥ 5 |
| `CTRL-INDEP` | Evet | İki oran testi: gruplar arası bağımsızlık kullanıcı teyidi ile |
| `CTRL-EXP-COUNT` | Evet | Beklenen sıklık E ≥ 5 (ki-kare) / E ≥ 1 (2×2 Fisher); 2×2'de küçük E'de Fisher |

### 4.2 Varsayım CTRL-EXP-COUNT — Beklenen Sıklık (Expected Count)

Uygulandığı alan: iki oran testi (ki-kare / normal'approximasyon) ve tek oran (normal'approximasyon).

- **Kontrol yöntemi:** Tek oran: `E₁ = n·p₀`, `E₂ = n·(1−p₀)`. İki oran (ki-kare): her hücredeki beklenen sayı `E = (satır toplamı × sütun toplamı) / N`.
- **Kesin eşik:** Tüm beklenen sayı `E ≥ 5` → geçerli. `1 ≤ E < 5` → uyarı. `E < 1` → ki-kare geçersiz, Fisher kesin testi zorunlu.
- **Sınıflandırma:**
  - Tüm E ≥ 5 → `pass`.
  - En az biri 1 ≤ E < 5 → `warn`.
  - En az biri E < 1 → `fail`.
- **Türkçe uyarı metni (`fail`):** `"Beklenen sıklık 1'den küçük (E < 1). Ki-kare testi geçersiz; Fisher kesin testi kullanın."`
- **Türkçe uyarı metni (`warn`):** `"Beklenen sıklık 1–5 arası (1 ≤ E < 5). Ki-kare ungefittir; Fisher kesin testi önerilir."`
- **Çözüm önerisi:** Fisher kesin testi (`method="fisher"`) veya örneklem büyütülür.

### 4.3 Varsayım CTRL-INDEP — Bağımsızlık (İki Oran)

- **Kontrol yöntemi:** Kullanıcı teyidi (iki grup bağımsız mü?). `timestamp` varsa grup içi runs testi.
- **Kesin eşik:** Kullanıcı onayı = `pass`; yoksa `warn`.
- **Türkçe uyarı metni (`warn`):** `"İki grup arasındaki bağımsızlık kullanıcı tarafından onaylanmadı. Bağımsızlık ihlali p-değerini etkileyebilir."`
- **Çözüm önerisi:** Eşleştirilmiş veri için 05-paired-t / McNemar (eşleştirilmiş oran) kullanılmalı.

---

## 5. Hesap

### 5.1 Tek Oran Testi

Örnek oran: `p̂ = x / n`

#### A) Kesin Binomial Testi (exact binomial)

- p-değeri: Binomial(n, p₀) dağılımından.
- `"two-sided"`: `p = 2 × min(P(X ≤ x), P(X ≥ x))`, sınır 1'e eşitlenir.
- `"less"`: `p = P(X ≤ x)`
- `"greater"`: `p = P(X ≥ x)`
- Güven aralığı: Clopper-Pearson (kesin) veya Wilson. Bu spesifikasyonda **Wilson CI** varsayılandır.

#### B) Normal Yaklaşımı (z testi) — `method="normal"` veya `"normal+CC"`

- Standart hata (hipotez altında): `SE₀ = √[ p₀(1−p₀) / n ]`
- **Süreklilik düzeltmesi (Yates / continuity correction):** `CC = 0.5 / n` (tek oran için observations correction; iki oranda 0.5 hücre kaydırması).
- `z = (p̂ − p₀) / SE₀` (CC'siz)
- `z = (p̂ − p₀ − sign(p̂ − p₀) × CC) / SE₀` (CC'li, `"two-sided"` için; tek yönlü benzer şekilde)
- `p = 2 × (1 − Φ(|z|))` (iki yönlü), Φ = standart normal CDF.

#### C) Wilson Güven Aralığı (tek oran, zorunlu)

```
center = (p̂ + z²/(2n)) / (1 + z²/n)
half_width = [ z / (1 + z²/n) ] × √[ p̂(1−p̂)/n + z²/(4n²) ]
ci_low   = center − half_width
ci_high  = center + half_width
```
Burada `z = z_(1 − α/2)` (iki yönlü CI için).

### 5.2 İki Oran Testi

Örnek oranlar: `p̂₁ = x₁/n₁`, `p̂₂ = x₂/n₂`, pooled oran: `p̂ = (x₁ + x₂) / (n₁ + n₂)`

#### A) Z testi (normal'approximasyon)

- **Pooled SE (varsayılan, `pooled=True`):** `SE_pooled = √[ p̂(1−p̂) × (1/n₁ + 1/n₂) ]`
- **Unpooled SE (`pooled=False`):** `SE_unpooled = √[ p̂₁(1−p̂₁)/n₁ + p̂₂(1−p̂₂)/n₂ ]`
- `z = (p̂₁ − p̂₂) / SE`
- Süreklilik düzeltmesi (Yates, iki oran): `|p̂₁ − p̂₂| − 0.5 × (1/n₁ + 1/n₂)` payda numaratorundan çıkarılır (sadece `continuity_correction=True`).
- `p = 2 × (1 − Φ(|z|))` (iki yönlü)

#### B) Ki-kare Testi (2×2 çapraz tablo)

| | Olay | Olmayan | Toplam |
|---|------|---------|--------|
| Grup 1 | x₁ | n₁−x₁ | n₁ |
| Grup 2 | x₂ | n₂−x₂ | n₂ |
| Toplam | x₁+x₂ | ... | N |

- Beklenen: `Eᵢⱼ = (satır toplamı × sütun toplamı) / N`
- `χ² = Σ (O − E)² / E`, df = 1.
- Yates CC: `χ² = Σ (|O − E| − 0.5)² / E` (2×2'de).
- `p = 1 − CDF_χ²(χ², df=1)`

#### C) Fisher Kesin Testi

- 2×2 tablo için hipergeometrik dağılımdan kesin p-değeri.
- `"two-sided"`: gözlenen olaslıktan küçük veya eşit olan tüm tabloların olasılıkları toplanır.

#### D) İki Oran Farkı Güven Aralığı (Newcombe / Wilson tabanlı veya normal)

- Fark: `δ = p̂₁ − p̂₂`
- Normal CI (unpooled SE): `ci_low = δ − z × SE_unpooled`, `ci_high = δ + z × SE_unpooled`
- Wilson/Newcombe tercih edilir küçük n'de.

### 5.3 Etki Büyüklüğü (zorunlu)

#### A) Cohen's h (oranlar için)

`h = 2 × arcsin(√p̂₁) − 2 × arcsin(√p̂₂)` (iki oran)
Tek oran: `h = 2 × arcsin(√p̂) − 2 × arcsin(√p₀)`

Eşikler (Cohen, 1988): `h < 0.20` → çok küçük/eksik; `0.20 ≤ h < 0.50` → `küçük`; `0.50 ≤ h < 0.80` → `orta`; `h ≥ 0.80` → `büyük`.

#### B) Risk Farkı (Risk Difference, RD)

`RD = p̂₁ − p̂₂` (iki oran) veya `p̂ − p₀` (tek oran).

`effect_size_label` = `"küçük"` / `"orta"` / `"büyük"` (Cohen's h eşikleriyle).

### 5.4 Tam formül seti

```
Tek oran:
p̂       = x / n
SE₀     = sqrt(p₀(1−p₀) / n)
z       = (p̂ − p₀) / SE₀             [normal, CC'siz]
z_CC    = (p̂ − p₀ − sign(p̂−p₀)·0.5/n) / SE₀   [normal+CC]
p       = 2 × (1 − Φ(|z|))
Wilson: center, half_width, ci_low, ci_high (yukarı §5.1.C)

İki oran:
p̂₁      = x₁ / n₁, p̂₂ = x₂ / n₂
p̂       = (x₁+x₂)/(n₁+n₂)
SE_pool = sqrt(p̂(1−p̂)(1/n₁ + 1/n₂))
SE_unp  = sqrt(p̂₁(1−p̂₁)/n₁ + p̂₂(1−p̂₂)/n₂)
z       = (p̂₁ − p̂₂) / SE
χ²      = Σ(O−E)²/E, df = 1
h       = 2·arcsin(√p̂₁) − 2·arcsin(√p̂₂)
RD      = p̂₁ − p̂₂
ci      = δ ± z × SE (fark için)
```

---

## 6. Çıktı Şeması

### 6.1 Skaler anahtarlar (results)

| Anahtar | Anlamı | Biçim / Örnek |
|--------|--------|--------------|
| `statistic` | z veya χ² | float, 6 hane |
| `p` | Ham p-değeri | float, 6 hane |
| `p_display` | UI gösterimi | `"<0,001"` veya `"0,023"` |
| `df` | 1 (z/chi2) veya null (exact/fisher) | float |
| `effect_size` | Cohen's h | float, 6 hane |
| `effect_size_label` | `"küçük"` / `"orta"` / `"büyük"` | string |
| `ci_low` | CI alt sınırı (oran veya fark) | float, 6 hane |
| `ci_high` | CI üst sınırı | float, 6 hane |
| `ci_level` | 0.95 | float |
| `alpha` | 0.05 | float |
| `alternative` | `"two-sided"` / `"less"` / `"greater"` | string |

### 6.2 Tablolar

| Tablo ID | Sütunlar | İçerik |
|----------|----------|--------|
| `proportion_summary` | `n` (0), `x` (0), `p_hat` (4), `ci_low` (4), `ci_high` (4), `method` (metin) | tek veya iki satır (grup başına) |
| `test_result` | `statistic` (4), `df` (1), `p_raw` (4), `p_adj` (4), `method` (metin), `effect_size` (3), `effect_size_label` (metin) | tek satır |
| `contingency_table` (iki oran) | `grup`, `olay`, `olmayan`, `toplam`, `beklenen_olay`, `beklenen_olmayan` | 2 satır + toplam satır |

### 6.3 Uyarılar (`warnings`)

- `CTRL-EXP-COUNT` warn/fail: uygun metin §4.2'dan.
- `np₀ < 5` veya `n(1−p₀) < 5`: `"Normal yaklaşım için np₀ ≥ 5 ve n(1−p₀) ≥ 5 koşulu sağlanmadı; kesin binomial testi önerilir."`
- `continuity_correction=True`: `"Yates sürekli düzeltilmesi uygulandı."`

### 6.4 Yorum (`interpretation`)

| Şablon ID | Koşul | Metin kalıbı |
|-----------|-------|--------------|
| `T06-SIG` | p < α | `"Oran farkı istatistiksel olarak anlamlı (z = {z}, p {p_display}). Etki büyüklüğü {label} (h = {h})."` |
| `T06-NS` | p ≥ α | `"Oran farkı istatistiksel olarak anlamlı değil (p {p_display})."` |
| `T06-EXACT` | method = exact | `"Kesin binomial testi kullanıldı (np₀ < 5 veya n(1−p₀) < 5)."` |
| `T06-FISHER` | method = fisher | `"Fisher kesin testi kullanıldı (beklenen sıklık E < 5)."` |

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| **Sıfır varyans / tüm aynı** (x = 0 veya x = n) | p̂ = 0 veya 1. Normal SE = 0 → normal z testi tanımsız. Kesin binomial veya Fisher kullanılır; Wilson CI sınırlıdır (0 veya 1'e sıfırlar). |
| **Tek gözlem** (n = 1) | df = 0 olmaz (oran testi df yok), ancak normal yaklaşım için np₀ ≥ 5 koşulu failsa kesin testi zorunlu. |
| **Aynı değerler** (p̂₁ = p̂₂) | z = 0, p = 1.0, CI 0'ı içerir, anlamlı değil. |
| **Aşırı küçük p** | p < 0.001 → `p_display = "<0,001"`. |
| **Çok büyük n** | Sınır yok; büyük n'de çok küçük farklar da anlamlı çıkar (etki büyüklüğe bakın). |
| **Eksik veri** | x veya n eksikse satır silinir; `n_used` güncellenir. |
| **np < 5** | Tek oran: normal'approximasyon geçersiz, kesin binomial testi zorunlu (`method="exact"`). İki oran: `CTRL-EXP-COUNT` kuralı uygulanır. |

---

## 8. Yorum Şablonu

### 8.1 Anlamlı (p < α)

- `"İki grup oranı arasında istatistiksel olarak anlamlı fark var (p {p_display}). Fark {RD} ve 95% CI [{ci_low}, {ci_high}]. Bu aralık sıfırı içermiyor."`
- Etki varyantı (Cohen's h):
  - `h < 0.20`: `"Etki büyüklüğü çok küçük (h = {h})."`
  - `0.20 ≤ h < 0.50`: `"Etki büyüklüğü küçük (h = {h})."`
  - `0.50 ≤ h < 0.80`: `"Etki büyüklüğü orta (h = {h})."`
  - `h ≥ 0.80`: `"Etki büyüklüğü büyük (h = {h})."`

### 8.2 Anlamlı değil (p ≥ α)

- `"İki grup oranı arasında istatistiksel olarak anlamlı fark yok (p {p_display}). 95% CI [{ci_low}, {ci_high}] sıfırı içeriyor."`

### 8.3 Tek oran (p̂ vs p₀)

- `"Örnek oranı {p_hat}, hedef oranı {p₀}'den {'farklı' / 'büyük' / 'küçük'} (p {p_display})."` + CI ve etki yorumu.

### 8.4 Varsayım ihlali (CTRL-EXP-COUNT = fail)

- `"Beklenen sıklık kuralı ihlal edildi (E < 1). Sonuç reference_only; Fisher kesin testi önerilir."`

### 8.5 Varsayım ihlali yok

- `"Varsayımlar sağlandı. Sonuç güvenilir."`

---

## 9. Referans

- Montgomery, D.C. & Runger, G.C., *Applied Statistics and Probability for Engineers*, 7th Ed. — oran testi, z testi, ki-kare.
- Cohen, J., *Statistical Power Analysis for the Behavioral Sciences*, 2nd Ed. (1988) — Cohen's h etki büyüklüğü.
- Newcombe, R.G. (1998), *"Interval estimation for the difference between independent proportions: comparison of eleven methods"*, Statistics in Medicine — Wilson/Newcombe CI.
- Agresti, A. & Coull, B.A. (1998), *"Approximate is better than 'exact' for interval estimation of binomial proportions"*, The American Statistician — Wilson CI.
- Fisher, R.A. (1934/1935) — Fisher kesin testi.
- NIST/SEMATECH e-Handbook, §7.2 — oran testleri ve güven aralıkları.

---

## Geliştirici Notları

- **Python eşlik testi:**
  - Tek oran kesin: `statsmodels.stats.proportion.proportion_confint(x, n, alpha=..., method='wilson')` ve `binom_test` / `binomtest` (scipy ≥ 1.7: `scipy.stats.binomtest`).
  - Tek oran z: `statsmodels.stats.proportion.proportions_ztest(count=x, nobs=n, value=p0, alternative=..., prop_var=None)`.
  - İki oran z: `statsmodels.stats.proportion.proportions_ztest(count=[x1, x2], nobs=[n1, n2], alternative=...)`, `pooled=True` varsayılan.
  - Ki-kare 2×2: `scipy.stats.chi2_contingency([[x1, n1-x1], [x2, n2-x2]], correction=True)` (Yates varsayılan True).
  - Fisher: `scipy.stats.fisher_exact([[x1, n1-x1], [x2, n2-x2]], alternative=...)`.
- **Wilson CI:** `proportion_confint(method='wilson')` ile karşılaştırılmalı (birebir eşleşmeli).
- **Cohen's h:** `2 × arcsin(√p₁) − 2 × arcsin(√p₂)`; `scipy` doğrudan sağlamaz, elle hesaplanır.
- **p_display:** p < 0.001 → `"<0,001"`; aksi 3 ondalık Türkçe virgül.
- Tüm floatlar `round(x, 6)`; `df` iki oran z testi için 1.0, exact/fisher için null.

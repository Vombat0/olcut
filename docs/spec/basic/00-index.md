# Temel İstatistik Analizleri Spesifikasyonu — İndeks

**Ürün:** Ölçüt — Web tabanlı SPC ve Kalite Analizi Platformu  
**Modül:** `basic` (temel istatistiksel analizler — SPC dışı)  
**Sürüm:** 1.0 (Taslak)  
**Tarih:** 2026-11-28  
**Hedef Kitle:** Kalite ve Üretim Mühendisleri (Minitab kullanıcıları)  
**İlişki:** `docs/spec/spc/` ile aynı çıktı zarfı, aynı Güven Kartı ve aynı Türkçe uyarı üslubu kullanılır.

---

## 1. Dosya Listesi

| Dosya | Analiz | Durum |
|-------|--------|-------|
| [`00-index.md`](00-index.md) | Bu indeks: ortak zarf, ortak kontroller, eşikler, teslim özeti | ✅ |
| [`01-descriptive.md`](01-descriptive.md) | Tanımlayıcı istatistikler + grafiksel özet (histogram, boxplot, Q-Q) | ✅ |
| [`02-normality.md`](02-normality.md) | Normallik testleri: Anderson-Darling (birincil), Shapiro-Wilk, Ryan-Joiner | ✅ |
| [`03-one-sample-t.md`](03-one-sample-t.md) | Tek örneklem t testi (μ = μ₀) | ✅ |
| [`04-two-sample-t.md`](04-two-sample-t.md) | İki örneklem t testi — varsayılan Welch, seçenek pooled | ✅ |
| [`05-paired-t.md`](05-paired-t.md) | Eşleştirilmiş t testi (farklar üzerinden) | ✅ |
| [`06-proportions.md`](06-proportions.md) | Tek ve iki oran testi (exact / normal+CC / Fisher / ki-kare) | ✅ |
| [`07-one-way-anova.md`](07-one-way-anova.md) | Tek yönlü ANOVA + Tukey HSD (+ Bonferroni / Holm seçenekleri) | ✅ |
| [`08-equal-variance.md`](08-equal-variance.md) | Eşit varyans: F-test, Bartlett, Levene (Brown-Forsythe) | ✅ |
| [`09-correlation.md`](09-correlation.md) | Pearson r ve Spearman ρ (+ Fisher z güven aralığı) | ✅ |
| [`10-regression.md`](10-regression.md) | Basit ve çoklu doğrusal regresyon (OLS) | ✅ |
| [`11-chi-square.md`](11-chi-square.md) | Ki-kare: uyum (GOF) + bağımsızlık (çapraz tablo), Fisher 2×2 | ⏳ |
| [`12-nonparametric.md`](12-nonparametric.md) | Mann-Whitney U, Wilcoxon signed-rank, Kruskal-Wallis + Dunn | ⏳ |
| [`13-power-sample-size.md`](13-power-sample-size.md) | Güç analizi ve örneklem büyüklüğü (t, oran, ANOVA; tahmin modu) | ⏳ |

---

## 2. Ortak Çıktı Zarfı (Tüm Analizler İçin Zorunlu)

Her analiz aynı JSON zarfını döndürür. UI bu zarftan Güven Kartı + sonuç + yorum üretir.

```json
{
  "analysis_id": "basic/03-one-sample-t",
  "inputs": { "value_col": "cap", "group_col": null, "options_used": {} },
  "options": { "alpha": 0.05, "alternative": "two-sided", "ci_level": 0.95 },
  "data_summary": { "n_raw": 100, "n_used": 98, "n_dropped": 2, "drop_reason": "missing" },
  "assumptions": [
    {
      "id": "CTRL-NORM",
      "name_tr": "Normallik",
      "method": "anderson_darling (n>=8) + shapiro_wilk (3<=n<=5000) + ryan_joiner (4<=n<=1000)",
      "threshold": "p>=0.05 => pass; 0.01<=p<0.05 => warn; p<0.01 => fail",
      "status": "pass | warn | fail",
      "evidence": { "statistic": 0.42, "p": 0.31, "n": 98 },
      "message_tr": "...",
      "solution_tr": "..."
    }
  ],
  "trust_card": "ok | warn | risk",
  "reference_only": false,
  "results": { "statistic": 2.31, "p": 0.023, "p_display": "0,023", "df": 97,
               "effect_size": 0.234, "effect_size_label": "küçük",
               "ci_low": 0.03, "ci_high": 1.21, "ci_level": 0.95 },
  "tables": [ { "id": "...", "columns": [...], "rows": [...] } ],
  "warnings": ["..."],
  "interpretation": { "template_id": "T03-SIG", "text_tr": "..." }
}
```

### 2.1 Standart skaler anahtarlar (birebir isimler)

| Anahtar | Anlamı | Biçim |
|---------|--------|------|
| `statistic` | Test istatistiği (t, F, χ², z, r, ...) | float, 6 hane |
| `p` | Ham p-değeri | float, 6 hane |
| `p_display` | UI gösterimi: p < 0.001 ise `"<0,001"`, yoksa 3 hane Türkçe virgül (`"0,023"`) | string |
| `df` | Serbestlik derecesi (tek) — iki df varsa `df1`, `df2` | float |
| `effect_size` | Test-spesifik etki büyüklüğü (d, h, V, r, η², ω², R²...) | float, 6 hane |
| `effect_size_label` | `küçük` / `orta` / `büyük` (eşikler analize özel bölümde) | string |
| `ci_low`, `ci_high` | Güven aralığı uçları | float, 6 hane |
| `ci_level` | Güven düzeyi (varsayılan 0.95) | float |
| `alpha` | Anlamlılık düzeyi (varsayılan 0.05) | float |
| `alternative` | `two-sided` (varsayılan) / `less` / `greater` | string |

### 2.2 Ondalık ve biçim kuralları

- **JSON:** tüm floatlar `round(x, 6)`.
- **UI:** Türkçe biçim — ondalık ayırıcı virgül, binlik ayırıcı nokta. İstatistikler 4 hane, etki büyüklükleri 3 hane, yüzdeler 2 hane, p `p_display` kuralıyla.
- **Tablo sütunları:** sağdan hizalı, `tabular-nums`; her sütunun ondalık hane sayısı `tables[].columns[].decimals` ile gelir.

### 2.3 Güven Kartı eşlemesi (tasarım ilkesi "Varsayım her zaman görünür")

| `assumptions[].status` | Güven Kartı | UI etiketi |
|------------------------|-----------|------------|
| hepsi `pass` | `ok` | **Tamam** |
| en az biri `warn`, biri `fail` yok | `warn` | **Dikkat** |
| en az biri `fail` | `risk` | **Risk** |

- Herhangi bir `fail` varsa: ilgili sonuç `reference_only: true` olur; metrik ya "yalnızca referans" etiketiyle gösterilir ya da hesaplanamazsa `null` + `warnings` girdisi döner. **Asla sessizce yanlış değer basılmaz.**
- Varsayım satırı biçimi sabittir: **durum · kanıt (sayı) · çözüm (eylem)**.

### 2.4 Ortak veri kuralları (SPC `data-requirements.md` ile aynı)

- Eksik veri: **listwise silme** (09 korelasyonda seçenek `pairwise`). Silinen satır sayısı `data_summary` + `warnings` içinde raporlanır.
- Aykırı değer: **asla otomatik atılmaz** (`outlier_policy = "none"`, SPC ile aynı). Sadece Grubbs ile işaretlenir (bkz. `CTRL-OUTLIER`).
- `timestamp` varsa veri zaman sırasına dizilir; yoksa yükleme sırası kullanılır (uyarı ile).
- NaN / Inf değerler otomatik düşülür ve sayılır.

---

## 3. Ortak Kontrol Bileşenleri (Shared Controls)

Bu bileşenler bir kez tanımlanır; analiz dosyaları bunlara ID ile atıfta bulunur.

| ID | Adı | Kullanan analizler | Tanım (kısa) |
|----|-----|--------------------|--------------|
| `CTRL-MISSING` | Eksik veri | hepsi | Listwise silme; sayım raporu |
| `CTRL-MIN-N` | Minimum n | hepsi | Analize özel minimum n tablosu (aşağıda §4) |
| `CTRL-INDEP` | Bağımsızlık | 03,04,05,06,07,08,09,10,11,12 | `timestamp` varsa runs testi; yoksa kullanıcı teyidi; bkz. her dosya §4 |
| `CTRL-NORM` | Normallik bataryası | **02,03,04,05,07,09,10** | AD (birincil, n≥8) + SW (3≤n≤5000) + RJ (4≤n≤1000); ayrıntı `02-normality.md` §4 |
| `CTRL-OUTLIER` | Aykırı değer (Grubbs) | 03,04,05,09,10 | G_max > G_krit → `warn`, değer **atılmaz**; duyarlılık koşusu önerilir |
| `CTRL-EQ-VAR` | Eşit varyans | **04,07,08** | Levene (median, Brown-Forsythe) varsayılan; Bartlett seçenek; ek kural: varyans oranı 4–10 => warn, >10 => fail |
| `CTRL-EXP-COUNT` | Beklenen sıklık | 06, 11 | Ki-kare için E ≥ 5 / E ≥ 1 kuralı; 2×2'de Fisher |
| `CTRL-LIN` | Doğrusallık | 09, 10 | 09: \|r_pearson − ρ_spearman\| > 0.10 → uyarı; 10: RESET p < 0.05 |
| `CTRL-HOMO` | Homojen varyans (kalıntı) | 10 | Breusch-Pagan LM; `p ≥ 0.05` → `pass`; `p < 0.05` + HC3 → `warn`; `p < 0.05` + klasik SE → `fail` |
| `CTRL-DW` | Durbin-Watson | 10 (zaman sıralı veri) | DW ∈ [1.5, 2.5] → pass; dışı → `warn` |
| `CTRL-INFL` | Etki/çoklu doğrusallık | 10 | Cook D > 4/n → warn; kaldıraç h > 2p/n → warn; VIF > 10 → fail, 5–10 → warn |
| `CTRL-SHAPE` | Benzer şekil | 12 (Mann-Whitney) | Medyan yorumu için şekil benzerliği notu; Levene(ranks) ile kontrol |

**Normallik nerede ortak:** `CTRL-NORM` — **02, 03, 04, 05, 07, 09, 10** analizlerinde aynı batarya ve aynı eşikler kullanılır; tek yerden (`02-normality.md` §4) yönetilir.

> **Eşik kaynağı:** Bu dosyadaki eşikler tek doğru kaynaktır. Analiz dosyaları buradaki değerlerle çelişirse bu dosya geçerlidir.

---

## 4. Minimum Gözlem Sayıları (`CTRL-MIN-N`)

| Analiz | Minimum n | Not |
|--------|-----------|-----|
| 01 Tanımlayıcı | 1 | n=1'de varyans/GA `null` + uyarı |
| 02 Normallik | 3 (SW); AD için önerilen ≥ 8 | n<8 → uyarı "güç düşük" |
| 03 Tek örneklem t | 2 | df = n−1 ≥ 1 |
| 04 İki örneklem t | her grupta ≥ 2 | df ≥ 1 garantisi |
| 05 Eşleştirilmiş t | çift ≥ 2 | |
| 06 Oran testi | 1 | normal yöntem için ek koşul: np₀ ≥ 5 ve n(1−p₀) ≥ 5 |
| 07 ANOVA | k ≥ 2 grup ve N ≥ k+1 | df_w = N−k ≥ 1 |
| 08 Varyans testleri | her grupta ≥ 2 | |
| 09 Korelasyon | 3 | df = n−2 ≥ 1 |
| 10 Regresyon | n ≥ p+2 (p = parametre sayısı) | n < 10p ise uyarı |
| 11 Ki-kare | N ≥ 1 ve df ≥ 1 | beklenen sıklık kuralı `CTRL-EXP-COUNT` |
| 12 Nonparametrik | MW: her grup ≥ 1; Wilcoxon: n ≥ 1 (sıfır fark yoksa); KW: k ≥ 2, N > k | små n → exact yöntemler |
| 13 Güç/örneklem | — | girdi validasyonu dosya içinde |

Minimum karşılanmıyorsa: **hesaplama yapılmaz**, hata döner (`error`, zarf dışı) — SPC'deki "hesapla ama uyar" kuralı burada uygulanmaz; test anlamsızsa anlamsız sonuç üretmek kötüdür.

---

## 5. Çoklu Karşılaştırma Düzeltmesi (Ortak Kural)

- Varsayılan: **Tukey HSD** (07) FWER kontrolü ile; `CTRL` dışı ikili karşılaştırmalar (12 Dunn) **Bonferroni** varsayılan, seçenek **Holm**.
- `m` = karşılaştırma sayısı. Bonferroni: p_adj = min(1, m·p). Holm: p sıralı, eşik α/(m−i+1).
- Tüm düzeltilmiş p'ler tabloda `p_raw` ve `p_adj` olarak birlikte verilir.

---

## 6. Teslim Özeti

### 6.1 Dosya listesi
`00-index.md` + `01-descriptive.md` … `13-power-sample-size.md` — yukarıdaki tablo (§1).

### 6.2 Ortak kontrol bileşenleri
`CTRL-MISSING`, `CTRL-MIN-N`, `CTRL-INDEP`, `CTRL-NORM`, `CTRL-OUTLIER`, `CTRL-EQ-VAR`, `CTRL-EXP-COUNT`, `CTRL-LIN`, `CTRL-HOMO`, `CTRL-DW`, `CTRL-INFL`, `CTRL-SHAPE` — tablo §3; normallik bataryası 02/03/04/05/07/09/10'da ortaktır.

### 6.3 Geliştiricinin en çok hata yapacağı 5 nokta

1. **Serbestlik derecesi (df) karışıklığı** — pooled t'de df = n₁+n₂−2, Welch'te Satterthwaite; ANOVA'da df_w = N−k; bunları karıştırmak p'yi kökten değiştirir. Her dosyanın §5'indeki df formülü birebir uygulanmalı.
2. **Yates süreklilik düzeltmesi (0.5) unutuluyor** — 2×2 ki-kare ve iki oran testinde CC varsayılan açıktır; CC'siz ve CC'li sonuçlar aynı raporda karıştırılmamalı (`method` alanında belirtilir).
3. **Etki büyüklüğü için yanlış payda** — Cohen's d iki örneklemde **pooled SD** ile (sp), tek örneklemde s ile, eşleştirmede **d_z = fark ortalaması / farkların SD'si** ile hesaplanır; hepsine aynı s demek yanlıştır.
4. **Varsayım `fail`'i sessiz geçme** — bir varsayım `fail` ise sonuç `reference_only: true` olmalı; "hesaplandı ama" diye normal göstermek tasarım ilkesine aykırıdır (bkz. §2.3).
5. **p-değeri gösterimi** — p < 0.001 asla "0,000" diye basılmaz; `p_display = "<0,001"` ve ham `p` 6 hane tutulur. Ayrıca CI her zaman raporda; CI'siz tek başına p yorumu yasaktır.

---

## 7. Referanslar (Gerçek, Doğrulanabilir)

- Montgomery, D.C. & Runger, G.C., *Applied Statistics and Probability for Engineers*, 7th Ed.
- Hogg, R.V., McKean, J.W., Craig, A.T., *Introduction to Mathematical Statistics*, 8th Ed.
- Cohen, J., *Statistical Power Analysis for the Behavioral Sciences*, 2nd Ed. (1988) — etki büyüklüğü eşikleri ve güç
- NIST/SEMATECH e-Handbook of Statistical Methods, §1.3.5 ve §7 — test tanımları, varsayımlar
- Shapiro & Wilk (1965); Ryan & Joiner (1976); D'Agostino & Stephens (1986) *Goodness-of-Technique*; Stephens (1974) — AD p-değeri formülleri
- scipy.stats ve statsmodels resmi dokümantasyonu (sürüm bağımlı davranışlar için)
- Faul et al. (2007), G*Power — güç analizi; Chow, Shao & Wang (2008), *Sample Size Calculations in Clinical Research*

---

## 8. Versiyon Geçmişi

| Sürüm | Tarih | Değişiklik |
|-------|-------|------------|
| 1.0 | 2026-11-28 | İlk taslak — 13 analiz spesifikasyonu + ortak indeks |

# Korelasyon Analizi Spesifikasyonu

**Dosya:** `09-correlation.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz ID:** `basic/09-correlation`  
**Referans:** Montgomery & Runger Ch. 11; NIST e-Handbook §1.3.5.17; Fisher (1921); Cohen (1988) Ch. 3; ISO 22514-2:2017

---

## 1. Amaç

Bu analiz, **iki sürekli değişken arasındaki ilişkinin yönünü, gücünü ve anlamlılığını** ölçer. Kalite mühendisi şu durumlarda kullanır:

- Süreç parametresi ve çıktı kalitesi ilişkisi (örn. sıcaklık vs dayanım)
- İki ölçüm cihazı/operatörü karşılaştırması (method comparison)
- SPC'de değişkenler arası bağımlılık kontrolü (bivariate monitoring öncesi)
- Deneysel tasarımda faktörler arası korelasyon taraması

**Cevapladığı iş sorusu:** "Bu iki değişken doğrusal/monoton ilişkilidir mi? İlişki ne kadar güçlüdür? Güvenilir mi?"

---

## 2. Girdiler

| Parametre | Tip | Zorunlu | Açıklama |
|-----------|-----|---------|----------|
| `x_col` | string | Evet | İlk sürekli değişken |
| `y_col` | string | Evet | İkinci sürekli değişken |
| `method` | string | Hayır | `"pearson"` (varsayılan), `"spearman"`, `"both"` |

**Veri tipi:** `x_col`, `y_col` → `float64`  
**Minimum örneklem:** `n ≥ 3` (df = n−2 ≥ 1) — `CTRL-MIN-N`  
**Eksik veri:** `pairwise` (varsayılan) / `listwise` seçenekli — `CTRL-MISSING`  
**Aykırı değer:** `CTRL-OUTLIER` (Grubbs, her değişken ayrı)

---

## 3. Seçenekler

| Seçenek | Tip | Varsayılan | Açıklama |
|---------|-----|------------|----------|
| `alpha` | float | `0.05` | Anlamlılık düzeyi |
| `alternative` | string | `"two-sided"` | `"two-sided"`, `"less"`, `"greater"` (ρ = 0 karşı) |
| `ci_level` | float | `0.95` | Güven aralığı düzeyi |
| `method` | string | `"both"` | `"pearson"`, `"spearman"`, `"both"` |
| `missing_policy` | string | `"pairwise"` | `"pairwise"`, `"listwise"` |
| `outlier_sensitivity` | bool | `true` | Aykırı değer duyarlılık koşusu raporu |

---

## 4. Varsayımlar ve Kontroller

| ID | Adı | Kontrol Yöntemi | Eşik | Durum | Uyarı Metni (TR) | Çözüm Önerisi (TR) |
|----|-----|-----------------|------|-------|------------------|-------------------|
| `CTRL-MISSING` | Eksik veri | Pairwise/Listwise | `n_dropped > 0` | `warn` | `"{n_dropped} çift eksik veri çıkarıldı."` | `"Eksik veri mekanizmasını inceleyin; listwise deneyin."` |
| `CTRL-MIN-N` | Minimum n | `n ≥ 3` | `n < 3` | `fail` | `"Gözlem sayısı n={n} < 3; korelasyon hesaplanamaz."` | `"En az 3 çift gözlem toplayın."` |
| `CTRL-NORM` | Normallik (Pearson) | `CTRL-NORM` bataryası (x ve y için) | `p ≥ 0.05` → `pass`<br>`0.01 ≤ p < 0.05` → `warn`<br>`p < 0.01` → `fail` | `pass\|warn\|fail` | `"Normallik {durum} (AD p={p:.4f})."` | `"fail: Pearson güvenilmez; **Spearman** kullanın. n≥30 ise CLT etkisiyle Pearson kabul edilebilir ama dikkatli yorumlayın."` |
| `CTRL-OUTLIER` | Aykırı değer | Grubbs (x ve y ayrı) | `G_max > G_krit` | `warn` | `"Değişken {col}: {k} aykırı değer tespit edildi (Grubbs G={G:.3f} > G_krit={Gk:.3f})."` | `"Aykırı değerler **asla atılmaz**. Duyarlılık koşusu (outlier_sensitivity=true) ile etki ölçülür; Spearman tercih edin."` |
| `CTRL-LIN` | Doğrusallık / Monotonluk | `\|r_pearson − rho_spearman\|` | `> 0.10` → `warn` | `warn` | `"Pearson r={r:.3f} ve Spearman ρ={rho:.3f} farkı {diff:.3f} > 0.10; ilişki doğrusal olmayabilir."` | `"Yayılım grafiğini inceleyin; Spearman raporu birincil olsun. Polinomiel/transformasyon düşünün."` |

**Not:** `CTRL-NORM` sadece Pearson için zorunludur; Spearman sıralı veride geçerlidir ve normallik gerektirmez.

---

## 5. Hesap (Formüller)

### 5.1 Pearson r
```
r = Σ(xi − x̄)(yi − ȳ) / √[Σ(xi − x̄)² Σ(yi − ȳ)²]
df = n − 2
t = r × √(df / (1 − r²))          # H0: ρ = 0 test istatistiği
p = 2 × (1 − T_cdf(|t|, df))      # two-sided
```

### 5.2 Spearman ρ
```
rg = rank(x), sg = rank(y)        # ortalama rank (tie düzeltmeli)
ρ = 1 − 6 Σ(rg_i − sg_i)² / [n(n² − 1)]    # tie yoksa
# Tie varsa: Pearson(rg, sg) formülü kullanılır
t = ρ × √(df / (1 − ρ²))          # yaklaşık; n ≥ 10 için yeterli
p = 2 × (1 − T_cdf(|t|, df))
```

### 5.3 Fisher z Güven Aralığı (Pearson r için)
```
z = 0.5 × ln((1+r)/(1−r))         # Fisher z transform
se_z = 1 / √(n − 3)
z_low = z − z_{α/2} × se_z
z_high = z + z_{α/2} × se_z
r_low = (e^{2z_low} − 1) / (e^{2z_low} + 1)
r_high = (e^{2z_high} − 1) / (e^{2z_high} + 1)
```

### 5.4 Etki Büyüklüğü
- **Pearson:** `r` (veya `r²` — varyans açıklama oranı)
- **Spearman:** `ρ`
- Cohen eşikleri: `|r| < 0.1` küç., `0.1–0.3` küçük, `0.3–0.5` orta, `> 0.5` büyük

### 5.5 Aykırı Değer Duyarlılık Koşusu (outlier_sensitivity=true)
```
r_full = Pearson(x, y)            # tüm veri
r_trim = Pearson(x_clean, y_clean) # aykırı değerler hariç (Grubbs ile)
sensitivity = |r_full − r_trim|
# Raporlanır: sensitivity, hangi gözlemlerin çıkarıldığı
```

---

## 6. Çıktı Şeması

```json
{
  "analysis_id": "basic/09-correlation",
  "inputs": { "x_col": "temp", "y_col": "strength", "method": "both" },
  "options": { "alpha": 0.05, "alternative": "two-sided", "ci_level": 0.95, "missing_policy": "pairwise" },
  "data_summary": { "n_raw": 50, "n_used": 48, "n_dropped": 2, "drop_reason": "missing" },
  "assumptions": [
    { "id": "CTRL-MISSING", "status": "warn", "evidence": { "n_dropped": 2 }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-MIN-N", "status": "pass", "evidence": { "n": 48 }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-NORM", "status": "pass", "evidence": { "statistic": 0.42, "p": 0.31, "n": 48 }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-OUTLIER", "status": "warn", "evidence": { "outliers_x": 1, "outliers_y": 0, "G_max": 2.8, "G_krit": 2.7 }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-LIN", "status": "warn", "evidence": { "r_pearson": 0.62, "rho_spearman": 0.48, "diff": 0.14 }, "message_tr": "...", "solution_tr": "..." }
  ],
  "trust_card": "warn",
  "reference_only": false,
  "results": {
    "pearson": {
      "statistic": 4.82, "p": 0.000021, "p_display": "<0,001", "df": 46,
      "effect_size": 0.62, "effect_size_label": "orta",
      "ci_low": 0.38, "ci_high": 0.79, "ci_level": 0.95,
      "r_squared": 0.384
    },
    "spearman": {
      "statistic": 3.51, "p": 0.001, "p_display": "0,001", "df": 46,
      "effect_size": 0.48, "effect_size_label": "orta",
      "ci_low": 0.21, "ci_high": 0.69, "ci_level": 0.95
    },
    "sensitivity": { "r_full": 0.62, "r_trim": 0.55, "diff": 0.07, "outliers_removed": 2 }
  },
  "tables": [
    { "id": "correlation_matrix", "columns": [{ "name": "", "decimals": 3 }, { "name": "temp", "decimals": 3 }, { "name": "strength", "decimals": 3 }], "rows": [["temp", 1.000, 0.620], ["strength", 0.620, 1.000]] }
  ],
  "warnings": ["Aykırı değer duyarlılığı: r 0.07 değişti; Spearman birincil rapor olmalı."],
  "interpretation": { "template_id": "T09-SIG-WARN", "text_tr": "Temp ve strength arasında orta düzeyde pozitif korelasyon var (Pearson r=0,62, p<0,001). Ancak Pearson–Spearman farkı 0,14 > 0,10 ve 2 aykırı değer r'yi 0,07 kaydırıyor. İlişki doğrusal olmayabilir; yayılım grafiğini inceleyin. Spearman ρ=0,48 birincil rapor olarak önerilir." }
}
```

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| `n < 3` | Hata döner (`error`), hesaplama yapılmaz |
| Tüm x veya y sabit | `r = NaN`, `p = NaN`, uyarı: "Değişken varyanssız; korelasyon tanımsız" |
| `method="pearson"` + `CTRL-NORM=fail` | Sonuç `reference_only: true`, güven kartı `risk`, Spearman önerilir |
| Tie oranı > 50% (Spearman) | Uyarı: "Yüksek tie oranı; ρ güvenilirliği düşük" |
| `outlier_sensitivity=true` ama outlier yok | `sensitivity.diff = 0`, normal rapor |
| `alternative="less"` / `"greater"` | Tek yönlü p ve CI (tek taraflı Fisher z) |

---

## 8. Yorum Şablonu (Türkçe, Koşullu)

| Template ID | Koşul | Metin (TR) |
|-------------|-------|------------|
| `T09-SIG-PASS` | p < α, tüm varsayımlar pass | `"{x} ve {y} arasında {label} pozitif/negatif korelasyon var ({method} r={r:.2f}, p={p_display}, %{(ci_level×100):.0f} GA [{ci_low:.2f}, {ci_high:.2f}]). Etki büyüklüğü: r²={r2:.2f} (varyansın %{r2×100:.0f}ı açıklanıyor)."` |
| `T09-SIG-WARN` | p < α, en az bir warn | `"{x} ve {y} arasında {label} korelasyon var ({method} r={r:.2f}, p={p_display}). **Dikkat:** {warn_detay}. Yayılım grafiğini inceleyin; {alternatif_method} raporu birincil olmalı."` |
| `T09-SIG-RISK` | p < α, en az bir fail | `"{x} ve {y} korelasyonu **yalnızca referans** (risk). Neden: {fail_detay}. Sonuç güvenilir değil; {alternatif_method} veya nonparametrik yöntem kullanın."` |
| `T09-NS` | p ≥ α | `"{x} ve {y} arasında istatistiksel olarak anlamlı korelasyon yok (p={p_display} ≥ α={alpha}). Güven aralığı [{ci_low:.2f}, {ci_high:.2f}] sıfırı kapsıyor. Pratik anlamlılık için etki büyüklüğü ve GA genişliğini değerlendirin."` |

---

## 9. Referans

- Fisher, R.A. (1921). "On the probable error of a coefficient of correlation deduced from a small sample." *Metron* 1: 3–32.
- Cohen, J. (1988). *Statistical Power Analysis for the Behavioral Sciences*, 2nd Ed. Ch. 3.
- Montgomery, D.C. & Runger, G.C. (2018). *Applied Statistics and Probability for Engineers*, 7th Ed. Ch. 11.
- NIST/SEMATECH e-Handbook, §1.3.5.17 — Correlation coefficient.
- ISO 22514-2:2017 — Statistical methods for process performance — Part 2: Correlation.

---

## Geliştirici Notları

**Python Fonksiyon İmzası:**
```python
def correlation(
    x: np.ndarray, y: np.ndarray,
    method: Literal["pearson", "spearman", "both"] = "both",
    alpha: float = 0.05,
    alternative: Literal["two-sided", "less", "greater"] = "two-sided",
    ci_level: float = 0.95,
    missing_policy: Literal["pairwise", "listwise"] = "pairwise",
    outlier_sensitivity: bool = True
) -> dict:
    ...
```

**Eşlik Testi Toleransı (pytest):**
```python
# SciPy / statsmodels referans değerleri (n=30, seed=42)
assert abs(r_pearson - scipy.stats.pearsonr(x, y).statistic) < 1e-10
assert abs(p_pearson - scipy.stats.pearsonr(x, y).pvalue) < 1e-10
assert abs(rho_spearman - scipy.stats.spearmanr(x, y).statistic) < 1e-10
# Fisher z CI: R psych::corr.test veya manual hesapla ile 1e-6 tolerans
# Sensitivity: manuel outlier çıkarıp r farkı ile 1e-6 tolerans
```

**Kritik Uygulama Detayları:**
- Fisher z CI: `scipy.stats.norm.ppf` kullan; `n ≤ 3` koruma
- Spearman tie düzeltmesi: `scipy.stats.spearmanr` zaten ortalama rank kullanır; doğrula
- `outlier_sensitivity`: Grubbs `scipy.stats.outlier_grubbs` (tek taraf) veya manual; her değişken ayrı
- `CTRL-LIN` farkı: `abs(r_pearson - rho_spearman)` hesapla; her iki yöntem hesaplanmışsa
- JSON float: `round(val, 6)`; `p_display`: `p < 0.001` → `"<0,001"` else f`"{p:.3f}".replace(".", ",")`
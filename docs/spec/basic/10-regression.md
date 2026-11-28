# Doğrusal Regresyon Analizi Spesifikasyonu

**Dosya:** `10-regression.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz ID:** `basic/10-regression`  
**Referans:** Montgomery & Runger Ch. 11–12; NIST e-Handbook §1.3.5.18, §4.2; Weisberg (2014) *Applied Linear Regression*; Fox & Weisberg (2019) *An R Companion to Applied Regression*; ISO 22514-2:2017

---

## 1. Amaç

Bu analiz, **bir yanıt değişkenini (Y) bir veya birden fazla açıklayıcı değişkenle (X) doğrusal ilişkilendirir**. Kalite mühendisi şu durumlarda kullanır:

- Süreç parametrelerinden çıktı kalitesi tahmini (örn. sıcaklık, basınç, süre → dayanım)
- DoE analizi: ana etkiler ve etkileşimlerin nicel modeli
- Kalibrasyon eğrisi (standart vs ölçüm)
- Kapasite planlaması: talep tahmini
- Kök neden analizi: hangi X'ler Y'yi etkiliyor

**Cevapladığı iş sorusu:** "Hangi değişkenler etkili? Model ne kadar güvenilir? Tahmin ne kadar hassas?"

---

## 2. Girdiler

| Parametre | Tip | Zorunlu | Açıklama |
|-----------|-----|---------|----------|
| `y_col` | string | Evet | Yanıt değişkeni (sürekli) |
| `x_cols` | array[string] | Evet | Açıklayıcı değişkenler (sürekli/kategori) |
| `add_intercept` | bool | Hayır | `true` (varsayılan) — sabit terim eklenir |

**Veri tipi:** `y_col` → `float64`, `x_cols` → `float64` / `category`  
**Minimum örneklem:** `n ≥ p + 2` (p = katsayı sayısı, intercept dahil) — `CTRL-MIN-N`  
**Eksik veri:** `CTRL-MISSING` (listwise)  
**Aykırı değer:** `CTRL-OUTLIER` (Y ve her X için Grubbs)  
**Kategori X:** Dummy kodlama (drop first) otomatik; referans seviyesi raporlanır

---

## 3. Seçenekler

| Seçenek | Tip | Varsayılan | Açıklama |
|---------|-----|------------|----------|
| `alpha` | float | `0.05` | Anlamlılık düzeyi |
| `ci_level` | float | `0.95` | Katsayı CI düzeyi |
| `robust_se` | string | `"hc3"` | `"none"`, `"hc0"`, `"hc1"`, `"hc2"`, `"hc3"` (varsayılan HC3) |
| `center_x` | bool | `false` | X'leri merkeze al (VIF azaltır, yorum değişir) |
| `standardize` | bool | `false` | Beta katsayıları (standardize) raporla |

---

## 4. Varsayımlar ve Kontroller

| ID | Adı | Kontrol Yöntemi | Eşik | Durum | Uyarı Metni (TR) | Çözüm Önerisi (TR) |
|----|-----|-----------------|------|-------|------------------|-------------------|
| `CTRL-MISSING` | Eksik veri | Listwise | `n_dropped > 0` | `warn` | `"{n_dropped} satır eksik veri çıkarıldı."` | `"Eksik veri mekanizmasını inceleyin."` |
| `CTRL-MIN-N` | Minimum n | `n ≥ p + 2` | `n < p + 2` | `fail` | `"Gözlem n={n}, parametre p={p}; n ≥ p+2 gerekli."` | `"Daha fazla veri toplayın veya değişken sayısını azaltın."` |
| `CTRL-NORM` | Normallik (kalıntı) | `CTRL-NORM` bataryası (kalıntılar) | `p ≥ 0.05` → `pass`<br>`0.01 ≤ p < 0.05` → `warn`<br>`p < 0.01` → `fail` | `pass\|warn\|fail` | `"Kalıntılar normallik {durum} (AD p={p:.4f})."` | `"fail: n≥30 ise CLT; değilse bootstrap CI veya dönüşüm (log, Box-Cox) deneyin."` |
| `CTRL-OUTLIER` | Aykırı değer (Y, X) | Grubbs (her değişken) | `G_max > G_krit` | `warn` | `"{col}: {k} aykırı değer (Grubbs G={G:.3f})."` | `"Aykırı değerler **asla atılmaz**. Cook mesafesi ve etkili gözlemlerle etkisini ölçün."` |
| `CTRL-LIN` | Doğrusallık | RESET test (y hatalı kareleri) | `p < 0.05` → `warn` | `warn` | `"RESET p={p:.4f} < 0.05; doğrusal model yetersiz."` | `"Polinom terim, etkileşim veya dönüşüm (log, sqrt) ekleyin. Residual vs fitted eğilimini görselleştirin."` |
| `CTRL-HOMO` | Homojen varyans | Breusch-Pagan LM | `p ≥ 0.05` → `pass`<br>`p < 0.05` + HC3 → `warn`<br>`p < 0.05` + klasik SE → `fail` | `pass`\|`warn`\|`fail` | `pass: "Homojen varyans varsayımı sağlandı (Breusch-Pagan p={p:.4f})."`<br>`warn: "Değişen varyans tespit edildi (Breusch-Pagan p={p:.4f}). HC3 robust standart hatalar kullanıldığı için katsayı yorumları geçerlidir."`<br>`fail: "Değişen varyans tespit edildi (Breusch-Pagan p={p:.4f}) ve klasik standart hatalar kullanılıyor. HC3 (robust SE) seçeneğini açın."` | `pass: "—"`<br>`warn: "Model güvenilir; yorumlarda heteroskedastisite notu ekleyin."`<br>`fail: "robust_se='hc3' yapın veya WLS/dönüşüm uygulayın."` |
| `CTRL-DW` | Otokorelasyon | Durbin-Watson | `1.5 ≤ DW ≤ 2.5` → `pass`<br>dışında → `warn`<br>`DW < 1.0` veya `> 3.0` → `fail` | `pass\|warn\|fail` | `"DW={DW:.3f}; otokorelasyon {durum}."` | `"fail: Zaman serisi modeli (ARIMA) veya HAC SE (Newey-West) kullanın. Veri sıralı değilse DW yorumlanmaz."` |
| `CTRL-INFL` | Etki / Çoklu doğrusallık | Cook D, Kaldıraç, VIF | Cook `D_i > 4/n` → `warn`<br>`D_i > 1` → `fail`<br>Kaldıraç `h_i > 2p/n` → `warn`<br>VIF `> 10` → `fail`<br>VIF `5–10` → `warn` | `pass\|warn\|fail` | `"Gözlem {i}: Cook D={D:.3f} (4/n={4/n:.3f}), Kaldıraç={h:.3f} (2p/n={2p/n:.3f}). VIF: {max_vif:.1f}."` | `"fail: Etkili gözlem modeli yönetiyor; veri toplama hatası kontrol edin, robust regresyon (Huber, MM) deneyin. VIF fail: Değişken çıkarın, PCA veya Ridge kullanın."` |

---

## 5. Hesap (Formüller)

### 5.1 OLS Tahmini
```
Y = Xβ + ε,  ε ~ N(0, σ²I)
β̂ = (X'X)⁻¹X'Y
Ŷ = Xβ̂
e = Y − Ŷ                       # kalıntılar
p = X cols + intercept          # parametre sayısı
df_resid = n − p
```

### 5.2 Standart Hatalar ve CI
```
# Klasik (homoskedastik)
σ̂² = e'e / df_resid
Var(β̂) = σ̂² (X'X)⁻¹
se(β̂_j) = √Var(β̂_j)
CI: β̂_j ± t_{α/2, df_resid} × se(β̂_j)

# Robust (HC3 — varsayılan)
h_i = X_i (X'X)⁻¹ X_i'          # hat diagonalleri
Var_HC3(β̂) = (X'X)⁻¹ [Σ (e_i² / (1−h_i)²) X_i' X_i] (X'X)⁻¹
```

### 5.3 Model Uyumu
```
R² = 1 − e'e / Σ(y_i − ȳ)²
R²_adj = 1 − (1−R²) × (n−1) / (n−p)
F = (R² / (p−1)) / ((1−R²) / (n−p))
p_F = 1 − F_cdf(F, p−1, n−p)
```

### 5.4 Katsayı Testleri
```
t_j = β̂_j / se(β̂_j)
p_j = 2 × (1 − T_cdf(|t_j|, df_resid))
```

### 5.5 Tanı Ölçüleri
```
# VIF (her X_j için)
R²_j = X_j regressed on other X's
VIF_j = 1 / (1 − R²_j)

# Kaldıraç (hat diagonali)
h_i = X_i (X'X)⁻¹ X_i'

# Cook mesafesi
D_i = (e_i² / (p σ̂²)) × (h_i / (1 − h_i)²)

# DFFITS (alternatif)
DFFITS_i = e_i / (σ̂ √(1−h_i)) × √(h_i / (1−h_i))
```

### 5.6 Varsayım Testleri
```
# RESET (Ramsey) — y², y³ eklenerek F testi
# Breusch-Pagan: e² regressed on X; LM = n × R²_aux ~ χ²_{p−1}
# Durbin-Watson: DW = Σ(e_i − e_{i−1})² / Σ e_i²
```

### 5.7 Etki Büyüklüğü
- **R²:** Modelin açıkladığı varyans oranı
- **R²_adj:** Parametre sayısı cezalı
- **f² (Cohen):** `R² / (1 − R²)` — `0.02` küçük, `0.15` orta, `0.35` büyük

---

## 6. Çıktı Şeması

```json
{
  "analysis_id": "basic/10-regression",
  "inputs": { "y_col": "strength", "x_cols": ["temp", "pressure", "time"], "add_intercept": true },
  "options": { "alpha": 0.05, "ci_level": 0.95, "robust_se": "hc3", "center_x": false },
  "data_summary": { "n_raw": 100, "n_used": 95, "n_dropped": 5, "drop_reason": "missing" },
  "assumptions": [
    { "id": "CTRL-MISSING", "status": "warn", "evidence": { "n_dropped": 5 }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-MIN-N", "status": "pass", "evidence": { "n": 95, "p": 4 }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-NORM", "status": "warn", "evidence": { "statistic": 0.82, "p": 0.03, "n": 95 }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-OUTLIER", "status": "warn", "evidence": { "outliers_y": 2, "outliers_x": {"temp": 1} }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-LIN", "status": "warn", "evidence": { "reset_p": 0.02 }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-HOMO", "status": "warn", "evidence": { "bp_statistic": 12.4, "bp_p": 0.006, "df": 3 }, "message_tr": "Değişen varyans tespit edildi (Breusch-Pagan p=0.0060). HC3 robust standart hatalar kullanıldığı için katsayı yorumları geçerlidir.", "solution_tr": "Model güvenilir; yorumlarda heteroskedastisite notu ekleyin." },
    { "id": "CTRL-DW", "status": "pass", "evidence": { "dw": 1.92 }, "message_tr": "...", "solution_tr": "..." },
    { "id": "CTRL-INFL", "status": "warn", "evidence": { "cook_max": 0.18, "cook_thresh_4n": 0.042, "leverage_max": 0.25, "lev_thresh_2pn": 0.084, "vif_max": 8.2 }, "message_tr": "...", "solution_tr": "..." }
  ],
  "trust_card": "risk",
  "reference_only": false,
  "results": {
    "model": {
      "n": 95, "p": 4, "df_resid": 91,
      "r_squared": 0.672, "r_squared_adj": 0.661,
      "f_statistic": 62.4, "f_p": 1.2e-22, "f_p_display": "<0,001"
    },
    "coefficients": [
      { "name": "intercept", "estimate": 12.5, "se": 2.1, "t": 5.95, "p": 1.3e-8, "p_display": "<0,001", "ci_low": 8.3, "ci_high": 16.7, "vif": null },
      { "name": "temp", "estimate": 0.42, "se": 0.08, "t": 5.25, "p": 3.1e-7, "p_display": "<0,001", "ci_low": 0.26, "ci_high": 0.58, "vif": 3.1 },
      { "name": "pressure", "estimate": -0.15, "se": 0.06, "t": -2.5, "p": 0.014, "p_display": "0,014", "ci_low": -0.27, "ci_high": -0.03, "vif": 8.2 },
      { "name": "time", "estimate": 0.08, "se": 0.04, "t": 2.0, "p": 0.048, "p_display": "0,048", "ci_low": 0.00, "ci_high": 0.16, "vif": 2.4 }
    ],
    "diagnostics": {
      "cooks_distance": { "max": 0.18, "threshold_4n": 0.042, "n_exceed_4n": 3, "n_exceed_1": 0 },
      "leverage": { "max": 0.25, "threshold_2pn": 0.084, "n_exceed": 5 },
      "vif": { "max": 8.2, "names": ["temp", "pressure", "time"], "values": [3.1, 8.2, 2.4] },
      "reset_p": 0.02,
      "bp_statistic": 12.4, "bp_p": 0.006, "bp_df": 3,
      "dw": 1.92
    }
  },
  "tables": [
    { "id": "anova", "columns": [{ "name": "Source", "decimals": 0 }, { "name": "DF", "decimals": 0 }, { "name": "SS", "decimals": 2 }, { "name": "MS", "decimals": 2 }, { "name": "F", "decimals": 2 }, { "name": "p", "decimals": 4 }], "rows": [["Model", 3, 452.1, 150.7, 62.4, 0.0000], ["Residual", 91, 220.3, 2.42, "", ""], ["Total", 94, 672.4, "", "", ""]] }
  ],
  "warnings": ["Heteroskedastisite (BP p=0,006): robust SE (HC3) kullanıldı. RESET p=0,02: doğrusallık şüpheli. VIF=8.2 (pressure): çoklu doğrusallık riski. 3 gözlem Cook D > 4/n."],
  "interpretation": { "template_id": "T10-SIG-WARN-RISK", "text_tr": "Model anlamlı (F=62,4, p<0,001) ve varyansın %67'sini açıklıyor (R²_adj=0,66). **Ancak:** Heteroskedastisite var (BP p=0,006) — katsayı CI'ları ve p'ler HC3 robust SE ile verildi. Doğrusallık şüpheli (RESET p=0,02) — residual vs fitted grafiğini inceleyin, polinom/etkileşim ekleyin. Pressure VIF=8.2 — çoklu doğrusallık riski; değişken seçimi veya Ridge düşünün. 3 gözlem Cook D > 4/n — etkili gözlemleri inceleyin." }
}
```

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| `n < p + 2` | Hata (`error`); hesaplama yapılmaz |
| X matrisi singular (tam çoklu doğrusallık) | Hata (`error`); "X matrisi singular; VIF sonsuz, değişken çıkarın" |
| Tek X (basit regresyon) | `p = 2`; VIF raporlanmaz; `CTRL-INFL` sadece Cook/DW geçerli |
| Tüm X kategorik (ANOVA equivalent) | Dummy kodlama; referans seviyesi raporlanır; `CTRL-EQ-VAR` yerine `CTRL-HOMO` |
| `robust_se="none"` + `CTRL-HOMO=fail` | Uyarı: "Klasik SE güvenilmez; robust_se değiştirin" |
| Zaman sıralı değilse `CTRL-DW` | `status: "pass"`, `message_tr: "Veri zaman sıralı değil; DW yorumlanmaz"` |
| `standardize=true` | Beta katsayıları + `se` de standardize; VIF değişmez |

---

## 8. Yorum Şablonu (Türkçe, Koşullu)

| Template ID | Koşul | Metin (TR) |
|-------------|-------|------------|
| `T10-SIG-PASS` | p_F < α, tüm varsayımlar pass | `"Model anlamlı (F={F:.1f}, p={p_display}), R²_adj={r2_adj:.2f}. Tüm varsayımlar sağlanıyor. {sig_coef_count}/{p-1} katsayı anlamlı. Tahmin GA: ŷ ± {margin:.2f}."` |
| `T10-SIG-WARN` | p_F < α, warn var, fail yok | `"Model anlamlı (F={F:.1f}, p={p_display}), R²_adj={r2_adj:.2f}. **Dikkat:** {warn_list}. Robust SE kullanıldı. Tahminlerde dikkatli olun."` |
| `T10-SIG-RISK` | p_F < α, en az bir fail | `"Model anlamlı (F={F:.1f}, p={p_display}) **ancak riskli**. {fail_list}. Sonuçlar **yalnızca referans**; model düzeltmesi şart: {solution_list}."` |
| `T10-NS` | p_F ≥ α | `"Model anlamlı değil (F={F:.1f}, p={p_display} ≥ α={alpha}). R²_adj={r2_adj:.2f}. Hiçbir X etkili bulunamadı. Daha büyük örneklem veya farklı değişkenler deneyin."` |

---

## 9. Referans

- Montgomery, D.C. & Runger, G.C. (2018). *Applied Statistics and Probability for Engineers*, 7th Ed. Ch. 11–12.
- Weisberg, S. (2014). *Applied Linear Regression*, 4th Ed.
- Fox, J. & Weisberg, S. (2019). *An R Companion to Applied Regression*, 3rd Ed.
- NIST/SEMATECH e-Handbook, §1.3.5.18 — Linear regression, §4.2 — Diagnostics.
- White, H. (1980). "A heteroskedasticity-consistent covariance matrix estimator." *Econometrica* 48: 817–838.
- Davidson, R. & MacKinnon, J.G. (1993). *Estimation and Inference in Econometrics*. Ch. 5 (HC3).
- ISO 22514-2:2017 — Linear regression for process performance.

---

## Geliştirici Notları

**Python Fonksiyon İmzası:**
```python
def linear_regression(
    y: np.ndarray, X: np.ndarray, feature_names: list[str],
    add_intercept: bool = True,
    alpha: float = 0.05,
    ci_level: float = 0.95,
    robust_se: Literal["none", "hc0", "hc1", "hc2", "hc3"] = "hc3",
    center_x: bool = False,
    standardize: bool = False
) -> dict:
    ...
```

**Eşlik Testi Toleransı (pytest):**
```python
# statsmodels OLS referans (n=50, p=4, seed=42)
import statsmodels.api as sm
model = sm.OLS(y, sm.add_constant(X)).fit()
assert_allclose(beta, model.params, rtol=1e-10)
assert_allclose(se_classic, model.bse, rtol=1e-10)
# HC3: model.get_robustcov_results(cov_type="HC3").bse
assert_allclose(se_hc3, model_hc3.bse, rtol=1e-8)
# R², R²_adj, F, p_F
assert_allclose(r2, model.rsquared, rtol=1e-10)
assert_allclose(f_stat, model.fvalue, rtol=1e-10)
# VIF: statsmodels.stats.outliers_influence.variance_inflation_factor
# Cook: model.get_influence().cooks_distance[0]
# RESET: statsmodels.stats.diagnostic.linear_reset
# BP: statsmodels.stats.diagnostic.het_breuschpagan
# DW: statsmodels.stats.stattools.durbin_watson
# Tolerans: 1e-8 (SE), 1e-10 (katsayılar), 1e-6 (test istatistikleri)
```

**Kritik Uygulama Detayları:**
- **Robust SE (HC3) varsayılan** — `CTRL-HOMO` fail olmasa bile; kullanıcı `none` seçerse uyar
- **VIF** hesaplanırken intercept hariç; `center_x=True` VIF azaltır ama yorum değişir
- **Cook D** formülü: `e_i² / (p * MSE) * h_i / (1-h_i)²`; `p` intercept dahil
- **Kaldıraç eşiği:** `2p/n` (intercept dahil p); `h_i` hat matrisi diagonali
- **RESET test:** `y_hat^2`, `y_hat^3` ekle → F testi; `statsmodels.stats.diagnostic.linear_reset(power=3)`
- **JSON float:** `round(val, 6)`; `p_display` kuralı; `effect_size` = `r_squared` veya `f2`
- **Kategori X:** `pandas.get_dummies(drop_first=True)`; referans seviyesi `tables`'a ekle
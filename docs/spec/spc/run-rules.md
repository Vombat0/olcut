# Nelson / Western Electric Koşu Kuralları (Run Rules) Spesifikasyonu

**Dosya:** `run-rules.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Referans:** Nelson, L.S. (1984) "The Shewhart Control Chart — Tests for Special Causes", JQT; Western Electric Handbook (1956); Montgomery Ch. 5; AIAG SPC 2nd Ed. Section 3; ISO 7870-1

---

## 1. Genel Prensipler

| Kavram | Tanım |
|--------|-------|
| **Pencere (Window)** | Kuralın değerlendirildiği ardışık nokta sayısı. Kayan pencere (sliding window) ile her nokta için kontrol edilir. |
| **İhlal (Violation)** | Pencere içinde kural koşulu sağlandığında, pencerenin **son noktası** (en güncel gözlem) ihlal olarak işaretlenir. |
| **Önem Derecesi** | `critical` = Süreç kararsızlığına kesin kanıt (Kural 1, 2, 3, 4). `warning` = Eğilim/öteleme sinyali (Kural 5, 6, 7, 8). |
| **Kart Tipi Uygulanabilirliği** | Her kural her kart tipinde anlamlı olmayabilir. Aşağıda belirtilir. |
| **Görsel İşaretleme** | UI'da: ihlal noktası kırmızı (critical) / turuncu (warning) daire, kural numarası etiketi, tooltip'te Türkçe açıklama. |

**Çıktı şeması (her ihlal için):**
```json
{
  "rule": 1,
  "index": 15,
  "window_start": 15,
  "window_end": 15,
  "message_tr": "Nokta 15: Tek nokta kontrol limitleri dışında (UCL üstünde).",
  "severity": "critical",
  "chart_types": ["IMR", "XBAR_R", "XBAR_S", "P", "NP", "C", "U"]
}
```

---

## 2. 8 Kural — Kesin Tanımlar

### Kural 1 — Tek Nokta 3-Sigma Dışında (Western Electric Test 1 / Nelson Rule 1)
| Özellik | Değer |
|---------|-------|
| **Tanım** | Herhangi bir nokta UCL üstünde veya LCL altında. |
| **Pencere** | 1 (tek nokta) |
| **İhlal Koşulu** | xᵢ > UCL **VEYA** xᵢ < LCL |
| **Görsel** | 🔴 Kırmızı daire, "K1" etiketi |
| **Türkçe Uyarı** | "Nokta {i}: Tek nokta kontrol limitleri dışında ({UCL/LCL} tarafında)." |
| **Önem** | `critical` |
| **Uygulanabilir Kartlar** | **TÜMÜ**: IMR (I kartı), XBAR_R (X̄ kartı), XBAR_S (X̄ kartı), P, NP, C, U, R, S, MR |
| **Not** | MR/S/R kartlarında da aynı mantık: tek nokta o kartın UCL/LCL dışında. |

---

### Kural 2 — 9 Ardışık Nokta Aynı Tarafta (Western Electric Test 2 / Nelson Rule 2)
| Özellik | Değer |
|---------|-------|
| **Tanım** | 9 ardışık nokta merkez çizgisinin (CL) **aynı tarafında** (hepsi > CL veya hepsi < CL). |
| **Pencere** | 9 |
| **İhlal Koşulu** | ∀j ∈ [i-8, i]: xⱼ > CL **VEYA** ∀j ∈ [i-8, i]: xⱼ < CL |
| **Görsel** | 🔴 Kırmızı daire (9. nokta), "K2" etiketi, 9 nokta arası çizgi |
| **Türkçe Uyarı** | "Nokta {i}: Son 9 nokta merkez çizgisinin aynı tarafında — süreç merkezi kayması." |
| **Önem** | `critical` |
| **Uygulanabilir Kartlar** | IMR (I), XBAR_R (X̄), XBAR_S (X̄), P, NP, C, U |
| **Uygulanamaz** | R, S, MR kartları (bu kartlarda CL = R̄/S̄/MR̄, "aynı taraf" yorumu farklıdır — V1'de **uygulanmaz**). |
| **Not** | Western Electric orijinalde 8 nokta, Nelson 9 nokta. **Biz 9 nokta (Nelson) kullanırız.** |

---

### Kural 3 — 6 Ardışık Artan/Azalan (Western Electric Test 3 / Nelson Rule 3)
| Özellik | Değer |
|---------|-------|
| **Tanım** | 6 ardışık nokta sürekli artan **VEYA** sürekli azalan. |
| **Pencere** | 6 |
| **İhlal Koşulu** | (xᵢ₋₅ < xᵢ₋₄ < ... < xᵢ) **VEYA** (xᵢ₋₅ > xᵢ₋₄ > ... > xᵢ) |
| **Görsel** | 🔴 Kırmızı daire (6. nokta), "K3" etiketi, trend oku |
| **Türkçe Uyarı** | "Nokta {i}: Son 6 nokta sürekli {artan/azalan} — sistematik trend." |
| **Önem** | `critical` |
| **Uygulanabilir Kartlar** | IMR (I), XBAR_R (X̄), XBAR_S (X̄), P, NP, C, U |
| **Uygulanamaz** | R, S, MR kartları (V1'de **uygulanmaz** — varyans kartlarında trend yorumu farklı). |
| **Not** | Eşitlik (xⱼ = xⱼ₊₁) trend'i bozar. Sıfır varyans veride (tüm noktalar eşit) Kural 3 ihlali **yoktur**. |

---

### Kural 4 — 14 Ardışık Nokta CL Etrafında Alternatif (Western Electric Test 4 / Nelson Rule 4)
| Özellik | Değer |
|---------|-------|
| **Tanım** | 14 ardışık nokta merkez çizgisinin (CL) etrafında **sürekli alternatif** olarak (yukarı-aşağı-yukarı...). |
| **Pencere** | 14 |
| **İhlal Koşulu** | sign(xⱼ - CL) ≠ sign(xⱼ₊₁ - CL) için ∀j ∈ [i-13, i-1] |
| **Görsel** | 🔴 Kırmızı daire (14. nokta), "K4" etiketi, zigzag çizgi |
| **Türkçe Uyarı** | "Nokta {i}: Son 14 nokta merkez çizgisi etrafında alternatif — aşırı kontrol / karışık süreçler." |
| **Önem** | `critical` |
| **Uygulanabilir Kartlar** | IMR (I), XBAR_R (X̄), XBAR_S (X̄), P, NP, C, U |
| **Uygulanamaz** | R, S, MR kartları. |
| **Not** | Nokta CL'ye tam eşitse (xⱼ = CL) alternans bozulur — pencere sıfırlanır. |

---

### Kural 5 — 3 Ardışık Noktanın 2'si 2-Sigma Dışında (Aynı Taraf) (Nelson Rule 5 / WE Test 5)
| Özellik | Değer |
|---------|-------|
| **Tanım** | Son 3 ardışık noktadan **en az 2'si**, CL'den **aynı yönde** 2-sigma limiti (UCL-2σ veya LCL+2σ) dışında. |
| **Pencere** | 3 |
| **İhlal Koşulu** | (xⱼ > UCL - 2σ_w) sayısı ≥ 2 **VEYA** (xⱼ < LCL + 2σ_w) sayısı ≥ 2, j ∈ [i-2, i] |
| **2-Sigma Limitleri** | Üst: CL + 2×σ_within = UCL - (UCL-CL)/3 = (2×UCL + CL)/3<br>Alt: CL - 2×σ_within = LCL + (CL-LCL)/3 = (2×LCL + CL)/3 |
| **Görsel** | 🟠 Turuncu daire (3. nokta), "K5" etiketi |
| **Türkçe Uyarı** | "Nokta {i}: Son 3 noktadan 2'si 2-sigma sınırı dışında ({üst/alt} taraf) — erken kayma sinyali." |
| **Önem** | `warning` |
| **Uygulanabilir Kartlar** | IMR (I), XBAR_R (X̄), XBAR_S (X̄), P, NP, C, U |
| **Uygulanamaz** | R, S, MR kartları. |
| **Not** | σ_within = (UCL - CL) / 3. P/NP/C/U kartlarında sigma = √[p̄(1-p̄)/n] vb. formülünden hesaplanır. |

---

### Kural 6 — 5 Ardışık Noktanın 4'ü 1-Sigma Dışında (Aynı Taraf) (Nelson Rule 6)
| Özellik | Değer |
|---------|-------|
| **Tanım** | Son 5 ardışık noktadan **en az 4'ü**, CL'den **aynı yönde** 1-sigma limiti dışında. |
| **Pencere** | 5 |
| **İhlal Koşulu** | (xⱼ > CL + σ_w) sayısı ≥ 4 **VEYA** (xⱼ < CL - σ_w) sayısı ≥ 4, j ∈ [i-4, i] |
| **1-Sigma Limitleri** | Üst: CL + σ_within = (UCL + 2×CL)/3<br>Alt: CL - σ_within = (LCL + 2×CL)/3 |
| **Görsel** | 🟠 Turuncu daire (5. nokta), "K6" etiketi |
| **Türkçe Uyarı** | "Nokta {i}: Son 5 noktadan 4'ü 1-sigma sınırı dışında ({üst/alt} taraf) — hafif kayma trendi." |
| **Önem** | `warning` |
| **Uygulanabilir Kartlar** | IMR (I), XBAR_R (X̄), XBAR_S (X̄), P, NP, C, U |
| **Uygulanamaz** | R, S, MR kartları. |

---

### Kural 7 — 15 Ardışık Nokta 1-Sigma Bandı İçinde (Nelson Rule 7)
| Özellik | Değer |
|---------|-------|
| **Tanım** | 15 ardışık nokta **hepsi** 1-sigma bandı içinde (CL ± σ_within). |
| **Pencere** | 15 |
| **İhlal Koşulu** | ∀j ∈ [i-14, i]: |xⱼ - CL| ≤ σ_within |
| **Görsel** | 🟠 Turuncu daire (15. nokta), "K7" etiketi, band vurgusu |
| **Türkçe Uyarı** | "Nokta {i}: Son 15 nokta 1-sigma bandı içinde — stratifikasyon / örnekleme sorunu / aşırı kontrol." |
| **Önem** | `warning` |
| **Uygulanabilir Kartlar** | IMR (I), XBAR_R (X̄), XBAR_S (X̄), P, NP, C, U |
| **Uygulanamaz** | R, S, MR kartları. |
| **Not** | "Stratifikasyon" = farklı süreçlerin karıştırılması (örn. 2 makine verisi birleştirilmiş). |

---

### Kural 8 — 8 Ardışık Nokta 1-Sigma Bandı DIŞINDA (Her Taraf) (Nelson Rule 8)
| Özellik | Değer |
|---------|-------|
| **Tanım** | 8 ardışık nokta **hepsi** 1-sigma bandı **dışında** (CL ± σ_within), hangi taraf olursa olsun. |
| **Pencere** | 8 |
| **İhlal Koşulu** | ∀j ∈ [i-7, i]: |xⱼ - CL| > σ_within |
| **Görsel** | 🟠 Turuncu daire (8. nokta), "K8" etiketi |
| **Türkçe Uyarı** | "Nokta {i}: Son 8 nokta 1-sigma bandı dışında — bimodal dağılım / iki süreç karışımı." |
| **Önem** | `warning` |
| **Uygulanabilir Kartlar** | IMR (I), XBAR_R (X̄), XBAR_S (X̄), P, NP, C, U |
| **Uygulanamaz** | R, S, MR kartları. |
| **Not** | Bimodal dağılım işaretidir (örn. iki vardiya, iki makine). |

---

## 3. Özet Tablo

| Kural | Adı | Pencere | Tür | Önem | I/MR (I) | X̄-R (X̄) | X̄-S (X̄) | P/NP/C/U | R/S/MR |
|-------|-----|---------|-----|------|----------|-----------|-----------|----------|--------|
| 1 | 3-Sigma Dışında | 1 | Nokta | critical | ✅ | ✅ | ✅ | ✅ | ✅ |
| 2 | 9 Nokta Aynı Taraf | 9 | Kayma | critical | ✅ | ✅ | ✅ | ✅ | ❌ |
| 3 | 6 Nokta Trend | 6 | Trend | critical | ✅ | ✅ | ✅ | ✅ | ❌ |
| 4 | 14 Nokta Alternatif | 14 | Zigzag | critical | ✅ | ✅ | ✅ | ✅ | ❌ |
| 5 | 3'ten 2'si 2-Sigma | 3 | Erken Kayma | warning | ✅ | ✅ | ✅ | ✅ | ❌ |
| 6 | 5'ten 4'ü 1-Sigma | 5 | Hafif Kayma | warning | ✅ | ✅ | ✅ | ✅ | ❌ |
| 7 | 15 Nokta 1-Sigma İçinde | 15 | Stratifikasyon | warning | ✅ | ✅ | ✅ | ✅ | ❌ |
| 8 | 8 Nokta 1-Sigma Dışında | 8 | Bimodal | warning | ✅ | ✅ | ✅ | ✅ | ❌ |

---

## 4. Uygulama Algoritması (Pseudocode)

```python
def check_nelson_rules(points: List[float], cl: float, ucl: float, lcl: float, 
                        sigma_within: float, chart_type: str) -> List[Violation]:
    violations = []
    n = len(points)
    
    # Sigma bantları
    sigma_1_upper = cl + sigma_within
    sigma_1_lower = cl - sigma_within
    sigma_2_upper = cl + 2 * sigma_within
    sigma_2_lower = cl - 2 * sigma_within
    
    # Kart tipi filtresi
    centerline_rules = chart_type in ["IMR_I", "XBAR_R_XBAR", "XBAR_S_XBAR", "P", "NP", "C", "U"]
    all_rules = chart_type in ["IMR_I", "XBAR_R_XBAR", "XBAR_S_XBAR", "P", "NP", "C", "U", "IMR_MR", "XBAR_R_R", "XBAR_S_S"]
    
    for i in range(n):
        x = points[i]
        
        # Kural 1: Her kart tipi
        if x > ucl or x < lcl:
            violations.append(Violation(
                rule=1, index=i, window_start=i, window_end=i,
                message_tr=f"Nokta {i+1}: Tek nokta kontrol limitleri dışında ({'UCL üstünde' if x > ucl else 'LCL altında'}).",
                severity="critical"
            ))
        
        # Kural 2-4, 5-8: Sadece merkez çizgisi kartları
        if not centerline_rules:
            continue
            
        # Kural 2: 9 nokta aynı taraf
        if i >= 8:
            window = points[i-8:i+1]
            if all(v > cl for v in window) or all(v < cl for v in window):
                violations.append(Violation(rule=2, index=i, window_start=i-8, window_end=i,
                    message_tr=f"Nokta {i+1}: Son 9 nokta merkez çizgisinin aynı tarafında — süreç merkezi kayması.", severity="critical"))
        
        # Kural 3: 6 nokta trend
        if i >= 5:
            window = points[i-5:i+1]
            increasing = all(window[j] < window[j+1] for j in range(5))
            decreasing = all(window[j] > window[j+1] for j in range(5))
            if increasing or decreasing:
                violations.append(Violation(rule=3, index=i, window_start=i-5, window_end=i,
                    message_tr=f"Nokta {i+1}: Son 6 nokta sürekli {'artan' if increasing else 'azalan'} — sistematik trend.", severity="critical"))
        
        # Kural 4: 14 nokta alternatif
        if i >= 13:
            window = points[i-13:i+1]
            signs = [1 if v > cl else (-1 if v < cl else 0) for v in window]
            if all(s != 0 for s in signs) and all(signs[j] != signs[j+1] for j in range(13)):
                violations.append(Violation(rule=4, index=i, window_start=i-13, window_end=i,
                    message_tr=f"Nokta {i+1}: Son 14 nokta merkez çizgisi etrafında alternatif — aşırı kontrol / karışık süreçler.", severity="critical"))
        
        # Kural 5: 3'ten 2'si 2-sigma dışında (aynı taraf)
        if i >= 2:
            window = points[i-2:i+1]
            upper_count = sum(1 for v in window if v > sigma_2_upper)
            lower_count = sum(1 for v in window if v < sigma_2_lower)
            if upper_count >= 2:
                violations.append(Violation(rule=5, index=i, window_start=i-2, window_end=i,
                    message_tr=f"Nokta {i+1}: Son 3 noktadan 2'si 2-sigma sınırı dışında (üst taraf) — erken kayma sinyali.", severity="warning"))
            elif lower_count >= 2:
                violations.append(Violation(rule=5, index=i, window_start=i-2, window_end=i,
                    message_tr=f"Nokta {i+1}: Son 3 noktadan 2'si 2-sigma sınırı dışında (alt taraf) — erken kayma sinyali.", severity="warning"))
        
        # Kural 6: 5'ten 4'ü 1-sigma dışında (aynı taraf)
        if i >= 4:
            window = points[i-4:i+1]
            upper_count = sum(1 for v in window if v > sigma_1_upper)
            lower_count = sum(1 for v in window if v < sigma_1_lower)
            if upper_count >= 4:
                violations.append(Violation(rule=6, index=i, window_start=i-4, window_end=i,
                    message_tr=f"Nokta {i+1}: Son 5 noktadan 4'ü 1-sigma sınırı dışında (üst taraf) — hafif kayma trendi.", severity="warning"))
            elif lower_count >= 4:
                violations.append(Violation(rule=6, index=i, window_start=i-4, window_end=i,
                    message_tr=f"Nokta {i+1}: Son 5 noktadan 4'ü 1-sigma sınırı dışında (alt taraf) — hafif kayma trendi.", severity="warning"))
        
        # Kural 7: 15 nokta 1-sigma içinde
        if i >= 14:
            window = points[i-14:i+1]
            if all(abs(v - cl) <= sigma_within for v in window):
                violations.append(Violation(rule=7, index=i, window_start=i-14, window_end=i,
                    message_tr=f"Nokta {i+1}: Son 15 nokta 1-sigma bandı içinde — stratifikasyon / örnekleme sorunu / aşırı kontrol.", severity="warning"))
        
        # Kural 8: 8 nokta 1-sigma dışında
        if i >= 7:
            window = points[i-7:i+1]
            if all(abs(v - cl) > sigma_within for v in window):
                violations.append(Violation(rule=8, index=i, window_start=i-7, window_end=i,
                    message_tr=f"Nokta {i+1}: Son 8 nokta 1-sigma bandı dışında — bimodal dağılım / iki süreç karışımı.", severity="warning"))
    
    return violations
```

---

## 5. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| **Veri sayısı < pencere** | Kural kontrol edilmez (örn. 8 nokta varsa Kural 2-8 çalışmaz). |
| **Nokta CL'ye tam eşit (x = CL)** | Kural 2, 4, 7, 8 için: "eşit" sayılır, koşul bozulur (pencere sıfırlanır). Kural 3 için: trend bozulur. |
| **σ_within = 0 (sabit veri)** | Tüm sigma bantları CL'ye eşit olur. Kural 1 hariç hiçbir kural tetiklenmez (veya hepsi tetiklenir — **V1'de: σ=0 ise sadece Kural 1 çalışır, diğerleri atlanır, uyarı verilir**). |
| **Aşama (stage) geçişi** | Her aşama için ayrı CL, σ_within. Pencere aşama sınırını **geçemez** — aşama değişiminde pencere sıfırlanır. |
| **Değişken alt grup boyutu (P/U)** | Her nokta kendi σ_withinᵢ'na sahip. Sigma bantları nokta bazında hesaplanır. |
| **R/S/MR kartları** | Sadece Kural 1 uygulanır. Diğer kurallar `chart_type` kontrolüyle atlanır. |

---

## 6. Çıktı Şeması (Tekrar)

```typescript
interface Violation {
  rule: 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8;
  index: number;              // 0-based, ihlal edilen pencerenin SON noktası
  window_start: number;       // 0-based
  window_end: number;         // 0-based (= index)
  message_tr: string;         // Türkçe, yukarıdaki şablonlar birebir
  severity: "critical" | "warning";
  chart_type: string;         // hangi kart tipinde ihlal edildi
}

interface RunRulesOutput {
  violations: Violation[];
  summary: {
    critical_count: number;
    warning_count: number;
    rules_triggered: number[];  // örn. [1, 3, 5]
    process_stable: boolean;    // critical ihlal YOKSA true
  };
}
```

---

## 7. Türkçe Yorum Şablonu (Karar Kutusu İçin)

```typescript
function generateRunRulesSummary(violations: Violation[]): string {
  const critical = violations.filter(v => v.severity === "critical");
  const warning = violations.filter(v => v.severity === "warning");
  
  if (critical.length === 0 && warning.length === 0) {
    return "Süreç kararlı — Nelson/Western Electric kuralı ihlali yok.";
  }
  
  let msg = "";
  if (critical.length > 0) {
    msg += `KRİTİK: ${critical.map(v => `Kural ${v.rule} (nokta ${v.index+1})`).join(", ")}. `;
  }
  if (warning.length > 0) {
    msg += `UYARI: ${warning.map(v => `Kural ${v.rule} (nokta ${v.index+1})`).join(", ")}. `;
  }
  
  const ruleNames = {
    1: "Tek nokta 3-sigma dışında",
    2: "9 nokta aynı tarafta (kayma)",
    3: "6 nokta trend",
    4: "14 nokta alternatif (aşırı kontrol)",
    5: "3'ten 2'si 2-sigma dışında (erken kayma)",
    6: "5'ten 4'ü 1-sigma dışında (hafif kayma)",
    7: "15 nokta 1-sigma içinde (stratifikasyon)",
    8: "8 nokta 1-sigma dışında (bimodal)"
  };
  
  msg += "Detay: " + [...new Set(violations.map(v => ruleNames[v.rule]))].join("; ");
  return msg;
}
```

---

## 8. Referanslar

- Nelson, L.S. (1984). "The Shewhart Control Chart — Tests for Special Causes." *Journal of Quality Technology*, 16(4), 237-239.
- Western Electric Company (1956). *Statistical Quality Control Handbook*. Indianapolis.
- Montgomery, D.C. (2019). *Introduction to Statistical Quality Control*, 8th Ed. Wiley. Ch. 5.
- AIAG SPC Reference Manual, 2nd Ed. (2005). Section 3.2.
- ISO 7870-1:2017 — Control charts, Part 1: General guidelines (Annex B: Run rules).
- NIST/SEMATECH e-Handbook, Section 6.3.2.2 — "Tests for Out-of-Control Conditions".

---

## 9. Değişiklik Geçmişi

| Sürüm | Tarih | Açıklama |
|-------|-------|----------|
| 1.0 | 2026-11-28 | İlk taslak — 8 kural kesin tanım, pencere, ihlal koşulu, görsel, Türkçe metin, önem, kart tipi matrisi, pseudocode, kenar durumlar, çıktı şeması |
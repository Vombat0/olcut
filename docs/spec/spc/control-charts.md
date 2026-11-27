# Kontrol Kartları Spesifikasyonu

**Dosya:** `control-charts.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Referans:** AIAG SPC 2nd Ed., Montgomery Ch. 6, ISO 7870-2, NIST e-Handbook Ch. 6.3

---

## 1. Genel Prensipler

| Kavram | Tanım |
|--------|-------|
| **Alt grup (subgroup)** | Aynı süreç koşulları altında toplanan, ardışık üretilen parçaların kümesi. Boyut = n. |
| **Aşama (stage)** | Süreçteki bir değişiklik (makine ayarı, operatör, malzeme vb.) sonrası yeni başlangıç. Her aşama için ayrı CL, UCL, LCL hesaplanır. |
| **Değişken alt grup boyutu** | nᵢ her alt grup için farklı olabilir. Sabitler (d2, A2, vb.) her nᵢ için ayrı seçilir. |
| **Merkez çizgisi (CL)** | Süreç merkezi tahmini. Aşama varsa aşama bazında yeniden hesaplanır. |
| **Kontrol limitleri (UCL/LCL)** | CL ± 3σ (within-sigma). 3-sigma = %99.73 güven aralığı (normal dağılım varsayımı). |

**Çıktı şeması (her kart için):**
```json
{
  "chart_type": "IMR|XBAR_R|XBAR_S|P|NP|C|U",
  "stages": [
    {
      "stage_id": "S1",
      "start_index": 0,
      "end_index": 24,
      "cl": 10.52,
      "ucl": 12.87,
      "lcl": 8.17,
      "sigma_within": 0.48,
      "subgroup_size": 5,
      "subgroup_sizes": [5,5,5,5,5],
      "limits": [
        {"index": 0, "subgroup_mean": 10.2, "subgroup_range": 0.8, "subgroup_sigma": 0.32, "ucl": 12.87, "lcl": 8.17, "cl": 10.52, "violations": []}
      ]
    }
  ],
  "overall": { "cl": 10.52, "ucl": 12.87, "lcl": 8.17, "sigma_within": 0.48 }
}
```

---

## 2. Sabit Tablolar (n = 2..25)

Tüm sabitler **tablo değerleridir**, formülle hesaplanmaz. Kodda `const` dizi/map olarak saklanmalı.

### 2.1 d2, d3, c4 (Range/StdDev tahmin sabitleri)

| n | d2 | d3 | c4 |
|---|----|----|----|
| 2 | 1.128 | 0.853 | 0.7979 |
| 3 | 1.693 | 0.888 | 0.8862 |
| 4 | 2.059 | 0.880 | 0.9213 |
| 5 | 2.326 | 0.864 | 0.9400 |
| 6 | 2.534 | 0.848 | 0.9515 |
| 7 | 2.704 | 0.833 | 0.9594 |
| 8 | 2.847 | 0.820 | 0.9650 |
| 9 | 2.970 | 0.808 | 0.9693 |
| 10 | 3.078 | 0.797 | 0.9727 |
| 11 | 3.173 | 0.787 | 0.9754 |
| 12 | 3.258 | 0.778 | 0.9776 |
| 13 | 3.336 | 0.770 | 0.9794 |
| 14 | 3.407 | 0.762 | 0.9810 |
| 15 | 3.472 | 0.755 | 0.9823 |
| 16 | 3.532 | 0.748 | 0.9835 |
| 17 | 3.588 | 0.742 | 0.9845 |
| 18 | 3.640 | 0.736 | 0.9854 |
| 19 | 3.689 | 0.730 | 0.9862 |
| 20 | 3.735 | 0.725 | 0.9869 |
| 21 | 3.778 | 0.720 | 0.9876 |
| 22 | 3.819 | 0.715 | 0.9882 |
| 23 | 3.858 | 0.710 | 0.9887 |
| 24 | 3.895 | 0.706 | 0.9892 |
| 25 | 3.931 | 0.702 | 0.9896 |

**Kaynak:** AIAG SPC 2nd Ed. Appendix A, Montgomery Table VI, NIST e-Handbook.

### 2.2 X̄-R Kartı Sabitleri (A2, D3, D4)

| n | A2 | D3 | D4 |
|---|----|----|----|
| 2 | 1.880 | 0.000 | 3.267 |
| 3 | 1.023 | 0.000 | 2.574 |
| 4 | 0.729 | 0.000 | 2.282 |
| 5 | 0.577 | 0.000 | 2.114 |
| 6 | 0.483 | 0.000 | 2.004 |
| 7 | 0.419 | 0.076 | 1.924 |
| 8 | 0.373 | 0.136 | 1.864 |
| 9 | 0.337 | 0.184 | 1.816 |
| 10 | 0.308 | 0.223 | 1.777 |
| 11 | 0.285 | 0.256 | 1.744 |
| 12 | 0.266 | 0.283 | 1.717 |
| 13 | 0.249 | 0.307 | 1.693 |
| 14 | 0.235 | 0.328 | 1.672 |
| 15 | 0.223 | 0.347 | 1.653 |
| 16 | 0.212 | 0.363 | 1.637 |
| 17 | 0.203 | 0.378 | 1.622 |
| 18 | 0.194 | 0.391 | 1.608 |
| 19 | 0.187 | 0.403 | 1.597 |
| 20 | 0.180 | 0.415 | 1.585 |
| 21 | 0.173 | 0.425 | 1.575 |
| 22 | 0.167 | 0.434 | 1.566 |
| 23 | 0.162 | 0.443 | 1.557 |
| 24 | 0.157 | 0.451 | 1.548 |
| 25 | 0.153 | 0.459 | 1.541 |

**Formüller:** A2 = 3 / (d2 × √n), D3 = 1 - 3×d3/d2, D4 = 1 + 3×d3/d2 (tablo değerleri yukarıdadır).

### 2.3 X̄-S Kartı Sabitleri (A3, B3, B4)

| n | A3 | B3 | B4 |
|---|----|----|----|
| 2 | 2.659 | 0.000 | 3.267 |
| 3 | 1.954 | 0.000 | 2.568 |
| 4 | 1.628 | 0.000 | 2.266 |
| 5 | 1.427 | 0.000 | 2.089 |
| 6 | 1.287 | 0.030 | 1.970 |
| 7 | 1.182 | 0.118 | 1.882 |
| 8 | 1.099 | 0.185 | 1.815 |
| 9 | 1.032 | 0.239 | 1.761 |
| 10 | 0.975 | 0.284 | 1.716 |
| 11 | 0.927 | 0.321 | 1.679 |
| 12 | 0.886 | 0.354 | 1.646 |
| 13 | 0.850 | 0.382 | 1.618 |
| 14 | 0.817 | 0.406 | 1.594 |
| 15 | 0.789 | 0.428 | 1.572 |
| 16 | 0.763 | 0.448 | 1.552 |
| 17 | 0.739 | 0.466 | 1.534 |
| 18 | 0.718 | 0.482 | 1.518 |
| 19 | 0.698 | 0.497 | 1.503 |
| 20 | 0.680 | 0.510 | 1.490 |
| 21 | 0.663 | 0.523 | 1.477 |
| 22 | 0.647 | 0.534 | 1.466 |
| 23 | 0.633 | 0.545 | 1.455 |
| 24 | 0.619 | 0.555 | 1.445 |
| 25 | 0.606 | 0.565 | 1.435 |

**Formüller:** A3 = 3 / (c4 × √n), B3 = 1 - 3×√(1-c4²)/c4, B4 = 1 + 3×√(1-c4²)/c4.

---

## 3. Değişkenler (Variables) Kontrol Kartları

### 3.1 I-MR Kartı (Individuals & Moving Range) — n = 1

**Ne zaman kullanılır:** Alt grup boyutu 1, veri tek tek toplanıyor, otomatik ölçüm, düşük örneklem hızı.

#### I Kartı (Bireysel Değerler)

| Bileşen | Formül |
|---------|--------|
| CL (Merkez) | X̄ = (Σxᵢ) / m  (m = gözlem sayısı) |
| MR̄ (Ortalama Hareketli Aralık) | MR̄ = (Σ|xᵢ - xᵢ₋₁|) / (m-1), i=2..m |
| UCL | X̄ + 2.66 × MR̄ |
| LCL | X̄ - 2.66 × MR̄ |
| σ_within | MR̄ / d2(2) = MR̄ / 1.128 |

**Not:** 2.66 = 3 / d2(2) = 3 / 1.128.

#### MR Kartı (Hareketli Aralık)

| Bileşen | Formül |
|---------|--------|
| CL | MR̄ |
| UCL | D4(2) × MR̄ = 3.267 × MR̄ |
| LCL | D3(2) × MR̄ = 0 (D3(2)=0) |

#### **I ve MR Birlikte Yorumlanma Kuralı (ZORUNLU)**

> **MR kartı kontrol limitleri ihlal ediyorsa (kararsızsa), I kartı limitleri GEÇERSİZDIR.**  
> Önce MR kartındaki özel nedenler giderilmeli, süreç kararlı hale getirilmeli, sonra I kartı yeniden hesaplanmalı.  
> Kodda: `mr_violations.length > 0` ise `i_chart_valid = false` etiketi basılmalı ve I kartı limitleri gri/uyarı ile gösterilmeli.

**Türkçe Yorum Şablonu:**
```
MR kartı {stable|unstable}. {MR stable ise:} I kartı limitleri güvenilirdir. {MR unstable ise:} I kartı limitleri ANLAMSIZDIR — önce MR kartındaki özel nedenler (violations: [kural no, indeks]) giderilmeli.
```

---

### 3.2 X̄-R Kartı (Ortalama ve Aralık) — n = 2..10 (önerilen), max 25

**Ne zaman kullanılır:** Alt grup boyutu 2-10 arası, manuel/yarı otomatik ölçüm, klasik SPC.

| Bileşen | Formül |
|---------|--------|
| X̄ᵢ (Alt grup ortalaması) | (Σxᵢⱼ) / nᵢ, j=1..nᵢ |
| Rᵢ (Alt grup aralığı) | max(xᵢⱼ) - min(xᵢⱼ) |
| X̄̄ (Genel ortalama) | (ΣX̄ᵢ) / m |
| R̄ (Ortalama aralık) | (ΣRᵢ) / m |
| **X̄ Kartı CL** | X̄̄ |
| **X̄ Kartı UCL** | X̄̄ + A2(nᵢ) × R̄ |
| **X̄ Kartı LCL** | X̄̄ - A2(nᵢ) × R̄ |
| **R Kartı CL** | R̄ |
| **R Kartı UCL** | D4(nᵢ) × R̄ |
| **R Kartı LCL** | D3(nᵢ) × R̄ (D3=0 için LCL=0) |
| σ_within | R̄ / d2(nᵢ) |

**Değişken alt grup boyutu (nᵢ değişen):** Her alt grup i için kendi nᵢ'sine ait A2, D3, D4 kullanılır. CL ortak (X̄̄), limitler alt grup bazında değişir.

**Aşama (Stage) Desteği:** Her aşama için ayrı X̄̄ₛ, R̄ₛ, σ_withinₛ hesaplanır. Geçiş indeksleri kaydedilir.

**Türkçe Yorum Şablonu:**
```
Aşama {stage_id}: X̄ kartı CL={cl:.3f}, UCL={ucl:.3f}, LCL={lcl:.3f}. R kartı CL={r_cl:.3f}, UCL={r_ucl:.3f}. σ_within={sigma_w:.4f}. {violations varsa: Nelson kuralı ihlalleri: [list]}.
```

---

### 3.3 X̄-S Kartı (Ortalama ve Standart Sapma) — n > 10, max 25

**Ne zaman kullanılır:** Alt grup boyutu >10, yüksek hassasiyet, otomatık ölçüm, n büyükse R yerine S tercih edilir (daha verimli).

| Bileşen | Formül |
|---------|--------|
| X̄ᵢ | (Σxᵢⱼ) / nᵢ |
| Sᵢ | √[ Σ(xᵢⱼ - X̄ᵢ)² / (nᵢ - 1) ] (örneklem standart sapması, n-1 payda) |
| X̄̄ | (ΣX̄ᵢ) / m |
| S̄ | (ΣSᵢ) / m |
| **X̄ Kartı CL** | X̄̄ |
| **X̄ Kartı UCL** | X̄̄ + A3(nᵢ) × S̄ |
| **X̄ Kartı LCL** | X̄̄ - A3(nᵢ) × S̄ |
| **S Kartı CL** | S̄ |
| **S Kartı UCL** | B4(nᵢ) × S̄ |
| **S Kartı LCL** | B3(nᵢ) × S̄ (B3=0 için LCL=0) |
| σ_within | S̄ / c4(nᵢ) |

**Değişken alt grup boyutu:** Her nᵢ için A3, B3, B4 tablodan seçilir.

**Türkçe Yorum Şablonu:** X̄-R ile aynı yapıda, S kartı referansı ile.

---

## 4. Nitelikler (Attributes) Kontrol Kartları

Temel varsayım: **Poisson (C, U)** veya **Binomial (P, NP)** dağılım. Normal yaklaştırma (3-sigma) kullanılır.

### 4.1 P Kartı (Hatalı Birim Oranı) — Değişken alt grup boyutu

**Ne zaman kullanılır:** Her alt grup boyutu farklı, hatalı *birim* sayısı takip ediliyor.

| Bileşen | Formül |
|---------|--------|
| pᵢ | npᵢ / nᵢ (hatalı birim oranı) |
| p̄ | Σnpᵢ / Σnᵢ (ağırlıklı genel oran) |
| **CL** | p̄ |
| **UCLᵢ** | p̄ + 3 × √[ p̄(1-p̄) / nᵢ ] |
| **LCLᵢ** | max(0, p̄ - 3 × √[ p̄(1-p̄) / nᵢ ]) |

**Not:** LCL < 0 ise 0 olarak kesilir. Farklı nᵢ için limitler alt grup bazında değişir (bant şekli).

---

### 4.2 NP Kartı (Hatalı Birim Sayısı) — Sabit alt grup boyutu (n)

**Ne zaman kullanılır:** Sabit n, hatalı *birim sayısı* takip ediliyor.

| Bileşen | Formül |
|---------|--------|
| npᵢ | Hatalı birim sayısı |
| p̄ | Σnpᵢ / (m × n) |
| **CL** | n × p̄ |
| **UCL** | n × p̄ + 3 × √[ n × p̄ × (1-p̄) ] |
| **LCL** | max(0, n × p̄ - 3 × √[ n × p̄ × (1-p̄) ]) |

**Şart:** n × p̄ ≥ 5 (normal yaklaştırma için). Küçükse exact binomial limitler (Clopper-Pearson) tercih edilebilir — v1'de 3-sigma normal yaklaştırma zorunlu.

---

### 4.3 C Kartı (Kusur Sayısı) — Sabit fırsat alanı (area of opportunity)

**Ne zaman kullanılır:** Sabit birim/alan başına kusur *sayısı* (bir birimde birden fazla kusur olabilir).

| Bileşen | Formül |
|---------|--------|
| cᵢ | i. alt gruptaki toplam kusur sayısı |
| c̄ | Σcᵢ / m |
| **CL** | c̄ |
| **UCL** | c̄ + 3 × √c̄ |
| **LCL** | max(0, c̄ - 3 × √c̄) |

**Şart:** c̄ ≥ 5 (normal yaklaştırma). Küçükse Poisson exact limitler.

---

### 4.4 U Kartı (Birim Başına Kusur Sayısı) — Değişken fırsat alanı

**Ne zaman kullanılır:** Fırsat alanı (birim sayısı, metre, cm² vb.) alt grup bazında değişiyor.

| Bileşen | Formül |
|---------|--------|
| uᵢ | cᵢ / aᵢ (aᵢ = fırsat alanı: birim sayısı, uzunluk, alan vb.) |
| ū | Σcᵢ / Σaᵢ |
| **CL** | ū |
| **UCLᵢ** | ū + 3 × √(ū / aᵢ) |
| **LCLᵢ** | max(0, ū - 3 × √(ū / aᵢ)) |

---

## 5. Kenar Durumlar (Edge Cases)

| Durum | Davranış |
|-------|----------|
| **Sabit veri (σ = 0)** | Tüm değerler eşitse: CL = değer, UCL = LCL = CL. `violations = []`, uyarı: "Süreç varyansı sıfır — kontrol kartı anlamsız, ölçüm sistemini doğrulayın." |
| **Tek alt grup (m = 1)** | Limitler hesaplanamaz. `cl = x₁`, `ucl = lcl = null`. Uyarı: "En az 2 alt grup gerekli (limitler için 20-25 önerilir)." |
| **n = 1 (I-MR)** | Yukarıdaki I-MR formülleri. X̄-R/S **kullanılamaz**. |
| **n > 25** | Sabitler tabloda yok. n=25 sabitleri kullanılır (yaklaştırma) VEYA sabitler formülden hesaplanır (A2=3/(d2√n), d2≈√n × (1 - 1/(4n) - 7/(32n²)...). **V1'de: n=25 sabitleri ile limit uyarısı ver.** |
| **Değişken n, P/U kartı** | Her alt grup için kendi nᵢ/aᵢ ile limit hesaplanır. Bant çizimi için `limits[i].ucl/lcl` dizi döndürülür. |
| **Aşama geçişi** | Stage başlangıç indeksi kaydedilir. Önceki aşama limitleri son gözlemde durur, yeni aşama kendi CL/UCL/LCL ile başlar. Geçiş noktasında "stage change" işaretçisi. |
| **USL < LSL (yanlış spec)** | Capability modülünde hata fırlatılır (bkz. `capability.md`). Kontrol kartı için spec limiti yoktur, sadece süreç limitleri vardır. |

---

## 6. Çıktı Şeması Detayı (Tekrar — Geliştirici İçin)

```typescript
interface ControlChartOutput {
  chart_type: "IMR" | "XBAR_R" | "XBAR_S" | "P" | "NP" | "C" | "U";
  stages: StageOutput[];
  overall: {
    cl: number;
    ucl: number | null;
    lcl: number | null;
    sigma_within: number;
    subgroup_size: number;           // sabit n için
    subgroup_sizes: number[];        // değişken n için
  };
}

interface StageOutput {
  stage_id: string;
  start_index: number;
  end_index: number;
  cl: number;
  ucl: number | null;
  lcl: number | null;
  sigma_within: number;
  subgroup_size: number;             // mod/sabit n
  subgroup_sizes: number[];          // tüm nᵢ
  limits: LimitPoint[];              // her alt grup için
}

interface LimitPoint {
  index: number;
  subgroup_mean?: number;     // X̄ kartı
  subgroup_range?: number;    // R kartı
  subgroup_sigma?: number;    // S kartı
  subgroup_defects?: number;  // P/NP/C/U
  subgroup_size?: number;     // nᵢ
  area_of_opportunity?: number; // U kartı
  ucl: number | null;
  lcl: number | null;
  cl: number;
  violations: Violation[];    // Nelson/WE kuralı ihlalleri
}

interface Violation {
  rule: 1|2|3|4|5|6|7|8;
  index: number;              // ihlal başlangıç indeksi
  message_tr: string;
  severity: "warning" | "critical";
}
```

---

## 7. Türkçe Yorum Şablonları (Koşullu Varyantlar)

```typescript
function generateComment(chart: ControlChartOutput): string {
  const stage = chart.stages[chart.stages.length - 1];
  const hasViolations = stage.limits.some(l => l.violations.length > 0);
  
  if (chart.chart_type === "IMR") {
    const mrViolations = stage.limits.filter(l => l.violations.some(v => v.rule <= 4)).length; // MR kartı için basit kontrol
    return `I-MR Kartı: MR kartı ${mrViolations > 0 ? "KARARSIZ" : "kararlı"}. ` +
           (mrViolations > 0 
             ? "I kartı limitleri ANLAMSIZDIR — önce MR kartındaki özel nedenler giderilmeli." 
             : `I kartı CL=${stage.cl:.3f}, UCL=${stage.ucl:.3f}, LCL=${stage.lcl:.3f}. Süreç kararlı.`);
  }
  
  return `${chart.chart_type} Kartı: Aşama ${stage.stage_id} — CL=${stage.cl:.3f}, UCL=${stage.ucl?.toFixed(3)}, LCL=${stage.lcl?.toFixed(3)}, σ_within=${stage.sigma_within:.4f}. ` +
         (hasViolations ? `İhlaller: ${stage.limits.flatMap(l => l.violations).map(v => `Kural ${v.rule}`).join(", ")}` : "Süreç kararlı.");
}
```

---

## 8. Referanslar

- AIAG Statistical Process Control (SPC) Reference Manual, 2nd Edition, 2005 — Sections 2-4, Appendix A (Constants)
- Montgomery, D.C., *Introduction to Statistical Quality Control*, 8th Ed., Wiley, 2019 — Ch. 5, 6, Tables VI, VII
- ISO 7870-1:2017, ISO 7870-2:2013 — Control charts
- NIST/SEMATECH e-Handbook, Chapter 6.3.2 — Constants for control charts
- Western Electric Handbook (1956) / Nelson, L.S. (1984) — Run rules

---

## 9. Değişiklik Geçmişi

| Sürüm | Tarih | Açıklama |
|-------|-------|----------|
| 1.0 | 2026-11-28 | İlk taslak — Tüm kart tipleri, sabit tablolar, I-MR özel kuralı, aşama/değişken n desteği, kenar durumlar, çıktı şeması |
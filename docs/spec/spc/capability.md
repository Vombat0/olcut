# Süreç Yeterliliği (Process Capability) Spesifikasyonu

**Dosya:** `capability.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Referans:** AIAG SPC 2nd Ed. Section 4; Montgomery Ch. 8; ISO 22514-2:2017, ISO 22514-3:2020; ISO 7870-2; NIST e-Handbook Ch. 6.5; AIAG/VDA FMEA Handbook (terim uyumu)

---

## 1. Temel Tanımlar ve Formüller

### 1.1 Spesifikasyon Limitleri
| Sembol | Tanım | Not |
|--------|-------|-----|
| `USL` | Üst Spesifikasyon Limiti (Upper Specification Limit) | Müşteri/teknik çizimden gelir |
| `LSL` | Alt Spesifikasyon Limiti (Lower Specification Limit) | Müşteri/teknik çizimden gelir |
| `T` | Hedef (Target) | Genellikle (USL+LSL)/2, ancak mühendislik hedefi farklı olabilir |
| **Tek Taraflı** | Sadece USL **VEYA** sadece LSL varsa | Cp/Cpk hesaplanamaz (sadece tek taraflı indeksler) |

**Kural:** `USL > LSL` olmalıdır. Aksi halde hata: "USL must be greater than LSL".

### 1.2 Sigma Tahmin Yöntemleri

| Yöntem | Sembol | Formül | Kullanım Alanı |
|--------|--------|--------|----------------|
| **Within-sigma (Kısa vadeli)** | σ_within | R̄ / d2(n) **VEYA** S̄ / c4(n) | **Cp, Cpk, Cpm** |
| **Overall-sigma (Uzun vadeli)** | σ_overall | √[ Σ(xᵢ - X̄)² / (N - 1) ] (örneklem std sapması, N = toplam gözlem) | **Pp, Ppk** |

**Önemli Ayrım:**
- `Cp/Cpk/Cpm` → **Within-sigma** (süreç potansiyeli, alt grup içi varyans)
- `Pp/Ppk` → **Overall-sigma** (süreç performansı, toplam varyans)
- **AIAG/VDA Terminolojisi:** "Capability" = Within (Cp/Cpk), "Performance" = Overall (Pp/Ppk)

### 1.3 Yeterlilik İndeksleri — Formüller

#### Çift Taraflı Spec (USL ve LSL varsa)

| İndeks | Formül | Açıklama |
|--------|--------|----------|
| **Cp** | (USL - LSL) / (6 × σ_within) | Potansiyel yeterlilik (merkezsizlik yok) |
| **Cpk** | min( (USL - X̄) / (3 × σ_within), (X̄ - LSL) / (3 × σ_within) ) | Gerçek yeterlilik (merkezsizlik dahil) |
| **Pp** | (USL - LSL) / (6 × σ_overall) | Genel performans potansiyeli |
| **Ppk** | min( (USL - X̄) / (3 × σ_overall), (X̄ - LSL) / (3 × σ_overall) ) | Gerçek performans |
| **Cpm** | (USL - LSL) / (6 × √(σ_within² + (X̄ - T)²)) | Hedef odaklı (Taguchi) |

#### Tek Taraflı Spec (Sadece USL **VEYA** sadece LSL)

| İndeks | Formül (Sadece USL) | Formül (Sadece LSL) |
|--------|---------------------|---------------------|
| **Cp** | Hesaplanamaz (tanımsız) | Hesaplanamaz |
| **Cpk** | (USL - X̄) / (3 × σ_within) | (X̄ - LSL) / (3 × σ_within) |
| **Pp** | Hesaplanamaz | Hesaplanamaz |
| **Ppk** | (USL - X̄) / (3 × σ_overall) | (X̄ - LSL) / (3 × σ_overall) |
| **Cpm** | (USL - T) / (3 × √(σ_within² + (X̄ - T)²)) | (T - LSL) / (3 × √(σ_within² + (X̄ - T)²)) |

**Not:** Tek taraflı spec'de Cp/Pp **null** döndürülür, Cpk/Ppk/Cpm tek taraflı formülle hesaplanır.

### 1.4 PPM, % Verim, DPMO

| Metrik | Formül | Açıklama |
|--------|--------|----------|
| **PPM Expected** | 1,000,000 × [ Φ((LSL - μ)/σ) + 1 - Φ((USL - μ)/σ) ] | Normal dağılım varsayımıyla **beklenen** kusurlu ppm |
| **PPM Observed** | (Kusurlu gözlem sayısı / Toplam gözlem) × 1,000,000 | Veriden **sayım** ile gözlenen ppm |
| **% Verim (Yield %)** | (1 - PPM Expected / 1,000,000) × 100 | Normal varsayımıyla beklenen verim |
| **DPMO** | PPM Expected (fırsat sayısı = 1 ise) | Defects Per Million Opportunities |

**Φ** = Standart normal kümülatif dağılım fonksiyonu (CDF).  
**μ** = X̄ (örneklem ortalaması), **σ** = σ_within (Cp/Cpk için) veya σ_overall (Pp/Ppk için).

**Çift taraflı:** PPM = PPM_lower + PPM_upper  
**Tek taraflı (sadece USL):** PPM = 1,000,000 × [1 - Φ((USL - μ)/σ)]  
**Tek taraflı (sadece LSL):** PPM = 1,000,000 × Φ((LSL - μ)/σ)

---

## 2. Normallik Ön Kontrolü ve Normal Olmayan Veri

### 2.1 Zorunlu Akış

```
VERİ GİRDİ
    ↓
Anderson-Darling Normallik Testi (p-değeri)
    ↓
p ≥ 0.05  ──→ Normal dağılım kabul edilir → Standart Cp/Cpk/Pp/Ppk/Cpm
    ↓
p < 0.05  ──→ Normal DEĞİL
    ↓
Box-Cox Dönüşümü Dene (λ optimizasyonu)
    ↓
Dönüşümlü veri normal mi? (AD p ≥ 0.05)
    ↓
    Evet → Dönüşümlü veride capability hesapla → Sonuçları orijinal ölçeğe geri çevir (percentil yöntemi)
    Hayır → Johnson Dönüşümü Dene (SU/SB/SL)
    ↓
    Evet → Johnson ile capability
    Hayır → Non-Parametric / Percentile Yöntemi
    ↓
Sonuç: distribution_fit = "normal" | "boxcox" | "johnson" | "non_normal_<name>"
```

### 2.2 Anderson-Darling Testi
- **Test istatistiği:** A² = -N - (1/N) Σ(2i-1)[ln F(xᵢ) + ln(1-F(x_{N+1-i}))]
- **p-değeri** hesaplanır (Montgomery Table / approx formül).
- **Karar:** p < 0.05 → H₀ (normal) reddedilir.

### 2.3 Box-Cox Dönüşümü
- y(λ) = (x^λ - 1)/λ  (λ ≠ 0),  ln(x)  (λ = 0)
- λ, maksimum likelihood / normalite maksimize edecek şekilde aranır (genelde -2..2 arası).
- Sadece **pozitif veri** için (x > 0). Negatif/sıfır veri varsa kaydırma (shift) uygulanır.

### 2.4 Johnson Dönüşümü
- Üç sistem: SU (sınırsız), SB (sınırlı), SL (lognormal).
- Daha esnek, Box-Cox çalışmazsa denenir.

### 2.5 Non-Normal Capability (Percentil Yöntemi — ISO 22514-3)
- Verinin ampirik 0.135. ve 99.865. percentilleri (≈ ±3σ karşılığı) bulunur.
- `Cp_nonnormal = (USL - LSL) / (P99.865 - P0.135)`
- `Cpk_nonnormal = min( (USL - P50) / (P99.865 - P50), (P50 - LSL) / (P50 - P0.135) )`
- **Çıktıda:** `distribution_fit = "non_normal_percentile"` (veya fitted dağılım adı: "weibull", "lognormal", "gamma", vb.)

---

## 3. Yorum Eşikleri (AIAG / VDA / Otomotiv / Medikal Uyumlu)

| İndeks Aralığı | Yorum | Otomotiv (IATF 16949) | Medikal (ISO 13485) | Genel Üretim |
|----------------|-------|----------------------|---------------------|--------------|
| Cpk < 1.00 | **Yetersiz (Inadequate)** | ❌ Kabul edilemez | ❌ Kabul edilemez | ❌ İyileştirme zorunlu |
| 1.00 ≤ Cpk < 1.33 | **Marjinal (Marginal)** | ⚠️ İyileştirme gerekli | ✅ Minimum kabul | ⚠️ İzleme |
| 1.33 ≤ Cpk < 1.67 | **Yeterli (Adequate)** | ⚠️ Hedef: 1.67 | ✅ Kabul edilebilir | ✅ İyi |
| Cpk ≥ 1.67 | **İyi / Üstün (Capable/Excellent)** | ✅ Hedef karşılandı | ✅ Üstün | ✅ Mükemmel |

**Varsayılan Hedefler (Yapılandırılabilir):**
- `cpk_target_automotive = 1.67`
- `cpk_target_medical = 1.33`
- `cpk_target_general = 1.33`

**AIAG/VDA Terminoloji Notu:**
- AIAG SPC: "Process Capability" = Cp/Cpk (within-sigma)
- AIAG/VDA FMEA: "Process Performance" = Pp/Ppk (overall-sigma)
- **VDA:** "Cpk" terimi "Ppk" anlamında yanlış kullanılabilir. **Dokümantasyonda:** "Cpk (within)" ve "Ppk (overall)" net ayrımı yapılmalı.

---

## 4. Cpk İçin Alt Güven Sınırı (Confidence Limit)

### 4.1 Neden?
Cpk bir tahmindir. Örneklem büyüklüğü küçüldükçe belirsizlik artar. **Alt güven sınırı (LCL)** raporlanmalıdır.

### 4.2 Formül (Bölüş Yöntemi — Approximate, AIAG/ISO uyumlu)

**Bölüş (Ratio) Dağılımı Yaklaşımı:**
- Cpk ≈ Cpu veya Cpl (küçük olan taraf)
- Tek taraflı güven aralığı için: `Cpk_lower = Cpk × √(χ²_{1-α, df} / df)` — **YANLIŞ** (bu Cp içindir).

**Doğru Yaklaşım (Non-central t / Bootstrap / Approximate):**
AIAG ve literatürde yaygın **yaklaşık formül** (Chou & Owen, 1989; Bissell, 1990):

```
df = N - 1  (N = toplam gözlem sayısı, alt grup yoksa; alt grup varsa N = m×n)
α = 0.05 (one-sided %95 güven)

Cpk_lower ≈ Cpk - Z_{1-α} × √( (1/(9N)) + (Cpk²/(2N)) )
```
veya daha basit **Bootstrap %95 alt sınır** (1000-2000 resample) — **V1'de: Bootstrap zorunlu** (deterministik seed ile).

**V1 Zorunlu Çıktı:** `cpk_lower_confidence` (float, 2 ondalık) + `confidence_level = 0.95` + `method = "bootstrap"` veya `"approximate"`.

### 4.3 Türkçe Yorum Şablonu
```
Cpk = {cpk:.2f} (Alt %95 Güven Sınırı = {cpk_lower:.2f}). 
{cpk_lower >= target ? "Hedef güvenle karşılanıyor." : "Hedef güvenle karşılanmıyor — daha fazla veri/iyileştirme gerekli."}
```

---

## 5. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| **σ_within = 0 (sabit veri)** | Cp/Cpk/Cpm = `Infinity` (veya `null` + uyarı). PPM Expected = 0. Uyarı: "Süreç varyansı sıfır — ölçüm sistemi/hassasiyet kontrol edilmeli." |
| **USL < LSL** | Hata fırlat: "USL must be greater than LSL". |
| **Tek taraflı spec (sadece USL veya LSL)** | Cp = null, Pp = null. Cpk/Ppk/Cpm tek taraflı formülle hesaplanır. Çıktıda `spec_type = "upper_only" | "lower_only" | "two_sided"`. |
| **Çok küçük alt grup / az veri (N < 30)** | Cpk hesaplanır ama `cpk_lower_confidence` çok geniş olur. Uyarı: "Veri yetersiz (N={N}), güven sınırı geniş — en az 30 gözlem önerilir (AIAG: 100+)." |
| **Normallik reddedildi, dönüşüm başarısız** | `distribution_fit = "non_normal_<method>"`. Capability percentil yöntemiyle hesaplanır. Standart Cp/Cpk **raporlanmaz** (veya `null` + açıklama). |
| **Hedef (T) spec aralığı dışında** | Cpm hesaplanabilir ama yorum: "Hedef spesifikasyon limitleri dışında — tasarım gözden geçirilmeli." |
| **Ppk > Cpk** | Normalde Ppk ≤ Cpk olmalıdır (overall ≥ within). Tersi olursa: "Ppk > Cpk beklenmedik — alt grup yapısı / örnekleme stratejisi kontrol edilmeli." |

---

## 6. Çıktı Şeması

```typescript
interface CapabilityOutput {
  // Spec bilgileri
  spec: {
    usl: number | null;
    lsl: number | null;
    target: number | null;
    spec_type: "two_sided" | "upper_only" | "lower_only";
  };
  
  // Sigma tahminleri
  sigma: {
    within: number;      // R̄/d2 veya S̄/c4
    overall: number;     // örneklem std sapması
    within_method: "Rbar_d2" | "Sbar_c4";
    n_subgroups: number;
    subgroup_size: number;        // sabit n
    subgroup_sizes: number[];     // değişken n
  };
  
  // Normallik
  normality: {
    test: "anderson_darling";
    statistic: number;
    p_value: number;
    is_normal: boolean;           // p >= 0.05
    transformation: "none" | "boxcox" | "johnson" | "none_failed";
    boxcox_lambda?: number;
    johnson_type?: "SU" | "SB" | "SL";
    distribution_fit: "normal" | "boxcox" | "johnson" | "non_normal_percentile" | "non_normal_weibull" | "non_normal_lognormal" | "non_normal_gamma";
  };
  
  // Yeterlilik indeksleri
  indices: {
    cp: number | null;
    cpk: number | null;
    pp: number | null;
    ppk: number | null;
    cpm: number | null;
    cpu?: number;    // (USL - X̄) / (3σ)
    cpl?: number;    // (X̄ - LSL) / (3σ)
    cpk_lower_confidence: number | null;   // %95 alt güven sınırı
    confidence_level: number;               // 0.95
    confidence_method: "bootstrap" | "approximate";
  };
  
  // PPM / Verim
  ppm: {
    expected: number;       // normal varsayımıyla
    observed: number;       // veri sayımından
    yield_percent: number;  // %
    dpmo: number;
  };
  
  // Yorum
  assessment: {
    automotive: "inadequate" | "marginal" | "adequate" | "excellent";
    medical: "inadequate" | "marginal" | "adequate" | "excellent";
    general: "inadequate" | "marginal" | "adequate" | "excellent";
    target_used: number;
    message_tr: string;
  };
  
  // Ham veri özeti
  summary: {
    n_total: number;
    mean: number;
    min: number;
    max: number;
  };
}
```

---

## 7. Türkçe Yorum Şablonları (Koşullu Varyantlar)

```typescript
function generateCapabilityComment(cap: CapabilityOutput): string {
  const { indices, assessment, normality, spec } = cap;
  const cpk = indices.cpk;
  const cpk_lcl = indices.cpk_lower_confidence;
  const target = assessment.target_used;
  
  let msg = `Süreç Yeterliliği Raporu\n`;
  msg += `Spec: `;
  if (spec.spec_type === "two_sided") {
    msg += `LSL=${spec.lsl}, USL=${spec.usl}, Hedef=${spec.target}\n`;
  } else if (spec.spec_type === "upper_only") {
    msg += `USL=${spec.usl} (tek taraflı üst)\n`;
  } else {
    msg += `LSL=${spec.lsl} (tek taraflı alt)\n`;
  }
  
  msg += `Sigma (within): ${cap.sigma.within.toFixed(4)}, Sigma (overall): ${cap.sigma.overall.toFixed(4)}\n`;
  msg += `Normallik: ${normality.is_normal ? "Normal (AD p=" + normality.p_value.toFixed(4) + ")" : "Normal DEĞİL (AD p=" + normality.p_value.toFixed(4) + ") → " + normality.distribution_fit}\n`;
  
  msg += `\nİndeksler:\n`;
  if (indices.cp !== null) msg += `Cp = ${indices.cp.toFixed(3)}\n`;
  msg += `Cpk = ${cpk?.toFixed(3) ?? "N/A (tek taraflı)"} `;
  if (cpk_lcl !== null) msg += `(Alt %95 GS = ${cpk_lcl.toFixed(3)})`;
  msg += `\n`;
  if (indices.pp !== null) msg += `Pp = ${indices.pp.toFixed(3)}\n`;
  msg += `Ppk = ${indices.ppk?.toFixed(3) ?? "N/A"}\n`;
  if (indices.cpm !== null) msg += `Cpm = ${indices.cpm.toFixed(3)}\n`;
  
  msg += `\nPPM Beklenen: ${cap.ppm.expected.toFixed(0)}, Gözlenen: ${cap.ppm.observed.toFixed(0)}, Verim: ${cap.ppm.yield_percent.toFixed(2)}%\n`;
  
  msg += `\nDeğerlendirme:\n`;
  msg += `Otomotiv (hedef ${target}): ${assessment.automotive.toUpperCase()}\n`;
  msg += `Medikal (hedef 1.33): ${assessment.medical.toUpperCase()}\n`;
  msg += `Genel (hedef 1.33): ${assessment.general.toUpperCase()}\n`;
  
  // Detaylı Cpk yorumu
  if (cpk !== null) {
    if (cpk < 1.00) {
      msg += `\n⚠️ Cpk < 1.00 — Süreç YETERSİZ. Kusur oranı çok yüksek. Acil iyileştirme gerekli.`;
    } else if (cpk < 1.33) {
      msg += `\n⚠️ 1.00 ≤ Cpk < 1.33 — MARJİNAL. Otomotiv için yetersiz, medikal/genel için minimum. İyileştirme planı yapılmalı.`;
    } else if (cpk < 1.67) {
      msg += `\n✅ 1.33 ≤ Cpk < 1.67 — YETERLİ. Medikal/genel hedefleri karşılanıyor. Otomotiv hedefi (1.67) için iyileştirme fırsatı var.`;
    } else {
      msg += `\n✅ Cpk ≥ 1.67 — İYİ/ÜSTÜN. Otomotiv hedefleri karşılanıyor.`;
    }
    
    if (cpk_lcl !== null && cpk_lcl < target) {
      msg += `\n⚠️ Alt güven sınırı (${cpk_lcl.toFixed(2)}) hedefin (${target}) ALTINDA — güvenle hedef sağlanamıyor.`;
    }
  }
  
  if (!normality.is_normal) {
    msg += `\nℹ️ Veri normal dağılım göstermiyor. ${normality.transformation !== "none_failed" ? normality.transformation + " dönüşümü uygulandı." : "Non-parametric (percentil) yöntem kullanıldı."} Sonuçlar dikkatle yorumlanmalı.`;
  }
  
  return msg;
}
```

---

## 8. Hesaplama Sırası (Implementation Order)

```python
def calculate_capability(data: List[float], usl: float, lsl: float, target: float,
                         subgroup_size: int = 1, subgroup_sizes: List[int] = None) -> CapabilityOutput:
    
    # 1. Temel istatistikler
    N = len(data)
    mean = np.mean(data)
    sigma_overall = np.std(data, ddof=1)  # n-1
    
    # 2. Within-sigma (alt grup varsa)
    if subgroup_size > 1 and subgroup_sizes:
        # Xbar-R veya Xbar-S verisi varsa R̄/S̄ verilmeli
        # Bu fonksiyon sadece ham veri alırsa, alt grup yapısına göre R̄/S̄ hesapla
        pass
    else:
        # I-MR verisi: MR̄/d2
        mr = np.abs(np.diff(data))
        mr_bar = np.mean(mr)
        sigma_within = mr_bar / 1.128  # d2(2)
    
    # 3. Normallik testi
    ad_stat, p_value = anderson_darling_test(data)
    is_normal = p_value >= 0.05
    
    # 4. Normal değilse dönüşüm dene
    transformation = "none"
    distribution_fit = "normal"
    work_data = data
    
    if not is_normal:
        # Box-Cox
        lambda_opt, transformed = boxcox_transform(data)
        ad_stat_t, p_t = anderson_darling_test(transformed)
        if p_t >= 0.05:
            transformation = "boxcox"
            distribution_fit = "boxcox"
            work_data = transformed
        else:
            # Johnson
            j_type, transformed_j = johnson_transform(data)
            ad_stat_j, p_j = anderson_darling_test(transformed_j)
            if p_j >= 0.05:
                transformation = "johnson"
                distribution_fit = "johnson"
                work_data = transformed_j
            else:
                transformation = "none_failed"
                distribution_fit = "non_normal_percentile"
                work_data = data  # orijinal veride percentil yöntemi
    
    # 5. Sigma_within yeniden hesapla (dönüşümlü veride)
    if transformation != "none" and transformation != "none_failed":
        # dönüşümlü veride within-sigma
        if subgroup_size > 1:
            # R̄/d2 veya S̄/c4
            pass
        else:
            mr_t = np.abs(np.diff(work_data))
            sigma_within = np.mean(mr_t) / 1.128
    else:
        # orijinal sigma_within zaten var
        pass
    
    # 6. İndeksler hesapla
    if spec_type == "two_sided":
        cp = (usl - lsl) / (6 * sigma_within)
        cpu = (usl - mean) / (3 * sigma_within)
        cpl = (mean - lsl) / (3 * sigma_within)
        cpk = min(cpu, cpl)
        pp = (usl - lsl) / (6 * sigma_overall)
        ppk = min((usl - mean) / (3 * sigma_overall), (mean - lsl) / (3 * sigma_overall))
        cpm = (usl - lsl) / (6 * np.sqrt(sigma_within**2 + (mean - target)**2))
    else:
        # tek taraflı
        cp = None; pp = None
        if usl is not None:
            cpk = (usl - mean) / (3 * sigma_within)
            ppk = (usl - mean) / (3 * sigma_overall)
            cpm = (usl - target) / (3 * np.sqrt(sigma_within**2 + (mean - target)**2))
        else:
            cpk = (mean - lsl) / (3 * sigma_within)
            ppk = (mean - lsl) / (3 * sigma_overall)
            cpm = (target - lsl) / (3 * np.sqrt(sigma_within**2 + (mean - target)**2))
    
    # 7. Cpk alt güven sınırı (Bootstrap)
    cpk_lcl = bootstrap_cpk_lower_ci(data, usl, lsl, target, sigma_within, n_bootstrap=2000, alpha=0.05)
    
    # 8. PPM
    if is_normal or transformation != "none_failed":
        # normal veya dönüşümlü normal
        from scipy.stats import norm
        if spec_type == "two_sided":
            ppm_exp = 1e6 * (norm.cdf((lsl - mean)/sigma_within) + 1 - norm.cdf((usl - mean)/sigma_within))
        elif usl is not None:
            ppm_exp = 1e6 * (1 - norm.cdf((usl - mean)/sigma_within))
        else:
            ppm_exp = 1e6 * norm.cdf((lsl - mean)/sigma_within)
    else:
        # non-normal: percentil yöntemi
        p0135 = np.percentile(data, 0.135)
        p99865 = np.percentile(data, 99.865)
        ppm_exp = 1e6 * ((data < lsl).sum() + (data > usl).sum()) / N  # fallback observed
    
    ppm_obs = 1e6 * ((np.array(data) < lsl).sum() + (np.array(data) > usl).sum()) / N
    yield_pct = (1 - ppm_exp / 1e6) * 100
    
    # 9. Değerlendirme
    automotive = assess(cpk, 1.67)
    medical = assess(cpk, 1.33)
    general = assess(cpk, 1.33)
    
    # 10. Çıktı nesnesi oluştur
    return CapabilityOutput(...)
```

---

## 9. Referanslar

- AIAG Statistical Process Control (SPC) Reference Manual, 2nd Edition, 2005 — Section 4: Process Capability Analysis
- Montgomery, D.C. (2019). *Introduction to Statistical Quality Control*, 8th Ed. Wiley — Ch. 8: Process Capability Analysis
- ISO 22514-2:2017 — Statistical methods in process management — Part 2: Process capability and performance
- ISO 22514-3:2020 — Part 3: Process capability for non-normal distributions
- ISO 22514-4:2016 — Part 4: Process capability for multivariate processes
- ISO 7870-2:2013 — Control charts — Part 2: Shewhart control charts (Annex on capability)
- NIST/SEMATECH e-Handbook, Section 6.5 — Process Capability
- Chou, Y.M., Owen, D.B. (1989). "Confidence Intervals for the Process Capability Index Cp." *J. Quality Technology*.
- Bissell, A.F. (1990). "How Reliable is Your Capability Index?" *Applied Statistics*.
- AIAG/VDA FMEA Handbook, 1st Ed. (2019) — Terminology alignment (Capability vs Performance)

---

## 10. Değişiklik Geçmişi

| Sürüm | Tarih | Açıklama |
|-------|-------|----------|
| 1.0 | 2026-11-28 | İlk taslak — Cp/Cpk/Pp/Ppk/Cpm formülleri, within/overall sigma ayrımı, normallik akışı (AD→Box-Cox→Johnson→Percentile), PPM/DPMO, yorum eşikleri (AIAG/VDA), Cpk alt güven sınırı (bootstrap), kenar durumlar, çıktı şeması, Türkçe şablonlar |
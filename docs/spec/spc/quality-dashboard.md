# Kalite Panosu (Quality Dashboard) Spesifikasyonu

**Dosya:** `quality-dashboard.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Referans:** Minitab "Sixpack" konsepti (adını KULLANMAYIZ), AIAG SPC, ISO 22514, Montgomery Ch. 7

> **ÖNEMLİ:** Minitab'in "Sixpack" adını **KULLANMAYIZ**. Kendi adımız: **"Kalite Panosu"**.  
> Bu tek ekran, bir süreç/özellik için **tüm karar verici bilgileri** bir arada sunar.

---

## 1. Bileşenler (6 Ana Bileşen)

| # | Bileşen | Açıklama | Veri Kaynağı |
|---|---------|----------|--------------|
| 1 | **Kontrol Kartı** | Seçili kart tipi (I-MR, X̄-R, X̄-S, P, NP, C, U) — son veriyle güncel | `control-charts.md` output |
| 2 | **Yeterlilik Özeti** | Cp, Cpk, Pp, Ppk, Cpm, PPM, % Verim, alt güven sınırı | `capability.md` output |
| 3 | **Histogram + Spec Limitleri** | Frekans histogramı, USL/LSL/T çizgileri, normal eğri örtüsü (varsa) | Ham veri + spec |
| 4 | **Normallik Olasılık Grafiği (Q-Q Plot)** | Nokta grafiği: teorik kuantil vs gözlem kuantil, referans çizgisi, güven bandı | `capability.md` normality output |
| 5 | **Son 25 Gözlem Trendi** | Zaman sırasına göre son 25 (veya ayarlanabilir) gözlem, merkez çizgisi, trend çizgisi | Ham veri (timestamp sıralı) |
| 6 | **Karar Kutusu** | Kural tabanlı otomatik karar: Kararlı+Yeterli / Kararlı+Yetersiz / Kararsız | `run-rules.md` + `capability.md` |

---

## 2. Düzen (Layout) — Tek Ekran

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  KALİTE PANOSU — [Özellik Adı] — [Parça No] — [Tarih Aralığı]              │
├─────────────────────┬─────────────────────┬─────────────────────────────────┤
│                     │                     │                                 │
│   1. KONTROL KARTI  │  2. YETERLİLİK      │  3. HİSTOGRAM + SPEC            │
│   (Yarı genişlik)   │     ÖZETİ           │     (Yarı genişlik)             │
│                     │   (Yarı genişlik)   │                                 │
│   [I-MR / X̄-R /    │   Cp: 1.45          │   [Histogram çubuğu]            │
│    X̄-S / P / NP    │   Cpk: 1.32 ▼       │   ┃ USL ┃                       │
│    / C / U]         │   Pp: 1.38          │   ┃ LSL ┃                       │
│                     │   Ppk: 1.25         │   ┃  T  ┃                       │
│   CL ─────────────  │   Cpm: 1.28         │   ━━━━━━━━━━━━━━━━━━            │
│   UCL ══════════   │   PPM Exp: 4,200    │   Normal eğri (şeffaf)          │
│   LCL ══════════   │   PPM Obs: 3,800    │                                 │
│   ●●●○○●●○○○○     │   Verim: 99.58%     │   [Alt panel: P/NP/C/U için]    │
│   ▲ Kural 1       │   Cpk Alt GS: 1.18  │    Bar chart: kategoriler       │
│                     │                     │                                 │
├─────────────────────┼─────────────────────┼─────────────────────────────────┤
│                     │                     │                                 │
│   4. NORMALLIK      │   5. SON 25 GÖZLEM  │   6. KARAR KUTUSU               │
│   Olasılık Grafiği  │   TRENDİ            │   (Yüksek görünürlük)           │
│   (Q-Q Plot)        │                     │                                 │
│                     │   [Zaman serisi]    │   ┌─────────────────────────┐   │
│   ●●●●●●●●●●●●●●   │   ──────────────    │   │ 🟢 SÜREÇ KARARLI        │   │
│   ━━━ Referans     │   CL ────────────   │   │ 🟢 SÜREÇ YETERLİ        │   │
│   ━━ ━ ━ Güven     │   ▲ Trend +0.02/pt  │   │ ✅ KARAR: STABLE_       │   │
│   bandı            │   ● Nokta 23: K1    │   │    CAPABLE              │   │
│                     │                     │   └─────────────────────────┘   │
│   p = 0.234       │                     │                                 │
│   Normal kabul    │                     │   Butonlar:                     │
│                     │                     │   [Detaylı Rapor] [Dışa Aktar] │
└─────────────────────┴─────────────────────┴─────────────────────────────────┘
```

**Not:** Masaüstü: 3x2 grid. Mobil/Tablet: dikey yığılma (stack), karar kutusu her zaman en üstte veya en altta sabit.

---

## 3. Bileşen Detayları

### 3.1 Kontrol Kartı (Bileşen 1)
- **Girdi:** `ControlChartOutput` (bkz. `control-charts.md`)
- **Gösterim:** Seçili kart tipi (default: veri yapısına göre otomatik: n=1→IMR, n=2..10→X̄-R, n>10→X̄-S, nitelik→P/NP/C/U)
- **Etkileşim:** 
  - Hover: Nokta değeri, indeks, ihlal bilgisi
  - Tıklama: Nokta detayı (alt panelde)
  - Aşama (stage) seçici: Dropdown ile aşama değiştirme
- **İhlal İşaretleme:** `run-rules.md`'deki `violations` dizisinden — kırmızı/turuncu nokta, kural numarası etiketi

### 3.2 Yeterlilik Özeti (Bileşen 2)
- **Girdi:** `CapabilityOutput` (bkz. `capability.md`)
- **Gösterim:** Kart grid'i (2x3 veya 3x2)
- **Renk Kodlama:**
  - Cpk ≥ hedef: 🟢 Yeşil
  - 1.33 ≤ Cpk < hedef: 🟡 Sarı
  - 1.00 ≤ Cpk < 1.33: 🟠 Turuncu
  - Cpk < 1.00: 🔴 Kırmızı
- **Tooltip:** Her indeks için formül, sigma kaynağı, güven sınırı

### 3.3 Histogram + Spec Limitleri (Bileşen 3)
- **Girdi:** Ham veri dizisi + `spec` (USL, LSL, T)
- **Bin Sayısı:** Sturges / Freedman-Diaconis / Rice kuralı (default: Sturges = 1 + log₂(N))
- **Eğri Örtüsü:** Eğer `normality.is_normal == true` → Normal PDF (μ=X̄, σ=σ_within) şeffaf çizgi
- **Çizgiler:**
  - USL: 🔴 Kırmızı kesik çizgi, etiket "USL = xxx"
  - LSL: 🔴 Kırmızı kesik çizgi, etiket "LSL = xxx"
  - Target: 🟢 Yeşil noktalı çizgi, etiket "Hedef = xxx"
  - Mean: 🔵 Mavi düz çizgi, etiket "Ort = xxx"
- **Yüksekliği:** Frekans (sayım) VEYA Yoğunluk (density) — toggle ile

### 3.4 Normallik Olasılık Grafiği / Q-Q Plot (Bileşen 4)
- **Girdi:** Ham veri + `normality` output
- **Eksenler:**
  - X: Teorik normal kuantiller (Φ⁻¹((i-0.5)/N))
  - Y: Sıralı gözlem değerleri
- **Referans Çizgisi:** (Q1, Q3) quartillerinden geçen doğru (robust fit)
- **Güven Bandı:** %95 güven aralığı (bootstrapped veya normal teorik)
- **Etiket:** `p = {p_value:.3f}` — p ≥ 0.05 → "Normal kabul", p < 0.05 → "Normal DEĞİL"
- **Dönüşüm Bilgisi:** `transformation != "none"` ise "Box-Cox (λ=...) / Johnson (SU) dönüşümlü veri gösteriliyor" notu

### 3.5 Son 25 Gözlem Trendi (Bileşen 5)
- **Girdi:** Zaman damgalı veri (timestamp, value) — en son 25 (config: `trend_window = 25`)
- **Gösterim:** Zaman serisi çizgisi
- **Çizgiler:**
  - Merkez çizgisi (CL) — kontrol kartından
  - Trend çizgisi (lineer regresyon: y = a + b×t) — eğim b ve p-değeri
  - UCL/LCL (opsiyonel, hafif renk)
- **İşaretler:** Nelson kuralı ihlali olan noktalar (kırmızı/turuncu)
- **Tooltip:** Zaman, değer, ihlal kuralı (varsa)
- **Özet Metin:** "Son 25 gözlem: Trend {artan/azalan/yatay} (eğim={b:.4f}, p={p_trend:.3f}). {ihlal_sayısı} ihlal."

### 3.6 Karar Kutusu (Bileşen 6) — **EN KRİTİK BİLEŞEN**

#### 3.6.1 Karar Mantığı (Kural Tabanlı)

```
GİRDİ:
  - process_stable: boolean  (run_rules.summary.process_stable)
  - process_capable: boolean (capability.indices.cpk >= target)
  - target: number           (config: automotive=1.67, medical=1.33, general=1.33)

MANTIK:
  IF NOT process_stable:
      decision = "UNSTABLE"
      decision_tr = "KARARSIZ — Yeterlilik hesaplanamaz"
      icon = "🔴"
      color = "red"
      actions = ["Özel nedenleri araştırın", "Kontrol kartı ihlallerini giderin", "Süreç kararlı hale gelene kadar yeterlilik hesaplanmamalıdır"]
  
  ELSE IF process_stable AND process_capable:
      decision = "STABLE_CAPABLE"
      decision_tr = "KARARLI VE YETERLİ"
      icon = "🟢"
      color = "green"
      actions = ["Süreç kontrol altındadır", "Mevcut durumu koruyun", "Periyodik izleme yeterli"]
  
  ELSE:  # process_stable AND NOT process_capable
      decision = "STABLE_NOT_CAPABLE"
      decision_tr = "KARARLI AMA YETERSİZ"
      icon = "🟡"
      color = "amber"
      actions = ["Süreç kararlı ama spec karşılanmıyor", "Süreç iyileştirme projesini başlatın (Six Sigma DMAIC)", "Merkez kayması (Cpk << Cp) mı, varyans mı? → Cp/Cpk karşılaştır"]
```

#### 3.6.2 Çıktı Şeması (Karar Kutusu)

```typescript
interface DecisionBoxOutput {
  process_stable: boolean;
  process_capable: boolean;
  target_used: number;
  cpk_value: number | null;
  cpk_lower_confidence: number | null;
  
  decision: "STABLE_CAPABLE" | "STABLE_NOT_CAPABLE" | "UNSTABLE";
  decision_tr: string;           // Türkçe: "KARARLI VE YETERLİ" / "KARARLI AMA YETERSİZ" / "KARARSIZ — Yeterlilik hesaplanamaz"
  icon: "🟢" | "🟡" | "🔴";
  color: "green" | "amber" | "red";
  
  violations_summary: {
    critical_count: number;
    warning_count: number;
    triggered_rules: number[];
  };
  
  capability_summary: {
    cp: number | null;
    cpk: number | null;
    ppk: number | null;
    ppm_expected: number;
  };
  
  recommended_actions: string[];  // Yukarıdaki actions dizisi
  
  // Meta
  generated_at: string;  // ISO 8601
  data_range: { start: string; end: string; count: number };
}
```

#### 3.6.3 Görsel Tasarım Kuralları
- **Yüksek Kontrast:** Renk körü dostu (icon + metin + şekil)
- **Animasyon:** Karar değişiminde 300ms fade
- **Loglama:** Her karar değişimi audit log'a yazılır (kim, ne zaman, hangi veri ile)

---

## 4. Veri Akışı ve Hesaplama Sırası

```python
def generate_quality_dashboard(
    data: List[Dict],           # {timestamp, value, subgroup_id?, stage?, defect_count?, area?}
    spec: Spec,                 # {usl, lsl, target}
    chart_type: str = "auto",   # "auto" | "IMR" | "XBAR_R" | ...
    target_profile: str = "general",  # "automotive" | "medical" | "general"
    trend_window: int = 25
) -> QualityDashboardOutput:
    
    # 1. Veri hazırlığı
    sorted_data = sort_by_timestamp(data)
    values = [d['value'] for d in sorted_data]
    timestamps = [d['timestamp'] for d in sorted_data]
    subgroups = extract_subgroups(sorted_data)  # chart_type'a göre
    
    # 2. Kontrol kartı hesapla
    chart_output = calculate_control_chart(values, subgroups, chart_type)
    
    # 3. Koşu kuralları kontrol et
    run_rules_output = check_nelson_rules(
        chart_output.overall.points,  # veya X̄/I noktaları
        chart_output.overall.cl,
        chart_output.overall.ucl,
        chart_output.overall.lcl,
        chart_output.overall.sigma_within,
        chart_type
    )
    
    # 4. Yeterlilik hesapla (SADECE süreç kararlıysa)
    if run_rules_output.summary.process_stable:
        cap_output = calculate_capability(values, spec.usl, spec.lsl, spec.target, 
                                          subgroup_size=subgroups.size)
    else:
        cap_output = CapabilityOutput(
            indices={cpk: null, ppk: null, ...},
            assessment={message_tr: "Süreç kararsız — yeterlilik hesaplanmadı"}
        )
    
    # 5. Histogram verisi
    hist_data = compute_histogram(values, spec)
    
    # 6. Q-Q plot verisi
    qq_data = compute_qq_plot(values)
    
    # 7. Son 25 gözlem trendi
    trend_data = compute_trend(values[-trend_window:], timestamps[-trend_window:])
    
    # 8. Karar kutusu
    target = TARGETS[target_profile]  # 1.67 / 1.33 / 1.33
    decision = build_decision_box(run_rules_output, cap_output, target)
    
    # 9. Birleşik çıktı
    return QualityDashboardOutput(
        chart=chart_output,
        capability=cap_output,
        run_rules=run_rules_output,
        histogram=hist_data,
        qq_plot=qq_data,
        trend=trend_data,
        decision=decision,
        meta={
            "feature_name": spec.feature_name,
            "part_number": spec.part_number,
            "generated_at": now_iso(),
            "data_count": len(values),
            "date_range": {"start": timestamps[0], "end": timestamps[-1]}
        }
    )
```

---

## 5. Türkçe Yorum Şablonu (Pano Başlığı Altı Özet)

```typescript
function generateDashboardSummary(dashboard: QualityDashboardOutput): string {
  const { decision, capability, chart, run_rules } = dashboard;
  
  let msg = `📊 **Kalite Panosu Özeti**\n\n`;
  msg += `**Karar:** ${decision.icon} **${decision.decision_tr}**\n\n`;
  
  if (decision.decision === "UNSTABLE") {
    msg += `⚠️ Süreç **kararsız**. ${run_rules.summary.critical_count} kritik, ${run_rules.summary.warning_count} uyarı ihlal.\n`;
    msg += `İhlal edilen kurallar: ${run_rules.summary.rules_triggered.map(r => `Kural ${r}`).join(", ")}\n`;
    msg += `Önce özel nedenler giderilmeli. Yeterlilik hesaplanmadı.\n`;
  } else {
    msg += `✅ Süreç **kararlı** (Nelson/WE ihlali yok).\n`;
    msg += `Cpk = ${capability.indices.cpk?.toFixed(2) ?? "N/A"} `;
    if (capability.indices.cpk_lower_confidence) {
      msg += `(Alt %95 GS = ${capability.indices.cpk_lower_confidence.toFixed(2)}) `;
    }
    msg += `— Hedef: ${decision.target_used}\n`;
    msg += `PPM Beklenen: ${capability.ppm.expected.toFixed(0)}, Verim: ${capability.ppm.yield_percent.toFixed(2)}%\n`;
    
    if (decision.decision === "STABLE_NOT_CAPABLE") {
      msg += `\n🔧 **Aksiyon:** Süreç iyileştirme gerekli. `;
      if (capability.indices.cp && capability.indices.cpk) {
        const diff = capability.indices.cp - capability.indices.cpk;
        if (diff > 0.3) {
          msg += `Cp (${capability.indices.cp.toFixed(2)}) ≫ Cpk (${capability.indices.cpk.toFixed(2)}) → **Merkez kayması** baskın. Hedefe oturtma odaklı.`;
        } else {
          msg += `Cp ≈ Cpk → **Varyans azaltma** odaklı.`;
        }
      }
    }
  }
  
  msg += `\n\n📈 Son 25 gözlem: ${dashboard.trend.summary_tr}\n`;
  msg += `📊 Normallik: ${dashboard.capability.normality.is_normal ? "Normal" : "Normal DEĞİL (" + dashboard.capability.normality.distribution_fit + ")"} (p=${dashboard.capability.normality.p_value.toFixed(3)})\n`;
  
  return msg;
}
```

---

## 6. Yapılandırma (Config)

```json
{
  "quality_dashboard": {
    "trend_window": 25,
    "histogram_bins": "sturges",
    "default_target_profile": "general",
    "targets": {
      "automotive": 1.67,
      "medical": 1.33,
      "general": 1.33
    },
    "decision_box": {
      "show_confidence_limit": true,
      "confidence_level": 0.95,
      "require_stable_for_capability": true
    },
    "visual": {
      "color_blind_safe": true,
      "show_icons": true,
      "animate_transitions": true
    }
  }
}
```

---

## 7. Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| **Veri < 25 gözlem** | Trend penceresi = mevcut veri sayısı. Uyarı: "Trend penceresi {N} gözlem (25 önerilir)." |
| **Süreç kararsız (UNSTABLE)** | Yeterlilik bileşeni "Hesaplanmadı" grili gösterilir. Karar kutusu 🔴 KARARSIZ. |
| **Tek taraflı spec** | Histogram'da sadece USL veya LSL çizgisi. Cpk tek taraflı. |
| **σ = 0 (sabit veri)** | Histogram tek çubuk. Normal eğri çizilmez. Cpk = Infinity. Uyarı banner'ı. |
| **Aşama (stage) var** | Kontrol kartı aşama seçici gösterir. Yeterlilik: tüm veriyle VEYA seçili aşamayla (toggle). |
| **Normallik reddedildi** | Q-Q plot'ta referans çizgisi saptırılmış. Histogram'da normal eğri KULLANILMAZ (veya şeffaf + "normal değil" etiketi). Yeterlilik non-normal yöntemiyle. |

---

## 8. API Sözleşmesi (Frontend ↔ Backend)

```typescript
// Request
interface DashboardRequest {
  feature_id: string;
  date_range: { start: string; end: string };
  chart_type?: "auto" | "IMR" | "XBAR_R" | "XBAR_S" | "P" | "NP" | "C" | "U";
  target_profile?: "automotive" | "medical" | "general";
  stage_id?: string;           // Belirli aşama için filtre
  trend_window?: number;       // default 25
}

// Response
interface QualityDashboardResponse {
  chart: ControlChartOutput;
  capability: CapabilityOutput;
  run_rules: RunRulesOutput;
  histogram: HistogramData;
  qq_plot: QQPlotData;
  trend: TrendData;
  decision: DecisionBoxOutput;
  meta: DashboardMeta;
}

interface HistogramData {
  bins: { start: number; end: number; count: number; density: number }[];
  normal_curve?: { x: number; y: number }[];  // sadece normalse
  spec_lines: { usl?: number; lsl?: number; target?: number; mean: number };
}

interface QQPlotData {
  points: { theoretical: number; observed: number }[];
  reference_line: { slope: number; intercept: number };
  confidence_band: { theoretical: number; lower: number; upper: number }[];
  ad_p_value: number;
  is_normal: boolean;
}

interface TrendData {
  points: { timestamp: string; value: number; violation_rules: number[] }[];
  center_line: number;
  trend_line: { slope: number; intercept: number; p_value: number; r_squared: number };
  ucl?: number; lcl?: number;
  summary_tr: string;
}
```

---

## 9. Referanslar

- Minitab Statistical Software — "Capability Sixpack" (konsept referansı, ad KULLANILMAZ)
- AIAG SPC Reference Manual, 2nd Ed. — Section 5: Process Capability Studies
- ISO 22514-2:2017 — Statistical methods in process management — Capability
- Montgomery, D.C. (2019). *Introduction to Statistical Quality Control*, 8th Ed. — Ch. 7: Process Capability Analysis
- NIST/SEMATECH e-Handbook, Section 6.5 — Process Capability

---

## 10. Değişiklik Geçmişi

| Sürüm | Tarih | Açıklama |
|-------|-------|----------|
| 1.0 | 2026-11-28 | İlk taslak — 6 bileşen, karar kutusu kural tabanlı mantık, layout, Türkçe şablonlar, API sözleşmesi, kenar durumlar. "Sixpack" adı kullanılmamalı vurgusu. |
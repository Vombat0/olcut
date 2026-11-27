# Pareto Analizi ve Koşu Grafiği Spesifikasyonu

**Dosya:** `pareto-run-chart.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Referans:** AIAG SPC 2nd Ed. Section 5; Montgomery Ch. 3; ISO 7870-1; Juran's Quality Handbook

---

## 1. Pareto Analizi

### 1.1 Amaç
Kusur/hata kategorilerini **sıklıklarına göre azalan sırada** gösterip, **%80 kuralı** (Pareto Prensibi: %20 neden → %80 sonuç) ile odaklanılacak "hayati azınlık"ı (vital few) belirlemek.

### 1.2 Girdi Verisi
| Alan | Tip | Açıklama |
|------|-----|----------|
| `category` | string | Kusur/hata kategorisi adı (örn. "Yüzey Çizgisi", "Boyama Hatası") |
| `count` | integer | Bu kategorideki kusur sayısı (≥ 0) |
| `cost?` | number | Opsiyonel: kategori başına maliyet (Pareto maliyet bazlı için) |
| `timestamp?` | string | Opsiyonel: zaman bilgisi (trend için) |

**Minimum veri:** En az 2 kategori, toplam count > 0.

### 1.3 Hesaplama Adımları

```python
def calculate_pareto(data: List[Dict], combine_others_threshold: float = 5.0) -> ParetoOutput:
    # 1. Kategorileri count'a göre azalan sırada sırala
    sorted_data = sorted(data, key=lambda x: x['count'], reverse=True)
    
    # 2. Toplam
    total = sum(d['count'] for d in sorted_data)
    
    # 3. Kümülatif hesapla
    cum_count = 0
    cum_percent = 0.0
    result = []
    
    for i, d in enumerate(sorted_data):
        cum_count += d['count']
        cum_percent = (cum_count / total) * 100
        result.append({
            "rank": i + 1,
            "category": d['category'],
            "count": d['count'],
            "percent": (d['count'] / total) * 100,
            "cum_count": cum_count,
            "cum_percent": cum_percent
        })
    
    # 4. %80 eşiği geçen ilk kategori indeksi
    idx_80 = next((i for i, r in enumerate(result) if r['cum_percent'] >= 80.0), len(result) - 1)
    
    # 5. "Diğer" birleştirme kuralı
    # Eşik: cum_percent < combine_others_threshold (varsayılan %5) olan KÜÇÜK kategoriler
    # Not: Sıralama sonrası, kümülatif %80'ı geçenler KORUNUR, geri kalan küçükler "Diğer"e toplanır
    # Alternatif strateji: Son N kategori (count < threshold) birleştirilir
    # V1 STRATEJİSİ: count < (total * combine_others_threshold / 100) olanlar "Diğer"e
    
    threshold_count = total * combine_others_threshold / 100
    main_categories = [r for r in result if r['count'] >= threshold_count]
    others = [r for r in result if r['count'] < threshold_count]
    
    if others:
        others_combined = {
            "rank": len(main_categories) + 1,
            "category": "Diğer",
            "count": sum(r['count'] for r in others),
            "percent": sum(r['percent'] for r in others),
            "cum_count": total,
            "cum_percent": 100.0,
            "is_combined": True,
            "combined_categories": [r['category'] for r in others]
        }
        main_categories.append(others_combined)
        # Rank'ları yeniden düzenle
        for i, r in enumerate(main_categories):
            r['rank'] = i + 1
    
    final_result = main_categories
    
    return ParetoOutput(
        categories=final_result,
        total_count=total,
        pareto_threshold=80.0,
        combine_threshold=combine_others_threshold,
        vital_few_count=idx_80 + 1,  # %80'e ulaşana kadar kategori sayısı
        vital_few_categories=[r['category'] for r in final_result[:idx_80+1] if not r.get('is_combined')]
    )
```

### 1.4 Çıktı Şeması

```typescript
interface ParetoCategory {
  rank: number;
  category: string;
  count: number;
  percent: number;           // Bu kategorinin toplam içindeki %
  cum_count: number;
  cum_percent: number;       // Kümülativ %
  is_combined?: boolean;     // "Diğer" satırı için true
  combined_categories?: string[]; // Birleştirilen kategoriler
}

interface ParetoOutput {
  categories: ParetoCategory[];
  total_count: number;
  pareto_threshold: number;      // 80.0
  combine_threshold: number;     // 5.0 (%)
  vital_few_count: number;       // %80'e ulaşan kategori sayısı
  vital_few_categories: string[]; // Odaklanılacak kategoriler
  
  // Grafik verisi
  chart_data: {
    bars: { category: string; count: number; percent: number }[];
    cumulative_line: { category: string; cum_percent: number }[];
    threshold_line: 80.0;  // %80 çizgisi
  };
}
```

### 1.5 Türkçe Yorum Şablonu

```typescript
function generateParetoComment(pareto: ParetoOutput): string {
  const { categories, total_count, vital_few_count, vital_few_categories, combine_threshold } = pareto;
  const top = categories[0];
  
  let msg = `📊 **Pareto Analizi**\n\n`;
  msg += `Toplam kusur: **${total_count}** adet, **${categories.length}** kategori.\n\n`;
  msg += `En sık görülen: **${top.category}** (${top.count} adet, %${top.percent.toFixed(1)})\n\n`;
  
  msg += `🎯 **%80 Kuralı (Vital Few):** İlk **${vital_few_count}** kategori toplam kusurun %80'ini oluşturuyor:\n`;
  vital_few_categories.forEach((cat, i) => {
    const c = categories.find(x => x.category === cat);
    if (c) msg += `  ${i+1}. ${cat} — %${c.cum_percent.toFixed(1)} (kümülatif)\n`;
  });
  
  if (categories.some(c => c.is_combined)) {
    const other = categories.find(c => c.is_combined);
    msg += `\n📦 **Birleştirme:** %${combine_threshold} altındaki ${other?.combined_categories?.length ?? 0} kategori "Diğer" altında toplandı (${other?.count ?? 0} adet, %${other?.percent.toFixed(1) ?? 0}).\n`;
  }
  
  msg += `\n💡 **Öneri:** "${vital_few_categories[0]}" kategorisi ile başlayın. Bu tek başına toplam kusurun %${categories[0].percent.toFixed(1)}'ini oluşturuyor.`;
  
  return msg;
}
```

### 1.6 Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| **Tek kategori** | Pareto analizi anlamsız. Uyarı: "Tek kategori — Pareto analizi yapılamaz." |
| **Tüm count = 0** | Hata: "Kusur sayısı sıfır — analiz yapılamaz." |
| **Eşit count'lar** | Alfabetik/sıralama stabil (rank tie-break: kategori adı alfabetik). |
| **"Diğer" zaten bir kategori olarak gelirse** | Normal kategori gibi işlenir, tekrar birleştirilmez. |
| **Maliyet bazlı Pareto** | `cost` alanı varsa `count` yerine `cost` ile sıralama yapılır (toggle ile). Çıktıda `value_type: "count" | "cost"` belirtilir. |

---

## 2. Koşu Grafiği (Run Chart)

### 2.1 Amaç
Zaman sırasına göre veri noktalarının **medyan etrafındaki davranışını** görmek, **trend** ve **koşu (run)** sayısını analiz ederek süreç kararlılığını değerlendirmek. Kontrol kartı limitleri **yoktur** — sadece medyan ve trend.

### 2.2 Girdi Verisi
| Alan | Tip | Açıklama |
|------|-----|----------|
| `timestamp` | string (ISO 8601) | Zaman damgası (sıralama için zorunlu) |
| `value` | number | Ölçüm değeri |
| `subgroup_id?` | string | Alt grup kimliği (varsa medyan alt grup bazında) |

**Minimum veri:** 10 gözlem (koşu testi için), 20+ önerilir.

### 2.3 Hesaplama

```python
def calculate_run_chart(data: List[Dict]) -> RunChartOutput:
    # Zaman sıralı veriyi al
    sorted_data = sorted(data, key=lambda x: x['timestamp'])
    values = [d['value'] for d in sorted_data]
    n = len(values)
    
    # 1. Medyan (Merkez Çizgisi)
    median = np.median(values)
    
    # 2. Koşu (Run) Sayısı
    # Koşu = Medyanın aynı tarafında ardışık noktaların dizisi
    # Medyan'a eşit noktalar sayılmaz (veya her iki tarafa da atanabilir — V1'de: sayılmaz, koşu keser)
    runs = 0
    current_side = None  # "above" | "below" | None
    
    for v in values:
        if v == median:
            # Medyan'a eşit: koşu keser, taraf belirsiz
            current_side = None
            continue
        side = "above" if v > median else "below"
        if current_side is None or side != current_side:
            runs += 1
            current_side = side
    
    # 3. Koşu Testi (Normal Yaklaştırma)
    # Beklenen koşu sayısı: E(R) = (2*n_a*n_b)/(n_a+n_b) + 1
    # Varyans: Var(R) = (E(R)-1)*(E(R)-2)/(n-1)  (n = n_a + n_b)
    # n_a = medyan üstü, n_b = medyan altı (eşitler hariç)
    
    n_above = sum(1 for v in values if v > median)
    n_below = sum(1 for v in values if v < median)
    n_effective = n_above + n_below
    
    if n_effective >= 10:
        expected_runs = (2 * n_above * n_below) / n_effective + 1
        var_runs = ((expected_runs - 1) * (expected_runs - 2)) / (n_effective - 1)
        std_runs = np.sqrt(var_runs)
        
        # Z-skoru
        z = (runs - expected_runs) / std_runs
        
        # p-değeri (iki taraflı)
        from scipy.stats import norm
        p_value = 2 * (1 - norm.cdf(abs(z)))
    else:
        expected_runs = None
        var_runs = None
        z = None
        p_value = None
    
    # 4. Trend Testi (Lineer Regresyon)
    # y = a + b*t, t = 1..n
    t = np.arange(1, n+1)
    slope, intercept, r_value, p_trend, std_err = scipy.stats.linregress(t, values)
    
    # 5. Koşu Uzunluğu Analizi
    # En uzun koşu, koşu uzunlukları dağılımı
    run_lengths = []
    current_length = 0
    current_side = None
    
    for v in values:
        if v == median:
            if current_length > 0:
                run_lengths.append(current_length)
                current_length = 0
            current_side = None
            continue
        side = "above" if v > median else "below"
        if current_side is None or side != current_side:
            if current_length > 0:
                run_lengths.append(current_length)
            current_length = 1
            current_side = side
        else:
            current_length += 1
    if current_length > 0:
        run_lengths.append(current_length)
    
    longest_run = max(run_lengths) if run_lengths else 0
    
    return RunChartOutput(
        n=n,
        median=median,
        runs=runs,
        n_above=n_above,
        n_below=n_below,
        expected_runs=expected_runs,
        std_runs=std_runs,
        z_score=z,
        p_value_runs=p_value,
        trend_slope=slope,
        trend_intercept=intercept,
        trend_r_squared=r_value**2,
        trend_p_value=p_trend,
        run_lengths=run_lengths,
        longest_run=longest_run,
        values=values,
        timestamps=[d['timestamp'] for d in sorted_data]
    )
```

### 2.4 Çıktı Şeması

```typescript
interface RunChartOutput {
  n: number;
  median: number;
  runs: number;                    // Gözlemlenen koşu sayısı
  n_above: number;                 // Medyan üstü nokta sayısı
  n_below: number;                 // Medyan altı nokta sayısı
  
  // Koşu Testi (Normal Yaklaştırma)
  expected_runs: number | null;
  std_runs: number | null;
  z_score: number | null;
  p_value_runs: number | null;     // p < 0.05 → koşu sayısı anormal (trend/çevrim)
  
  // Trend Testi
  trend_slope: number;             // Eğim (birim/zaman)
  trend_intercept: number;
  trend_r_squared: number;
  trend_p_value: number;           // p < 0.05 → anlamlı trend
  
  // Koşu Uzunlukları
  run_lengths: number[];           // Her koşunun uzunluğu
  longest_run: number;             // En uzun koşu
  
  // Ham veri (grafik için)
  values: number[];
  timestamps: string[];
  
  // Yorum
  interpretation: {
    runs_test: "random" | "trend" | "cycle" | "insufficient_data";
    trend_test: "increasing" | "decreasing" | "stable" | "insufficient_data";
    message_tr: string;
  };
}
```

### 2.5 Yorum Kuralları

| Test | p-değeri | Yorum |
|------|----------|-------|
| **Koşu Testi** | p < 0.05, runs < expected | **Trend** var (az koşu = uzun koşular = sistematik kayma) |
| **Koşu Testi** | p < 0.05, runs > expected | **Çevrim/Oscillation** var (çok koşu = kısa koşular = karışık süreçler) |
| **Koşu Testi** | p ≥ 0.05 | **Rastgele** (kararlı) |
| **Trend Testi** | p < 0.05, slope > 0 | **Anlamlı artan trend** |
| **Trend Testi** | p < 0.05, slope < 0 | **Anlamlı azalan trend** |
| **Trend Testi** | p ≥ 0.05 | **Trend yok** (yatay) |

### 2.6 Türkçe Yorum Şablonu

```typescript
function generateRunChartComment(rc: RunChartOutput): string {
  const { runs, expected_runs, p_value_runs, trend_slope, trend_p_value, median, longest_run, n } = rc;
  
  let msg = `📈 **Koşu Grafiği Analizi**\n\n`;
  msg += `Veri sayısı: **${n}**, Medyan: **${median.toFixed(3)}**\n\n`;
  
  // Koşu testi
  if (rc.interpretation.runs_test === "insufficient_data") {
    msg += `⚠️ Koşu testi için yetersiz veri (n_above + n_below < 10).\n`;
  } else {
    msg += `Koşu sayısı: **${runs}** (Beklenen: **${expected_runs?.toFixed(1) ?? "N/A"}**)\n`;
    if (p_value_runs !== null) {
      msg += `p-değeri: **${p_value_runs.toFixed(4)}** — `;
      if (p_value_runs < 0.05) {
        if (runs < (expected_runs ?? 0)) {
          msg += `🔴 **Anlamsız DEĞİL** — Az koşu = **TREND** (sistematik kayma).\n`;
        } else {
          msg += `🔴 **Anlamsız DEĞİL** — Çok koşu = **ÇEVRİM/OSCILLATION** (karışık süreçler).\n`;
        }
      } else {
        msg += `🟢 **Anlamsız** — Koşu sayısı rastgele dağılımla uyumlu (süreç kararlı).\n`;
      }
    }
    msg += `En uzun koşu: **${longest_run}** nokta.\n\n`;
  }
  
  // Trend testi
  if (rc.interpretation.trend_test === "insufficient_data") {
    msg += `⚠️ Trend testi için yetersiz veri.\n`;
  } else {
    msg += `Trend eğimi: **${trend_slope.toFixed(6)}** / gözlem\n`;
    msg += `R² = **${rc.trend_r_squared.toFixed(4)}**, p = **${trend_p_value.toFixed(4)}** — `;
    if (trend_p_value < 0.05) {
      if (trend_slope > 0) {
        msg += `🔴 **Anlamlı ARTAN trend**.\n`;
      } else {
        msg += `🔴 **Anlamlı AZALAN trend**.\n`;
      }
    } else {
      msg += `🟢 **Anlamlı trend YOK** (yatay).\n`;
    }
  }
  
  // Özet
  const issues = [];
  if (p_value_runs !== null && p_value_runs < 0.05) issues.push("koşu anormalliği");
  if (trend_p_value < 0.05) issues.push("trend");
  
  if (issues.length === 0) {
    msg += `\n✅ **Sonuç:** Süreç kararlı görünüyor (rastgele değişim, trend yok).`;
  } else {
    msg += `\n⚠️ **Sonuç:** Süreç kararsız — ${issues.join(" ve ")} tespit edildi. Kontrol kartı (I-MR/X̄-R) ile detaylı analiz önerilir.`;
  }
  
  return msg;
}
```

### 2.7 Kenar Durumlar

| Durum | Davranış |
|-------|----------|
| **n < 10** | Koşu testi (normal yaklaştırma) **yapılamaz**. `p_value_runs = null`, uyarı. Trend testi (linreg) yine çalışır. |
| **Tüm değerler eşit (sabit veri)** | Medyan = değer. n_above = n_below = 0. Koşu sayısı = 0. Trend eğimi = 0. Uyarı: "Sabit veri — analiz anlamsız." |
| **Çok sayıda medyan'a eşit değer** | Eşitler koşu sayımında **sayılmaz** (koşu keser). n_effective azalır. Çok fazla eşitlik varsa uyarı: "Çok fazla medyan'e eşit değer — koşu testi güvenilir değil." |
| **Zaman damgası yok** | Sıralama indeks (1..n) varsayılarak yapılır. Uyarı: "Zaman damgası yok — indeks sırası kullanıldı." |
| **Aşama (stage) var** | Her aşama için ayrı koşu grafiği hesaplanmalı. Birleşik analiz yanıltıcı olabilir. |

---

## 3. Birleşik Çıktı (Pareto + Run Chart)

```typescript
interface ParetoRunChartOutput {
  pareto: ParetoOutput;
  run_chart: RunChartOutput;
  meta: {
    generated_at: string;
    data_count: number;
    date_range: { start: string; end: string };
  };
}
```

---

## 4. Referanslar

- AIAG SPC Reference Manual, 2nd Ed. — Section 5: Pareto Analysis, Run Charts
- Montgomery, D.C. (2019). *Introduction to Statistical Quality Control*, 8th Ed. — Ch. 3: Basic Statistical Concepts (Run tests), Pareto
- Juran, J.M., Godfrey, A.B. (1999). *Juran's Quality Handbook*, 5th Ed. — Pareto Principle
- ISO 7870-1:2017 — Control charts — Part 1: General guidelines (Annex on run charts)
- NIST/SEMATECH e-Handbook, Section 6.3.2.3 — Run Charts
- Western Electric Handbook (1956) — Run test theory (median runs)

---

## 5. Değişiklik Geçmişi

| Sürüm | Tarih | Açıklama |
|-------|-------|----------|
| 1.0 | 2026-11-28 | İlk taslak — Pareto (sıralama, kümülativ %, %80 eşiği, birleştirme kuralı %5), Koşu Grafiği (medyan, koşu sayısı, normal yaklaştırma testi, trend testi lineer regresyon), Türkçe şablonlar, kenar durumlar, çıktı şemaları |
# Veri Gereksinimleri Spesifikasyonu

**Dosya:** `data-requirements.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Referans:** AIAG SPC 2nd Ed. Section 1-2; ISO 7870-1; ISO 22514-1; Montgomery Ch. 2

---

## 1. Minimum Gözlem Sayısı

| Analiz Türü | Minimum | Önerilen | Not |
|-------------|---------|----------|-----|
| **Kontrol Limitleri Hesabı** | 20 alt grup | 25-30 alt grup | AIAG: "En az 20-25 alt grup, 100+ gözlem" |
| **Süreç Yeterliliği (Cp/Cpk)** | 25 alt grup | 30-50 alt grup | ISO 22514-2: n ≥ 30 (within-sigma için) |
| **Pp/Ppk (Overall)** | 30 toplam gözlem | 100+ toplam gözlem | Overall sigma daha fazla veri ister |
| **Normallik Testi (AD)** | 8 gözlem | 20+ gözlem | Küçük örneklemde test gücü düşük |
| **Koşu Grafiği / Run Test** | 10 gözlem | 20+ gözlem | n_a + n_b ≥ 10 (normal yaklaştırma) |
| **Pareto Analizi** | 2 kategori, toplam > 0 | 5+ kategori | Az kategori anlamsız |
| **Box-Cox / Johnson** | 15 gözlem | 30+ gözlem | Dönüşüm parametre tahmini için |

**Kural:** Veri minimum gereksinimi karşılanmıyorsa hesaplama **yapılır ama uyarı ile** döner. `warnings` alanında eksiklik bildirilir.

---

## 2. Veri Düzeni (Data Layout)

### 2.1 Desteklenen Formatlar

#### Format A: Tek Kolon (Long Format) — **Varsayılan, Önerilen**
```csv
timestamp,value,subgroup_id,stage,feature_id,part_number
2026-01-15T08:00:00Z,10.21,SG001,S1,DIAMETER,PN-12345
2026-01-15T08:00:05Z,10.18,SG001,S1,DIAMETER,PN-12345
2026-01-15T08:00:10Z,10.25,SG001,S1,DIAMETER,PN-12345
2026-01-15T08:00:15Z,10.22,SG001,S1,DIAMETER,PN-12345
2026-01-15T08:00:20Z,10.19,SG001,S1,DIAMETER,PN-12345
2026-01-15T08:05:00Z,10.30,SG002,S1,DIAMETER,PN-12345
...
```
- Her satır = **tek bir ölçüm**
- `subgroup_id`: Aynı alt gruba ait ölçümleri gruplar (opsiyonel — yoksa `subgroup_size` ile otomatik)
- `stage`: Aşama/etap (opsiyonel)
- `feature_id`: Özellik kimliği (çoklu özellik desteği için)
- `part_number`: Parça numarası

#### Format B: Alt Grup Kolonu (Wide Format) — Minitab/Excel Stili
```csv
timestamp,subgroup_id,X1,X2,X3,X4,X5,stage
2026-01-15T08:00:00Z,SG001,10.21,10.18,10.25,10.22,10.19,S1
2026-01-15T08:05:00Z,SG002,10.30,10.28,10.32,10.29,10.31,S1
...
```
- Her satır = **bir alt grup**
- Ölçüm kolonları: `X1..Xn` veya `value_1..value_n`
- `n` sabit olmalı (değişken n için Format A kullanılır)

#### Format C: Nitelik Verisi (Attributes)
```csv
# P / NP Kartı
timestamp,subgroup_id,total_units,defective_units,stage
2026-01-15T08:00:00Z,SG001,100,3,S1

# C Kartı
timestamp,subgroup_id,total_defects,stage
2026-01-15T08:00:00Z,SG001,7,S1

# U Kartı
timestamp,subgroup_id,total_defects,area_of_opportunity,stage
2026-01-15T08:00:00Z,SG001,12,500,S1  # 500 m² alan, 12 kusur
```

### 2.2 Zorunlu Alanlar

| Alan | Tip | Zorunluluk | Açıklama |
|------|-----|------------|----------|
| `timestamp` | ISO 8601 UTC | **EVET** | Sıralama, trend, zaman serisi için |
| `value` / `defective_units` / `total_defects` | number | **EVET** | Ölçüm sonucu |
| `feature_id` | string | Çoklu özellikse EVET | Hangi özellik |
| `part_number` | string | Çoklu parçaysa EVET | Parça kimliği |

### 2.3 Opsiyonel Alanlar

| Alan | Tip | Açıklama |
|------|-----|----------|
| `subgroup_id` | string | Alt grup kimliği (yoksa otomatik atanır) |
| `stage` | string | Aşama/etap (örn. "Makine_A", "Vardiya_1", "Lot_20260115") |
| `operator` | string | Operatör kimliği |
| `machine` | string | Makine/ekipman kimliği |
| `shift` | string | Vardiya (Gündüz/Gece) |
| `batch` | string | Parti/lot numarası |
| `spec_usl`, `spec_lsl`, `spec_target` | number | Satır bazında spec (genelde feature bazında tek spec) |

---

## 3. Zaman Damgası (Timestamp) Kuralları

| Kural | Açıklama |
|-------|----------|
| **Format** | ISO 8601 UTC: `YYYY-MM-DDTHH:mm:ssZ` veya `YYYY-MM-DDTHH:mm:ss±HH:mm` |
| **Zaman Dilimi** | UTC **zorunlu** (Z veya +00:00). Yerel zaman dilimi belirtilebilir ama UTC'ye çevrilir. |
| **Sıralama** | Veri **zaman sıralı** gelmeli. Sıralı gelmezse backend'de `ORDER BY timestamp ASC` yapılır. |
| **Aynı Zaman Damgası** | Aynı `timestamp` + `subgroup_id` = aynı alt grup ölçümü. Aynı `timestamp` farklı `subgroup_id` = hata (veya milisaniye hassasiyeti eklenir). |
| **Eksik Zaman** | `timestamp` boşsa: `null` kabul edilir, sıralama için `ingestion_order` (yükleme sırası) kullanılır. Uyarı: "Zaman damgası eksik — yüklenme sırası kullanıldı." |

---

## 4. Eksik Veri (Missing Data) Davranışı

| Senaryo | Davranış |
|---------|----------|
| **Tek ölçüm eksik (alt grup içinde)** | Alt grup boyutu `n` azalır. `n=1` olursa I-MR'e düşer (veya alt grup atılır — config). |
| **Tam alt grup eksik (boş satır)** | Atlanır. Sıralama bozulmaz. `warnings` eklenir: "Alt grup SG003 eksik — atlandı." |
| **Zaman damgası eksik** | Yukarıda belirtildiği üzere `ingestion_order` kullanılır. |
| **Spec limiti eksik** | Yeterlilik hesaplanamaz. `capability = null`, hata: "USL/LSL belirtilmemiş." |
| **Aşama bilgisi eksik** | Tek aşama varsayılır (`stage = "Default"`). |
| **Tüm veride tek değer (sabit veri)** | Hesaplanır, `sigma = 0` uyarısı verilir. |

**Config Seçeneği:** `missing_data_policy: "drop_subgroup" | "reduce_n" | "error"` (default: `"reduce_n"`)

---

## 5. Aykırı Değer (Outlier) Politikası

> **ÖNEMLİ:** Kontrol kartı **zaten** aykırı değer tespit eder (Nelson Kural 1). **Önceden aykırı değer atma (winsorization, trimming) YAPILMAZ.**

### 5.1 Politikalar

| Politika | Açıklama | Ne Zaman |
|----------|----------|----------|
| **none (Varsayılan)** | Hiçbir aykırı değer atılmaz. Tüm veri kullanılır. Kontrol kartı ihlali olarak işaretler. | **Her zaman** (SPC prensibi) |
| **flag_only** | İstatistiksel aykırı değer (örn. ±4σ) **işaretlenir** ama hesaplamada kullanılır. | Araştırma modu |
| **winsorize** | ±3σ dışını ±3σ'a sıkıştırır. **SPC için YASAK** — kontrol limitlerini daraltır, özel nedenleri gizler. | **ASLA** |
| **trim** | ±3σ dışını atar. **SPC için YASAK** — veri kaybı, limitleri bozar. | **ASLA** |

### 5.2 Uygulama
- Backend: `outlier_policy: "none"` **hardcoded** (değiştirilemez).
- UI: "Aykırı değer temizleme" butonu **yok**.
- Rapor: "Veri ham haliyle kullanıldı. Kontrol kartı ihlalleri (Kural 1) özel nedenleri gösterir."

---

## 6. Veri Doğrulama (Validation) Kuralları

```python
def validate_spc_data(data: List[Dict], chart_type: str) -> ValidationResult:
    errors = []
    warnings = []
    
    # 1. Zorunlu alanlar
    for i, row in enumerate(data):
        if 'timestamp' not in row or not row['timestamp']:
            errors.append(f"Satır {i}: 'timestamp' eksik")
        if 'value' not in row and 'defective_units' not in row and 'total_defects' not in row:
            errors.append(f"Satır {i}: Ölçüm değeri eksik")
    
    # 2. Zaman formatı
    for i, row in enumerate(data):
        try:
            pd.Timestamp(row['timestamp'])
        except:
            errors.append(f"Satır {i}: Geçersiz timestamp formatı (ISO 8601 bekliyor)")
    
    # 3. Sayısal değerler
    for i, row in enumerate(data):
        val = row.get('value') or row.get('defective_units') or row.get('total_defects')
        if val is not None and not isinstance(val, (int, float)):
            errors.append(f"Satır {i}: Ölçüm değeri sayısal değil")
        if val is not None and (np.isnan(val) or np.isinf(val)):
            errors.append(f"Satır {i}: Ölçüm değeri NaN/Inf")
    
    # 4. Alt grup tutarlılığı (Format B wide için)
    if chart_type in ["XBAR_R", "XBAR_S"] and 'subgroup_size' in config:
        expected_n = config['subgroup_size']
        # her alt grup expected_n ölçüm içermeli
    
    # 5. Nitelik kartları için mantık kontrolleri
    if chart_type in ["P", "NP"]:
        for i, row in enumerate(data):
            if row.get('defective_units', 0) > row.get('total_units', 0):
                errors.append(f"Satır {i}: Hatalı birim (defective) > toplam birim (total)")
    if chart_type == "NP":
        # Sabit n kontrolü
        ns = set(row.get('total_units') for row in data)
        if len(ns) > 1:
            warnings.append("NP kartı için sabit n bekleniyor, değişken n tespit edildi — P kartı önerilir")
    
    # 6. Minimum veri
    n_subgroups = len(set(row.get('subgroup_id') for row in data if row.get('subgroup_id')))
    if n_subgroups < 20:
        warnings.append(f"Alt grup sayısı {n_subgroups} < 20 — kontrol limitleri güvenilir olmayabilir")
    
    return ValidationResult(errors, warnings)
```

---

## 7. Çıktı Şeması (Validation + Clean Data)

```typescript
interface ValidationResult {
  is_valid: boolean;
  errors: string[];           // Bloklayan hatalar
  warnings: string[];         // İlerlemeye izin veren uyarılar
  clean_data: CleanDataRow[]; // Doğrulanmış, temizlenmiş veri
  summary: {
    total_rows: number;
    valid_rows: number;
    n_subgroups: number;
    subgroup_sizes: number[];      // Her alt grup boyutu
    date_range: { start: string; end: string };
    chart_type_detected: string;   // "IMR" | "XBAR_R" | "XBAR_S" | "P" | "NP" | "C" | "U"
  };
}

interface CleanDataRow {
  timestamp: string;        // ISO 8601 UTC, normalize edilmiş
  value: number;            // Değişkenler için
  defective_units?: number; // P/NP için
  total_units?: number;     // P/NP için
  total_defects?: number;   // C/U için
  area_of_opportunity?: number; // U için
  subgroup_id: string;      // Normalize edilmiş (yoksa auto: "SG_001")
  stage: string;            // Normalize edilmiş (yoksa "Default")
  feature_id: string;
  part_number: string;
  row_index: number;        // Orijinal satır indeksi (traceability)
}
```

---

## 8. Örnek Veri Setleri (Test İçin)

### 8.1 I-MR (n=1) — 30 Gözlem
```csv
timestamp,value,subgroup_id,stage,feature_id,part_number
2026-01-01T06:00:00Z,10.12,SG_001,Default,DIAMETER,PN-001
2026-01-01T06:05:00Z,10.08,SG_002,Default,DIAMETER,PN-001
2026-01-01T06:10:00Z,10.15,SG_003,Default,DIAMETER,PN-001
...
```

### 8.2 X̄-R (n=5) — 25 Alt Grup (125 Gözlem)
```csv
timestamp,value,subgroup_id,stage,feature_id,part_number
2026-01-01T06:00:00Z,10.12,SG_001,Default,DIAMETER,PN-001
2026-01-01T06:00:01Z,10.08,SG_001,Default,DIAMETER,PN-001
2026-01-01T06:00:02Z,10.15,SG_001,Default,DIAMETER,PN-001
2026-01-01T06:00:03Z,10.10,SG_001,Default,DIAMETER,PN-001
2026-01-01T06:00:04Z,10.13,SG_001,Default,DIAMETER,PN-001
2026-01-01T06:05:00Z,10.18,SG_002,Default,DIAMETER,PN-001
...
```

### 8.3 P Kartı — 30 Alt Grup
```csv
timestamp,subgroup_id,total_units,defective_units,stage,feature_id,part_number
2026-01-01T06:00:00Z,SG_001,100,2,Default,SURFACE_DEFECT,PN-001
2026-01-01T06:30:00Z,SG_002,95,1,Default,SURFACE_DEFECT,PN-001
...
```

---

## 9. Referanslar

- AIAG SPC Reference Manual, 2nd Ed. — Section 1: Data Collection, Section 2: Subgrouping
- ISO 7870-1:2017 — Control charts — Part 1: General guidelines (Clause 6: Data collection)
- ISO 22514-1:2014 — Statistical methods in process management — Part 1: General principles
- Montgomery, D.C. (2019). *Introduction to Statistical Quality Control*, 8th Ed. — Ch. 2: Data Collection and Subgrouping
- NIST/SEMATECH e-Handbook, Section 6.1 — "What are the data requirements for control charts?"

---

## 10. Değişiklik Geçmişi

| Sürüm | Tarih | Açıklama |
|-------|-------|----------|
| 1.0 | 2026-11-28 | İlk taslak — Minimum gözlem sayıları, veri formatları (Long/Wide/Attributes), zaman damgası kuralları, eksik veri politikası, aykırı değer politikası (none hardcoded), doğrulama kuralları, çıktı şeması, örnek veri setleri |
# Ölçüt Mimari Dokümantasyonu

**Versiyon:** 0.1.0  
**Tarih:** 2026-11-28  
**Yazar:** Mimari ekibi

## 1. Giriş

Ölçüt (kod adı: olcut), kalite ve üretim mühendislerinin kullanımı için tasarlanmış, web tabanlı bir istatistiksel süreç kontrolü (SPC) ve kalite analizi platformudur. Minitab'in açık kaynak alternatifi olarak, ilk sürümde yapay zekâ içermemektedir; tüm yorumlar kural tabanlı ve şablon tabanlıdır.

## 2. Sistem Mimarisi

### 2.1 Katman Diyagramı

```
┌─────────────────────────────────────────────────────────────────┐
│                        Kullanıcı Katmanı                          │
├─────────────────────────────────────────────────────────────────┤
│  Web Uygulaması (Next.js 15)                                      │
│  - App Router + Pages Router                                       │
│  - TypeScript Strict Mode                                          │
│  - Tailwind CSS                                                    │
├─────────────────────────────────────────────────────────────────┤
│  API Katmanı (Proxy)                                                │
│  - pages/api/health.ts                    ← Web servis health      │
│  - pages/api/compute/[...path].ts         ← Compute proxy         │
├─────────────────────────────────────────────────────────────────┤
│                      Hizmet Katmanı                                 │
├─────────────────────────────────────────────────────────────────┤
│  Compute Servisi (Python 3.12 + FastAPI)                            │
│  - Ana veri işleme motoru                                            │
│  -.istatistiksel hesaplamalar                                     │
│  - JSON Schema/TypeScript sözleşmeleri                              │
├─────────────────────────────────────────────────────────────────┤
│                      Veri Katmanı                                   │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Veri Akışı

```
 Worksheet → [JSON veri] → Compute Service → AnalysisResult →
    ↓
 Rules Engine (kural tabanlı) → Narrative Generator → UI Grid
    ↓
 Report Card (Güven Kartı) → Kalite Panosu
```

## 3. Teknoloji Seçimleri

### 3.1 Neden Python + FastAPI?

- **İstatistiksel kitaplık uyumu:** numpy, pandas, scipy, statsmodels tam uyumlu
- **ASGI uyumu:** Next.js'ten gelen istekler için asenkron iletişim
- **Tip güvenliği:** Pydantic v2 ile strict veri doğrulama
- **Konteynerleştirme:** Docker'da hafif çalışma süresi

### 3.2 Neden Next.js 15?

- **App Router:** Modern React kararlılığı
- **İn-place ISR:** Gerekirse statik içerik yeniden örnekleme
- **TypeScript Strict:** Tür güvenliği
- **Standalone build:** Docker deployment için optimize

### 3.3 İlk Sürümde AI Yok

| Neden | Açıklama |
|-------|----------|
| **Mimari kararlılık** | Kurumsal kullanım için öngörüler yerine kural tabanlı kararlar |
| **Tahmin kontrolü** | Mühendislerin el kadrolu kontrolünü sağlar |
| **Uygulama öngörüleri** | Gelecekteki AI eklentileri için temel API'ler hazır |
| **Güvenlik** | Karar sürecinin açıklanabilirliği |

## 4. Paylaşılan Sözleşmeler (Contracts)

### 4.1 AnalysisSpec

Standart istatistiksel analiz tanımı. Her analiz türü bu şemaya uyar.

**Alanlar:**
- `id`: Benzersiz analiz kimliği
- `name_tr`, `name_en`: Çok dilli isim
- `category`: basic|anova|regression|spc|capability|nonparam|table|power
- `inputs`: Veri girişleri (role, types, required)
- `options`: Kullanıcı konfigürasyonu
- `preconditions`: Çalıştırma öncesi kontrol
- `compute`: İşlev parametreleri
- `assumptions`: Varsayım kontrolüler
- `outputs`: Sonuç yapısı

### 4.2 AnalysisResult

Motorun ürettiği standart sonuç formatı.

**Alanlar:**
- `analysis_id`, `spec_version`, `executed_at`, `inputs_hash`
- `status`: ok|warning|error
- `tables`: Sonuç tabloları
- `scalars`: Sayısal sonuçlar
- `checks`: Doğrulama sonuçları
- `report_card`: Güven Kartı
- `narrative`: Otomatik rapor metni
- `graphs`: Görsel öğeler
- `provenance`: Çalıştırma bilgileri

## 5. Doğrulama Stratejisi

### 5.1 Şema Doğrulama

- JSON Schema: ajv ile runtime doğrulama
- TypeScript: derleme zamanı tür kontrolleri
- Test: `packages/contracts/validate.js`

### 5.2 Entegrasyon Testi

```
1. Web servis: http://localhost:3000/api/health → {status: ok}
2. Compute servis: http://localhost:8000/health → {status: ok, service: compute}
3. Şema doğrulama: node validate.js → ✓ Tüm sözleşmeler doğrulandı
```

## 6. Dosya Dizin Sahipliği

| Dizin | Sorumlu | Kullanım |
|-------|---------|---------|
| `apps/web/` | Web ekibi | Frontend, UI bileşenleri |
| `services/compute/` | Backend ekibi | istatistiksel motor |
| `packages/contracts/` | Mimari ekibi | Sözleşme tanımları |
| `tools/verify/` | QA ekibi | Doğrulama araçları |
| `docs/` | Mimari ekibi | Dokmantasyon |

## 7. API Endpoint'leri

| Endpoint | Metod | Açıklama |
|----------|-------|----------|
| `/health` | GET | Servis sağlık kontrolü |
| `/spec/{id}` | GET | Analiz özelliği detayları |
| `/analyze` | POST | Analiz çalıştırma |

## 8. Gelecek Sürüm Planları

### V1.1 (İkinci sürüm)
- Gage R&R analizi
- Daha fazla kategori
- Varsayımsızlık testleri

### V2.0 (İleri sürüm)
- AI destekli öneriler
- Otomatik model seçimi
- Konuşma dayalı raporlar
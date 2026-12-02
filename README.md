# Ölçüt (olcut)

**Web tabanlı istatistiksel süreç kontrolü (SPC) ve kalite analizi platformu**

Kalite ve üretim mühendislerinin kolayca istatistiksel kontrol kartları, yetkinlik analizleri ve kalite panoları oluşturabilmesi için tasarlandı.

> **🌐 Canlı demo:** https://huggingface.co/spaces/Vombat1/olcut
> Analiz motoru (Python/NumPy/SciPy) **tarayıcıda WebAssembly (Pyodide) ile çalışır** —
> veriniz hiçbir sunucuya yüklenmez. Kurulum yok, hesap yok, ücret yok.

## Mimari

- **Hugging Face Static Space** — statik site (Next.js export) + tarayıcı-içi motor
- **Pyodide köprüsü** — `lib/api.ts` fetch'leri WASM Python `dispatch_json()` facade'ine yönlenir
- **Sunucu modu (alternatif)** — Next.js standalone + FastAPI (`services/compute`), aynı çekirdek: `api/core.py`

## Özellikler

- **Güven Kartı**: X̅-R, X̅-S, I-MR, P, NP, C, U kartları
- **Tanı Raporu**: Çeşitli istatistiksel analizler
- **Kalite Panosu**: Gerçek zamanlı KPI göstergeleri
- **Nelson Kuralları**: Otomatik kontrol limiti ihlallerinin tespiti
- **Yeterlilik Analizi**: Cp, Cpk, Pp, Ppk hesaplamaları

## Mimari

```
┌─────────────────┐
│  Web Uygulaması │  (Next.js 15 + TypeScript + Tailwind)
│  Port: 3000     │
└────────┬────────┘
         │ API Proxy
         ▼
┌─────────────────┐
│  Compute Servis │  (Python 3.12 + FastAPI)
│  Port: 8000     │
└─────────────────┘
```

## Kurulum

### Ön Gereksinimler

- Node.js 22.x veya üzeri
- Python 3.12.x
- Docker (isteğe bağlı)

### Native Kurulum

```bash
# Web servis
cd apps/web
npm install
npm run dev

# Compute servis
cd services/compute
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Docker ile

```bash
docker compose up -d --build
```

## Dizin Yapısı

```
olcut/
├── apps/
│   └── web/           # Next.js frontend
│       ├── pages/     # Sayfalar
│       ├── components/# Bileşenler
│       └── Dockerfile
├── services/
│   └── compute/       # Python FastAPI motor
│       ├── main.py
│       ├── requirements.txt
│       └── Dockerfile
├── packages/
│   └── contracts/     # Paylaşılan şemalar
│       ├── AnalysisSpec.json
│       ├── AnalysisResult.json
│       └── types/
├── tools/
│   └── verify/        # Doğrulama araçları
├── docs/
│   ├── architecture.md
│   ├── adr/
│   └── spec/          # SPC spesifikasyonları
├── .orchestrator/     # Proje takibi
├── docker-compose.yml
├── Makefile
└── README.md
```

## API Endpoint'leri

| Endpoint | Metod | Açıklama |
|----------|-------|----------|
| `/health` | GET | Servis sağlık kontrolü |
| `/analyze` | POST | İstatistiksel analiz çalıştırma |

## Lisans

ISC

## Kaynaklık

- AIAG SPC Reference Manual, 2nd Edition
- Montgomery, "Introduction to Statistical Quality Control"
- ISO 7870-1, ISO 22514 serileri

---

**Kod yazmadan önce `CONSTRAINTS.md` dosyası okunmalı. Bir değişikliği geçirmek için onu zayıflatma.**
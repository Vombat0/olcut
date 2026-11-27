# ADR-0001: Teknoloji Yığını (Tech Stack)

**Durum:** Onaylandı  
**Tarih:** 2026-11-28  
**Yazar:** Mimari ekibi

## 1. Bağlam

Ölçüt ürünü için kalite/üretim mühendislerinin kullanımı için bir istatistiksel süreç kontrolü (SPC) platformu geliştirilmektedir. İlk sürümde yapay zekâ içermemektedir.

## 2. Karar

Aşağıdaki teknoloji yığını kullanılacaktır:

### Frontend
- **Next.js 15** (App Router + Pages Router)
- **TypeScript** (strict mode)
- **Tailwind CSS** (styling)

### Backend
- **Python 3.12.3**
- **FastAPI 0.115.0**
- **Pydantic v2** (veri doğrulama)

### Veri İşleme
- **numpy 1.26.4**
- **pandas 2.2.2**
- **scipy 1.13.0**
- **statsmodels 0.14.2**

### Dağıtım
- **Docker** + **Docker Compose**
- **pnpm workspaces** (monorepo)

## 3. Diğer Seçenekler ve Reddedilen İmkânlar

| Seçenek | Neden Reddedildi |
|---------|------------------|
| Django + DRF | Python ağırlıklı, frontend için aşırı karmaşık |
| Express.js | JavaScript'de istatistiksel kitaplık yetersiz |
| Flask | ASGI uyumu eksik, asenkron destek sınırlı |
| NestJS | TypeScript overhead'i, Python ekosistemi daha zengin |
| Remix | App Router gereksinimleriyle çakışıyor |

## 4. Sonuç

Bu te teknoloji yığını, istatistiksel hesaplama gereksinimlerini karşılar, TypeScript strict mode ile tür güvenliği sağlar, ve Docker ile kolay deployment imkanı sunar.
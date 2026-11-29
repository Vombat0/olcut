# Data Protection — KVKK + GDPR Ön Değerlendirmesi

**Ürün:** "Ölçüt" / `olcut` — üretim ölçümleri (müşteri verisi) işleyen SaaS
**Tarih:** 2026-11-29
**Durum:** ÖN DEĞERLENDİRME — avukat görüşü yerine geçmez. "Doğrulanmalı" = avukat/DPO tarafından resOfficial metinlerden teyit edilmeli. KVKK 2024 değişiklikleri (m.9 başta olmak üzere) güncel metinden doğrulanmalı.

---

## 1. Roller: Veri Sorumlusu vs. Veri İşleyen

| Senaryo | Biz | Müşteri |
|---|---|---|
| Müşterinin üretim ölçümleri (SPC verisi) | **Veri işleyen (processor)** — KVKK m.3 / GDPR art. 4(8) | **Veri sorumlusu (controller)** |
| Kendi hesap, fatura, kullanım logu verilerimiz | **Veri sorumlusu** | — |

- Bu ayrım DPA'da net yazılmalı. Müşteri veri sorumlusu olduğu için ona karşı yükümlülüklerimiz KVKK m.12 / GDPR art. 28 kapsamındadır.
- VERBİS kaydı: veri **sorumlusu** sıfatıyla (kendi verilerimiz için) gerekir — hangi veri kategorileri için kayıt zorunlu olduğu **doğrulanmalı** (KVKK Veri Sorumluları Sicili tebliği).

## 2. Yurt Dışına Veri Aktarımı (bulut barındırma)

- **KVKK m.9:** Yurt dışına aktarım; 2024 değişikliği sonrası mekanizmalar (yeterli korumalı paese aktarım, standart sözleşme + Kurul onayı vb.) güncel metinden **doğrulanmalı**. Pratik: AB dışı (özellikle ABD) sunucular varsa ek hukuki mekanizma şart.
- **GDPR Chapter V:** (a) yeterlilik kararı (örn. EU-ABD Data Privacy Framework — kapsamına girilip girilmediği doğrulanmalı), (b) **SCC'ler** (Komisyon 2021/914 sayılı uygulama kararı), (c) BCR (grup şirketleri varsa). Schrems II sonrası: **aktarım etki değerlendirmesi (TIA)** + teknik ek önlemler (uçtan uca şifreleme, anahtarın bizde/Avrupa'da tutulması) — doğrulanmalı.
- **Pratik öneri:** Varsayılan veri ikametgahı **AB bölgesi** (örn. eu-central-1 Frankfurt / eu-west-3 Paris) veya **Türkiye**; ABD aktarımı ancak SCC + TIA ile. Müşteriye bölge seçimi sun (bkz. §5).

## 3. Saklama, Silme, Yedekleme Politikası Önerisi

| Konu | Öneri | Not |
|---|---|---|
| Saklama süresi | Aktif abonelik süresi + feshten sonra **30 gün** (reaktivasyon penceresi); mẫuteri isterse anında silme | Politika kararı — avukat/müşteri sözleşmesiyle netleşmeli |
| Silme hakkı | GDPR m.17 / KVKK m.11 — hesap + tüm üretim verisi kalıcı silinir; işlem logu (audit) hariç tutulabilir (hukuki yükümlülük gerekçesiyle) — doğrulanmalı | "Sil" akışı üründe tek tıkla çalışmalı |
| Yedekler | Yedeklerde silme döngüsü: en geç **90 gün** içinde (yedekleme sıklığına bağlı) | GDPR "storage limitation" — doğrulanmalı |
| Yasal saklama zorunluluğu varsa (örn. GxP müşterisi) | Müşteri talimatıyla uzatma; aksi halde yukarıdaki kurallar | Bkz. §6 |

## 4. Müşteriye Sunulacak DPA (Veri İşleme Sözleşmesi) — Madde Listesi

KVKK m.12(5) / GDPR art. 28'e göre asgari içerik:

1. İşlemenin konusu, süresi, niteliği ve amacı; veri kategorileri; veri sahibi kategorileri (müşteri çalışanları, operatörleri).
2. Veri işleyenin yükümlülükleri: gizlilik; **teknik ve idari güvenlik önlemleri** (KVKK m.12 / GDPR art. 32).
3. **Alt işleyen (sub-processor)** kullanımı: önceden genel veya özel izin; alt işleyen listesi; akış (flow-down) yükümlülükleri; değişiklik bildirimi.
4. Veri sahibinin haklarına (erişim, düzeltme, silme, itiraz, taşınabilirlik) destek yükümlülüğü.
5. **Veri ihlali bildirimi:** GDPR — **72 saat** içinde; KVKK — Kurul'a ve ilgili kişiye **en kısa sürede** — doğrulanmalı.
6. Sözleşme bitişinde verilerin **silinmesi veya iadesi** (format: CSV/JSON/Parquet — taşınabilirlik).
7. Denetim hakkı (audit) — yerinde veya uzaktan denetim / sertifika (örn. ISO 27001, SOC 2) ile.
8. Uluslararası aktarım mekanizması (SCC/KVKK m.9) — bkz. §2.
9. Kayıt tutma ve ispat yükümlülüğü.
10. Sorumluluk ve tazminat maddeleri — avukat taslağı, doğrulanmalı.

## 5. Ürün Tasarımına Yansıması Gerekenler

| Gereksinim | Teknik karşılık | Hukuki dayanak |
|---|---|---|
| **Veri ikametgahı seçeneği** | Bölge seçimi: TR / AB / (ABD — SCC ile) | KVKK m.9, GDPR Chapter V |
| **Dışa aktarma (portability)** | Tüm verinin makine-okunur formatta (CSV/JSON/Parquet) indirilmesi | GDPR m.20 |
| **Silme hakkı** | Hesap + veri silme akışı; yedek döngüsü | GDPR m.17 / KVKK m.11 |
| **Erişim günlüğü (audit log)** | Kim, ne zaman, hangi veriye/işleme erişti — değiştirilemez log | KVKK m.12, GDPR m.32; Part 11 bkz. §6 |
| Şifreleme | Transit'te TLS 1.2+, durağan veride AES-256; anahtar yönetimi (KMS) | GDPR m.32 — doğrulanmalı |
| Erişim kontrolü | RBAC, MFA, en az yetki prensibi, SSO | GDPR m.32 |
| Pseudonimleme/anonimleştirme | Mümkün olan yerlerde | GDPR m.32(1)(d)... doğrulanmalı |
| Sözleşme/izin yönetimi | DPA'yı ürün içi e-imza ile imzalatma | GDPR m.28 |

## 6. İlaç / Medikal Cihaz Müşterisi Gelirse: 21 CFR Part 11 + GxP

- **21 CFR Part 11 (FDA):** FDA "predicate rules" kapsamındaki elektronik kayıtlar için geçerlidir. Gereksinimler: **değiştirilemez audit trail** (kim/ne/ne zaman/neden), **e-imza** (iki bileşenli: bilgi + PIN), kayıtların korunması, erişim kontrolü, otorite kontrolleri, personel eğitimi. Hangi müşterinin kayıtlarının kapsama girdiği müşterinin hukuki değerlendirmesi — **doğrulanmalı**.
- **Sistem doğrulama (GxP):** GAMP 5'e göre kategori belirleme; **IQ/OQ/PQ** (kurulum/operasyonel/performans kalifikasyonu); change control; SOP'lar; URS/FS/DS dokümantasyonu. Ürün olarak: immutable audit log, e-imza entegrasyonu (örn. nitelikli e-imza sağlayıcıları — doğrulanmalı), validasyon dokümanı desteği (ürün master validasyon planı) — roadmap kararı.
- **Pratik etki:** İlaç/medikal segmentine satış yapılacaksa ürünün "Part 11-uyumlu modu" (audit trail zorunlu, e-imza zorunlu, veri silme kısıtlı) ve validasyon paketi gerekir. Bu, hedef pazar kararına bağlı — avukat + kalite ekibiyle doğrulanmalı.

---

## Özet
- Biz müşteri verilerinde **veri işleyen**, kendi verilerimizde **veri sorumlusu** — DPA'da net.
- Bulut: varsayılan **AB/TR**, ABD'ye aktarım SCC + TIA ile — KVKK m.9 güncel metinden doğrulanmalı.
- Ürün: bölge seçimi, dışa aktarma, silme akışı, audit log, şifreleme, RBAC/MFA şart.
- GxP/Part 11: segment kararı sonrası validasyon + immutable audit trail + e-imza.

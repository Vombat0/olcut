# OSS License Audit — Bağımlılık Lisans Uyumu Ön Değerlendirmesi

**Ürün:** "Ölçüt" / `olcut` — ticari (abonelik + freemium) SaaS, kapalı kaynak kod
**Tarih:** 2026-11-29
**Durum:** ÖN DEĞERLENDİRME — avukat görüşü yerine geçmez. Lisans metinleri hatırlanarak yazılmamıştır; emin olunmayan noktalar "**resmî lisans metninden doğrulanmalı**" ile işaretlenmiştir. Kaynaklar: PyPI/GitHub LICENSE dosyaları (pydantic, next.js 2026-11'de doğrulandı), yaygın lisans bilgi bankaları.

---

## 1. Planlanan Yığının Lisans Denetimi

| Paket | Lisans | Ticari kapalı kaynak ürün OK? | Atıf / bildirim yükümlülüğü | Patent maddesi | Copyleft riski | Notlar |
|---|---|---|---|---|---|---|
| numpy | BSD-3-Clause | **EVET** | Copyright bildirimi + lisans metni (NOTICE/THIRD-PARTY dosyası) | BSD-3'te **açık patent hibesi yoktur** — resmî metinden doğrulanmalı | Yok | Transitive: yok (temel paket) |
| pandas | BSD-3-Clause | **EVET** | Aynısı | Yok — doğrulanmalı | Yok | Transitive: numpy, python-dateutil (BSD-3 **veya** Apache-2.0 dual — doğrulanmalı), pytz (MIT) |
| scipy | BSD-3-Clause (eski sürümlerde SciPy-özel BSD-benzeri lisans) | **EVET** | Aynısı | Yok — doğrulanmalı | Yok | Sürüm bazlı kontrol: resmî depo LICENSE dosyasından doğrulanmalı |
| statsmodels | BSD-3-Clause | **EVET** | Aynısı | Yok — doğrulanmalı | Yok | Transitive: pandas, scipy, patsy (lisansı — doğrulanmalı) |
| fastapi | MIT | **EVET** | Copyright + permission bildirimi (MIT metni) | MIT'te açık patent maddesi **yoktur** — resOfficial metinden doğrulanmalı | Yok | Transitive: starlette (BSD-3), pydantic (MIT) |
| pydantic | **MIT (v2 — doğrulandı 2026-11: PyPI + GitHub LICENSE = MIT; pydantic-core da MIT)** | **EVET** | MIT bildirimi | Yok — doğrulanmalı | Yok | Sürüm kontrolü: kurulu sürümün LICENSE dosyası kontrol edilmeli; v1 de MIT idi — doğrulanmalı |
| uvicorn | BSD-3-Clause | **EVET** | BSD bildirimi | Yok — doğrulanmalı | Yok | Transitive: click (BSD-3), h11 (MIT) — doğrulanmalı |
| next.js | **MIT (doğrulandı 2026-11)** | **EVET** | MIT bildirimi | Yok — doğrulanmalı | Yok | **AYRI UYARI:** Vercel marka politikası — "Next.js"/"Vercel" ürün adında, domain'de, logoda kullanılamaz; sadece doğruluk ifadesi + zorunlu atıf satırı gerekir (vercel.com/legal/trademark-policy, doğrulandı). Lisans ≠ marka lisansı. |
| react | MIT + ek **PATENTS** dosyası (açık patent hibesi) | **EVET** | MIT bildirimi + PATENTS | **EVET** (React'ın ayrı PATENTS dosyası açık hibe içerir) | Yok | React lisansı için resmî metin+PAtENTS dosyasından doğrulanmalı |
| tailwindcss | MIT | **EVET** | MIT bildirimi | Yok — doğrulanmalı | Yok | — |
| vega-lite | BSD-3-Clause | **EVET** | BSD bildirimi | Yok — doğrulanmalı | Yok | Transitive: vega, vega-* ailesi (çoğu BSD-3) — doğrulanmalı |
| echarts | **Apache-2.0** | **EVET** (kapalı kaynak dağıtıma izin verir) | LICENSE + **NOTICE** dosyasının kopyalanması; değişikliklerin belirtilmesi (madde 4) | **EVET — Apache-2.0 madde 3 açık patent hibesi içerir** | Yok | Resmî Apache-2.0 metninden doğrulanmalı |
| duckdb | MIT | **EVET** | MIT bildirimi | Yok — doğrulanmalı | Yok | Transitive: doğrulanmalı |
| apache arrow | **Apache-2.0** | **EVET** | LICENSE + NOTICE; değişikliklerin belirtilmesi | **EVET (madde 3)** | Yok | — |

### 1.1 Tüm permissive lisanslar için ortak yükümlülükler
1. **NOTICE / THIRD-PARTY / "Açık Kaynak Lisansları" dosyası** oluştur ve ürünle birlikte dağıt (masaüstü) veya web uygulamasında erişilebilir sayfada göster (SaaS). İçerik: her paket adı, sürüm, lisans türü, copyright sahibi, lisans metni bağlantısı/kopyası.
2. Apache-2.0 paketlerde ek olarak **NOTICE dosyasının birebir kopyası** ve varsa yapılan değişikliklerin kaydı (madde 4a) — resmî Apache-2.0 metninden doğrulanmalı.
3. Lisans metinlerini **değiştirme**; kodda yapılan değişiklikleri (varsa) belirt.
4. Marka/attribution: "Next.js"/"Vercel" marka kuralları ayrıdır (bkz. tablo) — doğrulanmalı.

### 1.2 Transitive (dolaylı) bağımlılık uyarısı — KRİTİK
Yukarıdaki liste **doğrudan** bağımlılıklar içindir. Gerçek zincirde düzinelerce transitive paket vardır (örn. python-dateutil, pytz, starlette, click, h11, annotated-types, typing-extensions, vega ailesi). Bu yüzden:
- **SBOM** (Software Bill of Materials) üret: Syft / `pip-licenses` / `licensecheck` (Python), `license-checker` (npm).
- CI'a **lisans tarayıcı kapısı** ekle (örn. FOSSA, ORT, veya licensecheck + izin listesi) — yasaklı lisans girerse build kırılsın.
- Her release öncesi tarama raporunu arşivle.

---

## 2. UZAK DURULMASI Gereken Lisanslar (yasak listesi)

| Lisans | Neden uzak durulmalı | Sınıflandırma |
|---|---|---|
| **AGPL-3.0** | Güçlü copyleft; madde 13 SaaS'te bile kaynak kodun açılmasını tetikleyebilir — abonelik ürünümüzle uyumsuz | **KULLANMA** |
| **GPL-3.0** | Dağıtılan kapalı kaynak yazılımda güçlü copyleft (bağlı kodun açılması); Python bağlama nüansları — doğrulanmalı ama pratikte kaçın | **KULLANMA** |
| **SSPL** (MongoDB vb.) | "Sunucu olarak hizmet sunma" yasağı içerir — SaaS abonelik modelimiz tam olarak bu | **KULLANMA** |
| **BUSL** (Business Source License) | OSI onaylı değil; "change date"e kadar ticari kullanım yasak — ticari ürün için uygun değil | **KULLANMA** |
| **Commons Clause** | "Satış"ı yasaklıyor — abonelik satışıyla doğrudan çelişir | **KULLANMA** |
| **Elastic License 2.0 (ELv2)** | OSI onaylı değil; yönetilen-hizmet olarak sunma yasağı — SaaS için uygun değil (örn. bazı Elasticsearch/OpenSearch sürümleri) | **KULLANMA** |
| **CC BY-NC / CC BY-ND** | Ticari kullanımı (NC) veya türev üretimi (ND) yasaklar — ticari ürün/veri için uygun değil | **KULLANMA** |
| **Sleepycat License** | GPL-benzeri, veri tabanı katmanında kaynak açma riski | **KULLANMA** |
| **LGPL-2.1/3.0** | Zayıf/dosya copyleft; dinamik bağlama genelde OK, statik bağlama/derleme riski | **DİKKATLİ KULLAN** (mümkünse kaçın) |
| **MPL-2.0** | Dosya bazlı copyleft: değiştirilen dosyalar açılmalı | **DİKKATLİ KULLAN** (değişiklik yapacaksan kaynak aç) |
| **CC0 / Public Domain / Unlicense** | Hiçbir yükümlülük yok | **KULLANILABİLİR** |
| **PSF-2.0** (Python'un kendi lisansı) | Permissive, ticari kullanıma açık | **KULLANILABİLİR** |

---

## 3. Sonuç Tablosu

| Sınıf | Paketler | Eylem |
|---|---|---|
| ✅ **Kullanılabilir** | numpy, pandas, scipy, statsmodels, fastapi, pydantic (MIT), uvicorn, next.js (MIT), react (MIT+PATENTS), tailwindcss, vega-lite, duckdb — ve Apache-2.0: echarts, arrow | Kullan; NOTICE/THIRD-PARTY dosyası + SaaS içi "Açık Kaynak Lisansları" sayfası + CI lisans taraması zorunlu |
| ⚠️ **Dikkatli kullan** | LGPL, MPL-2.0, PSF-2.0 (ve benzeri zayıf copyleft/permissive karışımları) | Sadece transitively gelirse; mümkünse alternatif paket seç; değişiklik yapılacaksa kaynak açma yükümlülüğü — doğrulanmalı |
| ❌ **Kullanma** | AGPL-3.0, GPL-3.0, SSPL, BUSL, Commons Clause, Elastic License 2.0, CC BY-NC/ND, Sleepycat | Bağımlılık zincirine girmesin; CI'da yasak liste; girerse paketi değiştir |

**Genel kanaat:** Planlanan yığın (MIT / BSD-3 / Apache-2.0) ticari kapalı kaynak SaaS için **uygundur**; tek kalıcı yükümlülük bildirim/attribution (NOTICE) ve transitive tarama. Bu kanaat avukat tarafından resmî lisans metinleriyle doğrulanmalıdır.

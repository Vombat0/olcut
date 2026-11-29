# Checklist for Lawyer — Avukata Götürülecek 15 Madde

**Ürün:** "Ölçüt" / `olcut` — SPC & kalite analizi SaaS (ticari, global)
**Tarih:** 2026-11-29
**Kural:** "Doğrulanmalı" = avukat tarafından resOfficial kaynaklardan teyit edilmeli. Bu rapor avukat görüşü yerine geçmez.

| # | Soru | Neden önemli | Hangi belgeye bakılmalı |
|---|---|---|---|
| 1 | "Ölçüt" / "Olcut" için marka tescil stratejisi (kelime + figuratif logo; sınıf 9/42 birincil, 35/41 ikincil) nasıl olmalı? Jenerik "ölçüt" kökü nedeniyle ayırt edicilik ret riski nedir? | Ürün adı tüm varlığın temeli; geç fark edilen yanlış isim maliyetlidir (yeniden adlandırma) | `branding.md` §1-3 + TÜRKPATENT e-Arama çıktısı |
| 2 | Seçilen alternatif adın (örn. ProsesX / Kalibra) TR + AB (EUIPO) + ABD (USPTO) + WIPO Madrid temizliği nasıl doğrulanır? | Global satış hedefi; erken temizlik sonradan doğacak sorunları önler | `branding.md` §4-5 arama raporları (TMview, tmsearch.uspto.gov/TSDR, WIPO Global Brand DB) |
| 3 | Alan adı ve sosyal medya handle stratejisi; olcut.com / alternatif .com/.io müsaitliği ve marka-alan adı uyumu? | Alan adı marka tecavüzü/UDRP riski yaratabilir | Domain registrar/WHOIS raporu (doğrulanmalı) + `branding.md` §2 |
| 4 | Minitab (ve JMP, Statgraphics, OriginLab vb.) ürün/özellik adlarıyla çakışma; "Capability Sixpack®", "Sixpack™", "StatGuide™", "CART®", "Random Forests®" gibi tescilli kalıplardan kaçınma yeterli mi? | Minitab TR'de de tescilli; 38 aktif USPTO markası var; jenerik sandığımız algoritma adları (CART, RF) tescilli | `trademark-avoidance.md` §1-3 (Minitab res-official trademark listesi ile doğrulandı) |
| 5 | Karşılaştırmalı reklamda rakip markanın (Minitab) kullanımı TR ve ABD'de hangi sınırlar içinde hukuka uygun? "Minitab'tan içe aktarma" gibi nominatif kullanımlar? | Pazarlama malzemelerinde hukuki risk | `trademark-avoidance.md` §4 + SMK/reklam mevzuatı — doğrulanmalı |
| 6 | OSS lisans uyumu: planlanan yığın (MIT/BSD-3/Apache-2.0) ticari kapalı kaynak SaaS için uygun mu? NOTICE/THIRD-PARTY yükümlülükleri ve ürün içi "Açık Kaynak Lisansları" sayfası yeterli mi? | Lisans ihlali tazminat + itibar riski | `oss-license-audit.md` §1 + SBOM/lisans tarayıcı raporu (pip-licenses, licensecheck, FOSSA/ORT) |
| 7 | Transitive bağımlılıklar içinde AGPL/SSPL/BUSL/Commons Clause/ELv2/CC-NC girmediğinin kanıtı (CI license-gate) nasıl sağlanır? | SaaS için AGPL/SSPL kaynak açma/as-a-service yasağı tetikler | `oss-license-audit.md` §1.2 + §2 yasak listesi + CI raporu |
| 8 | KVKK: veri işleyen sıfatıyla yükümlülükler, VERBİS kaydı (veri sorumlusu olarak hangi veriler için), m.12 güvenlik önlemleri yeterli mi? | KVKK idari para cezaları; üretim verisi hassas veri değil ama sistematik işlenir | `data-protection.md` §1, §4 + KVKK uyum belgesi taslağı + teknik/idari önlemler belgesi |
| 9 | KVKK m.9 (2024 değişikliği sonrası güncel haliyle) yurt dışı aktarım mekanizması: hangi sunucu lokasyonları sorunlu, standart sözleşme/Kurul onayı gerekir mi? | Bulut (AB dışı) barındırmada idari ceza riski | `data-protection.md` §2 + hosting lokasyonları listesi + KVKK güncel metni — doğrulanmalı |
| 10 | GDPR: DPA (m.28) taslağı, SCC (2021/914) imzalama süreci, EU-ABD DPF kapsamı, aktarım etki değerlendirmesi (TIA) — hangileri pratikte yeterli? | AB müşterileri için AB idari cezaları (ciro %4'e kadar) | `data-protection.md` §2, §4 + DPA taslağı + SCC metni |
| 11 | Alt işleyen (sub-processor) listesi ve müşteri onay mekanizması (önceden genel izin + itiraz hakkı) nasıl kurgulanmalı? | Hosting, e-posta, analitik gibi tüm tedarikçiler alt işleyen sayılır | `data-protection.md` §4 madde 3 + tedarikçi/hosting listesi |
| 12 | Veri ihlali (breach) bildirim süreci: GDPR 72 saat, KVKK "en kısa sürede" — olay müdahale planı ve roller kimde? | Bildirim yükümlülüğü ihlali ek ceza doğurur | `data-protection.md` §4 madde 5 + olay müdahale planı (doğrulanmalı) |
| 13 | Saklama/silme/yedekleme politikası (örn. fesihten sonra 30 gün; yedekte 90 gün) hukuka uygun mu? Silme hakkı (GDPR m.17/KVKK m.11) teknik olarak nasıl karşılanıyor? | Storage limitation ilkesi; silme hakkı ihlali yaygın ceza sebebi | `data-protection.md` §3, §5 + saklama politikası taslağı + ürün silme akışı dokümanı |
| 14 | İlaç/medikal cihaz (GxP) müşteri segmenti hedefleniyor mu? 21 CFR Part 11 uyumu (audit trail, e-imza, validasyon IQ/OQ/PQ) ürün roadmap'ine girmeli mi? | Part 11 ihlali pazardan men; validasyon maliyetli ama segment kârlı | `data-protection.md` §6 + hedef pazar kararı + ürün roadmap |
| 15 | Sözleşme seti: SaaS abonelik sözleşmesi (ToS), gizlilik politikası, DPA, SLA; çalışan fikri hak devri (iş sözleşmesi ekleri); OSS katkı politikası/CLA gerekiyor mu? | Sözleşmesiz ticari satış hukuki boşluk; çalışan kodunun hakları şirkette olmalı | `data-protection.md` §4 (DPA maddeleri) + ToS/gizlilik taslakları + IK/iş sözleşmesi ekleri — doğrulanmalı |

---

## SON ÖZET (iş bitince istenen)

### 🏷️ En iyi 3 isim önerisi
1. **ProsesX** — düşük risk; "proses" jenerik ama bileşik ad ayırt edici; X (X̄-R) SPC çağrışımı anında; kısa ve global telaffuzlu.
2. **Kalibra** — düşük-orta risk; kalibrasyon/kalite çağrışımı güçlü; uydurma yazılış ayırt edici; mevcut marka kontrolü şart (doğrulanmalı).
3. **Olcut** — mevcut kod adının ASCII hali; global uyumlu; ama jenerik "ölçüt" kökeninden doğan ayırt edicilik (tescil ret) riski ve TR dışı telaffuz sorunu taşır (orta risk).

### ⚠️ En yüksek riskli 3 lisans / terim
1. **AGPL-3.0 / SSPL** (lisans) — SaaS modelimiz için kaynak açma / "hizmet olarak sunma" yasağı tetikler; transitive bağımlılık zincirinde gizlenebilir → CI license-gate şart.
2. **"Capability Sixpack® / Sixpack™"** (Minitab terimi) — jenerik sandığımız pek çok Minitab kalıbı (StatGuide™, ReportPad™, ve **CART® / Random Forests®** gibi algoritma adları dahil) tescillidir; Minitab TR'de de tescilli → ürün/özellik adlarında kesinlikle kaçınma.
3. **BUSL / Commons Clause / Elastic License 2.0** (lisans) — ticari satış ve SaaS sunumu doğrudan yasaklıyor; OSI onaylı değil; bağımlılık zincirine girmesin.

### 🚨 Avukata gitmeden önce mutlaka çözülmesi gereken 3 madde
1. **Nihai isim seçimi + ön arama:** TÜRKPATENT e-Arama + TMview + USPTO tmsearch ile 3 adayın (ProsesX / Kalibra / Olcut) sınıf 9/42 temizliği + alan adı müsaitliği — yanlış isim erken değil, geç fark edilirse maliyetli olur (domain, kod adı, UI, baskı).
2. **Lisans kanıtı:** SBOM + CI lisans taraması ile tüm zincirde (transitive dahil) AGPL/SSPL/GPL/BUSL/Commons Clause/ELv2/CC-NC **olmadığının** belgelenmesi + NOTICE/THIRD-PARTY dosyasının ve SaaS içi açık kaynak sayfasının yayına alınmadan hazır olması.
3. **DPA + yurt dışı aktarım mekanizması:** Müşteri DPA taslağı (KVKK m.12 / GDPR m.28) + hangi lokasyonlarda barındırma yapılacağının kararı + KVKK m.9 güncel metniyle uyumlu aktarım hukuki zemini (SCC/TIA) — **ilk ücretli müşteri öncesi** çözülmeli.

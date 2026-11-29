# Ölçüt — Türkçe Arayüz Sözlüğü

**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Kapsam:** Arayüzde kullanılan istatistiksel ve kalite terimlerinin **tek doğruluk kaynağı**. Kod, tasarım ve dokümantasyon bu dosyayı referans alır.

**Kural:** Aşağıdaki tabloda tanımlı terimlerin arayüzde **kendi karşılıklarıyla** kullanılması zorunludur. Bir terim listede yoksa arayüze girmeden önce buraya eklenir.

---

## 1. Ürün ve özellik adları

| İngilizce | Türkçe arayüz karşılığı | Açıklama |
|---|---|---|
| Product / app | **Ölçüt** | Ürün adı; logotype, büyük harf, değişmez. |
| Quality dashboard | **Kalite Panosu** | Kontrol kartı + süreç yeterliliği + dağılımın tek ekrandaki karar görünümü. |
| Confidence card | **Güven Kartı** | Sonucun güvenilirliğini, kanıtı ve çözümü gösteren üst kart. |
| Diagnostic report | **Tanı Raporu** | Analiz sonuçlarının paydaşa sunulabilir belge hâli. |
| Worksheet | **Veri tablosu** | Yüklenen ham verinin okunduğu ve düzenlendiği tablo. |
| Command palette | **Komut paleti** | `Ctrl+K` ile açılan arama/komut alanı. |

---

## 2. Analiz ve istatistik terimleri

| İngilizce | Türkçe arayüz karşılığı | Kısa açıklama |
|---|---|---|
| Capability | **Süreç Yeterliliği** | Sürecin tolerans bandına ne kadar uyduğunu ölçen analiz grubu (Cp, Cpk, Pp, Ppk). |
| Capability index | **Yeterlilik indeksi** | Cp/Cpk gibi tek bir sayısal gösterge. |
| Control chart | **Kontrol Kartı** | Süreç kararlılığını zaman içindeki noktalarla gösteren grafik. |
| Control limit | **Kontrol sınırı** | Veriden hesaplanan, "bu sınırı aşan nokta özel neden işaretidir" kuralı taşıyan limit. |
| Upper Control Limit (UCL) | **Üst kontrol sınırı (UCL)** | Merkez çizgisinin üstündeki kontrol sınırı. |
| Lower Control Limit (LCL) | **Alt kontrol sınırı (LCL)** | Merkez çizgisinin altındaki kontrol sınırı. |
| Center Line (CL) | **Merkez çizgisi (CL)** | Sürecin tahmini merkezi (X̄). |
| Specification limit | **Tolerans sınırı** | Müşteri/mühendislik tarafından belirlenen üst/alt tolerans (LSL/USL). |
| Upper Specification Limit (USL) | **Üst tolerans sınırı (USL)** | Ürünün aşmaması gereken üst değer. |
| Lower Specification Limit (LSL) | **Alt tolerans sınırı (LSL)** | Ürünün inmemesi gereken alt değer. |
| Subgroup | **Alt grup** | Aynı koşullarda üretilmiş, birlikte değerlendirilen ölçüm kümesi (boyutu: n). |
| Subgroup size | **Alt grup boyutu** | Bir alt gruptaki ölçüm sayısı. |
| Individuals chart | **Bireysel değerler kartı (I)** | Alt grup oluşturulmadan her ölçümün tek tek çizildiği kart. |
| Moving Range chart | **Hareketli aralık kartı (MR)** | Ardışık iki ölçüm farkının çizildiği kart. |
| I-MR chart | **I-MR kontrol kartı** | Bireysel değerler ve hareketli aralık kartlarının birlikte kullanımı. |
| X̄-R chart | **X̄-R kontrol kartı** | Alt grup ortalaması ve aralık kartları. |
| X̄-S chart | **X̄-S kontrol kartı** | Alt grup ortalaması ve standart sapma kartları. |
| p / np / c / u chart | **P / NP / C / U kontrol kartı** | Nitelik (sayımla ölçülen) süreçler için kontrol kartları. |
| Run chart | **Koşu grafiği** | Medyan çevresindeki koşu sayısını ve trendi gösteren grafik. |
| Run rule | **Koşu kuralı** | Belirli sayıda ardışık noktanın özel bir örüntü oluşturması hâli. |
| Nelson rules / Western Electric rules | **Nelson / Western Electric kuralları** | Kontrol kartındaki 8 özel neden kuralı. |
| Violation | **İhlal** | Bir kontrol kuralının sağlanması (nokta limit dışında, trend, kayma…). |
| Special cause | **Özel neden** | İşletme içi, açıklanabilir bir olaydan kaynaklanan sapma. |
| Common cause variation | **Ortak neden değişimi** | Sürecin doğal, rastlantısal salınımı. |
| Process stable | **Süreç kararlı** | Kontrol kartında özel neden bulunmaması. |
| Process out of control | **Süreç kararlı değil** | En az bir kontrol kuralının ihlal edilmesi. |
| Assumption | **Varsayım** | Bir yöntemin geçerli sayılması için sağlanması gereken koşul. |
| Assumption check | **Varsayım kontrolü** | Varsayımların tek tek test edilip kanıtlanması. |
| Normality test | **Normallik testi** | Verinin normal dağılıma uyup uymadığını test eden yöntem. |
| Anderson-Darling | **Anderson-Darling** | Normallik için kullanılan test adı (değiştirilmez). |
| Jarque-Bera | **Jarque-Bera** | Normallik için kullanılan test adı (değiştirilmez). |
| Shapiro-Wilk | **Shapiro-Wilk** | Normallik için kullanılan test adı (değiştirilmez). |
| Independence | **Bağımsızlık** | Ölçümlerin birbirinden etkilenmemesi özelliği. |
| Run test | **Koşu testi** | Bağımsızlığı sınayan test. |
| Outlier | **Aykırı değer** | Verinin genel dağılımından belirgin şekilde sapan ölçüm. |
| Histogram | **Histogram** | Değerlerin aralıklara göre sayım dağılımı. |
| Boxplot | **Kutu grafiği (boxplot)** | Medyan, çeyrekler ve uç değerleri gösteren grafik. |
| Pareto chart | **Pareto grafiği** | Kusur sıklığının kümülatif yüzdesiyle gösterildiği grafik. |
| Scatter plot | **Saçılım grafiği** | İki değişken arasındaki ilişkiyi gösteren grafik. |
| Correlation | **Korelasyon** | İki sayısal değişken arasındaki doğrusal ilişki gücü. |
| Regression | **Regresyon** | Bir değişkenin başka bir değişken üzerindeki etkisini modelleyen yöntem. |
| Confidence interval | **Güven aralığı** | Tahminin belirli bir olasılıkla içinde bulunduğu aralık. |
| p-value | **p değeri** | Test istatistiğinin null hipotezi altında görülme olasılığı. |
| Significance level (α) | **Anlamlılık düzeyi (α)** | Yanlış karar riski üst sınırı (varsayılan 0,05). |
| Sigma (σ) | **σ (sigma)** | Sürecin yayılım ölçüsü; "σ (alt grup içi)" ve "σ (genel)" ayrımı açık yazılır. |
| Within sigma | **Alt grup içi σ** | Kısa dönemli (within) yayılım; Cpk için kullanılır. |
| Overall sigma | **Genel σ** | Uzun dönemli (overall) yayılım; Ppk için kullanılır. |
| Transformation (Box-Cox) | **Dönüşüm (Box-Cox)** | Veriyi normal dağılıma yaklaştıran dönüşüm. |
| Non-normal capability | **Normal olmayan dağılımda yeterlilik** | Perzentil tabanlı yeterlilik hesabı. |
| PPM / DPMO | **PPM / DPMO** | Bir milyon / on milyon fırsatta beklenen hata sayısı. |
| Yield | **Uygunluk (verim)** | Toleransa uyan parça oranı. |
| Critical process characteristic | **Kritik ürün özelliği (CTQ)** | Müşteri için belirleyici ölçüm. |

---

## 3. Veri tablosu ve giriş terimleri

| İngilizce | Türkçe arayüz karşılığı | Kısa açıklama |
|---|---|---|
| Data set | **Veri seti** | Yüklenen veri dosyasının/bloğunun adı. |
| Column | **Kolon** | Veri tablosundaki sütun. |
| Row | **Satır** | Veri tablosundaki kayıt (ölçüm). |
| Column type | **Kolon tipi** | Sayısal, metin, tarih, mantıksal. |
| Numeric / continuous | **Sayısal** | Sürekli ölçülen değer. |
| Categorical / text | **Metin (kategorik)** | Sınıf belirten değer (Parti, Makine). |
| Date / timestamp | **Tarih / zaman damgası** | Ölçüm zamanı. |
| Boolean | **Mantıksal** | Evet/Hayır. |
| Response variable | **Yanıt (ölçüm)** | Analizde incelenecek sayısal kolon. |
| Factor / grouping variable | ** Faktör (gruplama)** | Veriyi gruplara ayıran kolon. |
| ID / index | **Sıra numarası** | Kayıt sırası. |
| Missing value | **Eksik değer** | Boş hücre; analiz öncesi doldurulur veya atlanır. |
| Filter | **Hızlı filtre** | Satırları anında süzen arama/koşul alanı. |
| Sort | **Sırala** | Artan/azalan sıralama. |
| Export / import | **Dışa aktar / içe aktar** | CSV, XLSX, PDF, HTML. |
| Preview | **Önizleme** | Yüklenen verinin ilk satırlarının gösterimi. |

---

## 4. Arayüz terimleri ve eylemler

| İngilizce | Türkçe arayüz karşılığı | Kısa açıklama |
|---|---|---|
| Run analysis | **Analizi çalıştır** | Seçilen analizi başlatan birincil eylem. |
| Re-run | **Yeniden çalıştır** | Aynı ayarlarla hesabı tekrarlar. |
| Configure | **Yapılandır** | Parametreleri düzenleme paneli. |
| Live preview | **Canlı önizleme** | Parametre değişince güncellenen ön izleme. |
| Add to report | **Rapora ekle** | Sonucu Tanı Raporu'na bölüm olarak ekler. |
| Add section | **Bölüm ekle** | Rapora yeni bölüm ekler. |
| Decision box | **Karar kutusu** | Panoda sürecin durumunu tek cümleyle bildiren kutu. |
| Check / validation | **Kontrol** | Veri veya sonuç doğrulama adımı. |
| Evidence | **Kanıt** | Bir kontrolün sonucunu destekleyen sayısal bulgu. |
| Remedy / action | **Çözüm / düzeltici aksiyon** | Sorunu giderecek önerilen eylem. |
| Reference only | **Yalnızca referans** | Karar için kullanılamayan, karşılaştırma amaçlı değer rozeti. |
| Bookmark / pin | **Sabitle** | Kartı veya sekmeyi üstte tut. |
| Empty state | **Boş durum** | Veri/sonuç yokken gösterilen yönlendirme ekranı. |
| Skeleton | **Yükleniyor iskeleti** | Bekleme sırasında ekran yapısını gösteren bloklar. |
| Toast | **Bildirim** | Kısa sistem mesajı. |
| Tooltip | **İpucu** | Bir öğenin kısa açıklaması. |
| Shortcut | **Kısayol** | Klavye kombinasyonu. |
| Theme (light/dark) | **Tema (açık/koyu)** | Görünüm modu. |
| Density | **Yoğunluk** | Satır yüksekliği seçeneği (sıkı/rahat). |
| Role assignment | **Rol ataması** | Kolonun analizdeki görevini belirleme. |
| Warning | **Uyarı** | Sonucu değiştirmeyen ama dikkat gerektiren bulgu. |
| Error | **Hata** | Analizin tamamlanmasını engelleyen sorun. |

---

## 5. Karar ve durum metinleri (şablonlar)

| Durum | Arayüz metni |
|---|---|
| Tüm kontroller geçti | "Sonuç güvenilir. Süreç kararlı, varsayımlar sağlandı." |
| Uyarı var | "Sonuç var, dikkat gerekiyor." |
| Kritik ihlal var | "Sonuç var, dikkat gerekiyor." + "Süreç kararsız: {ihlal sayısı} ihlal bulundu." |
| Sonuç güvenilmez | "Sonuç güvenilmez. {gerekçe}" |
| Kararsız süreç | "Kararsız — süreç kontrol altında değil." |
| Kararlı ve yeterli | "Kararlı ve yeterli." |
| Kararlı ama yetersiz | "Kararlı ama yetersiz — süreç yeterliliği hedefin altında." |
| Hesaplanamayan metrik | "Hesaplanamadı — {gerekçe}" |
| Referans değer | "Yalnızca referans — süreç kararlı olmadığı için karar için kullanılamaz." |

**Güven Kartı durumları (sabit):** `Tamam` (ok) · `Dikkat` (uyarı) · `Risk` (hata).

---

## 6. Yazım, sayı ve biçim kuralları

| Konu | Kural | Örnek |
|---|---|---|
| Ondalık ayırıcı | Nokta değil **virgül** | `10,02` |
| Binlik ayırıcı | **Nokta** | `12.480` |
| Ondalık basamak | Sütun boyunca sabit; küçük değerlerde `0,077` | `0,077 mm` |
| Negatif sayı | Unicode eksi `−` | `−0,04` |
| Aralık | Kısa tire `–` (en dash) | `9,75–10,25 mm` |
| Birim | Sayıdan sonra boşluk, ince ayraç yok | `10,38 mm`, `%3,21`, `0,077 mm` |
| Yüzde | Sayıdan önce boşluk yok | `%99,85` |
| Tarih | `GG.AA.YYYY` | `28.11.2026` |
| Saat | `SS:dd` | `14:32` |
| Tarih + saat | `GG.AA.YYYY SS:dd` | `28.11.2026 14:32` |
| p değeri | `p = 0,074` (eşittir boşluklu) | `p = 0,074` |
| Karşılaştırma | `>` / `<` yerine Türkçe sözcük gerekmez; sembol korunur | `Cpk < 1,33` |
| Yüzdeler | Tam sayı gerekiyorsa yazıyla değil rakamla | `%80` |
| Başlık | Her kelime büyük harfle değil, **sadece ilk kelime** büyük | "Süreç yeterliliği özeti" |
| Düğme metni | Fiil + nesne | "Analizi çalıştır", "Rapora ekle" |
| Hata mesajı | Ne oldu + ne yapmalı | "Alt sınır üst sınırdan büyük olamaz." |
| Uyarı metni | Olay + olası sonuç | "15 gözlem, önerilen 20'nin altında — limitler geçici." |
| Jargon | İlk kullanımda parantez içinde açıklama | "Süreç yeterliliği (Cp/Cpk)" |

---

## 7. Sık kullanılan tam cümleler (mikrometin)

**Yükleme**
- "CSV ayrıştırılıyor…" / "Sonuç hesaplanıyor…" / "Grafik çiziliyor…"

**Boş durum**
- "Henüz veri yok. CSV yükle ya da örnek veri setiyle başla."
- "Bu filtreyle eşleşen satır yok."
- "Seçtiğin kriterlere uyan analiz yok. Tüm analizleri göster."

**Hata**
- "Analiz hesaplanamadı. Tekrar dene."
- "Veri kaynağına ulaşılamadı. Bağlantını kontrol et."
- "Bu kolon sayısal analiz için uygun değil."

**Onay**
- "15 satır silinecek. Bu işlem geri alınamaz." → düğmeler: "Sil" / "Vazgeç"

**Başarı**
- "Bölüm Tanı Raporu'na eklendi."
- "Analiz sonucu güncellendi."

**Klavye ipucu**
- "Komut paletini aç: Ctrl+K"
- "Analizi çalıştır: Ctrl+Enter"
- "Yardım: ?"

---

## 8. Kaçınılan terimler

| Kaçınılan | Kullanılacak | Neden |
|---|---|---|
| Capability | Süreç Yeterliliği | Teknik jargon; hedef kitle mühendis ama ilk temas sade dil olmalı. |
| Control chart | Kontrol Kartı | Doğrudan çeviri, yerleşik. |
| Subgroup | Alt Grup | Yerleşik SPC terimi. |
| Assumption | Varsayım | Sade dil. |
| Run chart | Koşu Grafiği | "Koşu" kelimesi Türkçede de anlaşılır. |
| Sixpack / Assistant (Minitab) | — | Tescilli marka adları **kullanılmaz**. Ölçüt'ün karşılıkları: **Kalite Panosu**, **Güven Kartı**, **Tanı Raporu**. |
| Out of spec → "hatalı" | Tolerans dışında | Teknik olarak doğru; "hatalı" yalnızca karar bağlamında. |
| Dashboard | Pano | "Kalite Panosu" özel adı olarak kullanılır. |
| Widget, tile | Kart, blok | Türkçe arayüzde "kutu" yeterli. |
| Submit | Gönder | Gönderme eylemi yok; "Çalıştır" / "Kaydet" kullanılır. |

---

## 9. Terim eşleme (koda yansıma notu)

| Arayüz karşılığı | API / iç model anahtarı |
|---|---|
| Süreç Yeterliliği | `capability` |
| Kontrol Kartı | `controlChart` |
| Alt grup | `subgroup` |
| Varsayım | `assumption` |
| Güven Kartı | `confidenceCard` |
| Kalite Panosu | `qualityDashboard` |
| Tanı Raporu | `diagnosticReport` |
| İhlal | `violation` |
| Üst kontrol sınırı | `ucl` |
| Alt kontrol sınırı | `lcl` |
| Merkez çizgisi | `cl` |
| Tolerans sınırı | `specificationLimit` / `usl`, `lsl` |

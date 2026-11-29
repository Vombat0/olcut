# Ölçüt — Bileşen Envanteri

**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Token kaynağı:** [`tokens.json`](tokens.json)  
**İlkeler:** [`principles.md`](principles.md)  
**Ekranlar:** [`screens.md`](screens.md)

> Her bileşen için zorunlu alanlar: **Ad · Amaç · Varyantlar · Durumlar · Erişilebilirlik**.  
> "Durumlar" satırı şu şemayla tanımlanır: `default / hover / active / focus / disabled / error` (yalnızca ilgili olanlar).

---

## 1. Buton

**Amaç:** Bir eylemi başlatır. Ekrandaki her buton tek bir eyleme karşılık gelir; ikonlu butonlarda ikon tek başına anlam taşımaz.

**Varyantlar**
| Varyant | Kullanım | Görünüm |
|---|---|---|
| `primary` | Ekrandaki tek ana eylem ("Analiz seç", "Çalıştır") | Dolgu `actionPrimary`, metin `actionPrimaryText`, radius `md`, yükseklik 36/40 |
| `secondary` | İkincil eylem ("Yeniden çalıştır", "Filtre ekle") | Şeffaf zemin, 1px `actionSecondaryBorder` |
| `ghost` | Üçüncül eylem ("Rapora ekle", "Kopyala") | Zemin yok, hover'da `actionGhostHover` |
| `danger` | Yıkıcı eylem ("Analizi sil") | `actionDanger` yalnızca onay diyaloğundan sonra |
| `icon` | Araç çubuğu ikonu (32×32) | Tooltip zorunlu |
| `segmented` | Görünüm anahtarı (Tablo / Grafik / Rapor) | Tek seferde bir seçili, `aria-pressed` |

**Durumlar**
- `default` — token değerleriyle.
- `hover` — birincilde `actionPrimaryHover` (140 ms), ikincilde `actionSecondaryHover`.
- `active` — birincilde `actionPrimaryActive`; hafif `scale(0.98)` yok, sadece renk değişimi (hareket duyarlılığı).
- `focus` — 2px `focusRing` halkası + 2px offset, her zaman görünür (`focus-visible`).
- `disabled` — `opacity: 0.5`, `cursor: not-allowed`, **tooltip ile gerekçe** ("Ölçüm sütunu seçilmedi").
- `error` (loading) — içerik değişmez, solda 14px spinner; tıklama kilitlenir, genişlik sabit kalır (layout shift yok).
- `loading` — `aria-busy="true"`, metin "Çalışıyor…" olarak değişir.

**Erişilebilirlik:** `<button type="button">`; yalnızca ikon içeren butonda `aria-label` zorunlu; kısayol gösteriliyorsa `aria-keyshortcuts="Control+Enter"`; buton metni fiil (`"Analizi çalıştır"`, `"Sil"` değil `"Sil"` yerine `"Analizi sil"`).

---

## 2. Select (Açılır liste)

**Amaç:** Sınırlı sayıda seçenekten tek birini seçtirir.

**Varyantlar**
- `single` — tek seçim (kart tipi).
- `multi` — çoklu seçim (kolonlar), sayacı gösterir ("3 kolon seçili").
- `searchable` — 8'den fazla seçenek varsa zorunlu (analiz seçici, kolon seçici).
- `inline` — form içi kompakt varyant (rapor ayarları).

**Durumlar**
- `default` — yükseklik 36, 1px `border`, radius `md`, sağda chevron ikonu.
- `hover` — `surfaceHover` zemin.
- `active` (açık) — `actionPrimary` kenarlık + açılır panel gölgesi `shadow-md`.
- `focus` — odak halkası; seçenek listesi açıkken `↑/↓` gezinme, `Enter` seçim, `Esc` kapatma, `Home/End` ilk/son.
- `disabled` — soluk, "Seçilmedi" ipucu.
- `error` — `danger` kenarlık + altında hata metni + `aria-invalid="true"`.
- `empty` — "Sonuç yok" durumu + "Filtreyi temizle" eylemi.

**Erişilebilirlik:** Native `<select>` tercih edilir; özel listebox ise `role="listbox"`, `role="option"`, `aria-expanded`, `aria-activedescendant` uygulanır. Seçili değer her zaman metin olarak görünür (renk kodlu parça yeterli değildir).

---

## 3. Sayı Girişi

**Amaç:** Tolerans sınırı, alt grup boyutu, hedef değer gibi sayısal parametre girişi.

**Varyantlar**
- `decimal` — ondalıklı, 2–4 basamak, Türkçe virgül kabul eder.
- `integer` — tam sayı (alt grup boyutu, pencere genişliği).
- `withUnit` — sağda birim etiketi (`mm`, `%`, `°C`).
- `paired` — LSL/USL gibi çift alan; tek etiket altında.

**Durumlar**
- `default` — sağa hizalı değer, `tabular-nums`, 1px kenarlık.
- `hover` — `borderStrong`.
- `active/focus` — `actionPrimary` kenarlık + odak halkası, seçim metni vurgulanır.
- `disabled` — soluk, "Hesaplanıyor" gibi gerekçe ipucu.
- `error` — kırmızı kenarlık + satır altında hata (`aria-describedby`): *"Alt sınır üst sınırdan büyük olamaz."*
- `empty` — placeholder "—" değil birim ipucu (`"10,00 mm"`).

**Erişilebilirlik:** `inputmode="decimal"`, `type="text"` + giriş maskeleme (yoksa `type="number"` yerine `text` kullanılır; `step`, `min`, `max` tanımlı). Değer değiştiğinde hesap **otomatik** güncellenir (`debounce` 300 ms) ve "Canlı önizleme güncellendi" `aria-live="polite"` ile duyurulur.

---

## 4. Kolon Seçici

**Amaç:** Analiz için veri kolonlarını seçmek ve rollerini atamak.

**Varyantlar**
- `sheet` — sol panelde çekmecede açılan tam liste (tüm kolonlar, tip rozetleriyle).
- `inline` — tablo başlığının altına açılan popover (tek kolon rolü).
- `chips` — seçili kolonların kırılma (wrap) chip listesi.

**Durumlar**
- `default` — her satır: sütun adı, tip rozeti (`Sayı`, `Metin`, `Tarih`, `Mantıksal`), veri önizlemesi (`10,02 · 9,98 · 10,14`).
- `hover` — satır zemin rengi; kaydırma çubuğu belirir.
- `active` — seçili satır `surfaceSelected` + onay kutusu işaretli.
- `focus` — klavye ile liste içinde gezinilir; odak satırı belirgin.
- `disabled` — analiz için uygun olmayan kolon (ör. yalnızca metin) gri ve gerekçeli: *"Bu kolon sayısal analiz için uygun değil."*
- `error` — rol ataması eksikse: *"Yanıt değişkeni seçilmedi."* + kırmızı işaret.

**Erişilebilirlik:** Çoklu seçim listesi `role="listbox" aria-multiselectable="true"`; her kolon `aria-selected` ile; arama kutusu `role="combobox"` + `aria-controls`. Seçim sayısı ekranda her zaman görünür ("3 kolon seçili").

---

## 5. Analiz Seçici

**Amaç:** Kullanıcının "ne yapmak istiyorum?" sorusunu analize dönüştürmek; menüyü ortadan kaldırmak.

**Varyantlar**
- `grouped` — kategori → analiz listesi (Süreç Kontrolü, Süreç Yeterliliği, Dağılım, İlişki, Raporlama).
- `search` — tek satır arama; yazarken sonuçlar anında filtrelenir (debounce 120 ms).
- `guide` — boş durumda "ne yapmak istiyorsun?" rehberi: 5 niyet kartı (Sürecim kararlı mı? / Toleransı karşılıyor mu? / Hangi kusur baskın? / İki değişken ilişkili mi? / Paydaşlara sun).
- `recent` — son kullanılan 5 analiz (hızlı tekrar).

**Durumlar**
- `default` — kategori başlıkları + öne alınan 4 analiz; arama kutusu odakta.
- `hover` — satır yükselir; kısayol ipucu (`Ctrl+Enter` ile çalıştır).
- `active` (seçili) — sol 3px `actionPrimary` şerit + arka plan `surfaceSelected`.
- `focus` — klavye ile gezinme; `Enter` seçer, `Ctrl+Enter` doğrudan çalıştırır.
- `disabled` — veri gereksinimi karşılanmayan analizler soluk + gerekçe ("En az 20 gözlem gerekiyor; 15 var").
- `error` — arama sonucu boşsa: *"'{sorgu}' ile eşleşen analiz yok"* + "Tüm analizleri göster".
- `empty` — veri yokken tüm liste devre dışı, gövde boş durum bileşenini gösterir.

**Erişilebilirlik:** Arama `role="combobox"`, sonuç listesi `role="listbox"`, aktif öğe `aria-activedescendant` ile; sonuç sayısı `aria-live="polite"` ile duyurulur ("7 sonuç"). Hiçbir zaman yalnızca ikonlu kategori başlığı kullanılmaz.

---

## 6. Sonuç Tablosu

**Amaç:** Hesaplanan sayıları (istatistikler, limitler, ihlaller) karşılaştırılabilir biçimde göstermek.

**Varyantlar**
- `stats` — özet tablo (Cp, Cpk, UCL, LCL…) 2–6 sütun.
- `detail` — nokta bazlı tablo (Sıra, Değer, MR, CL, UCL, LCL, Durum).
- `pivot` — sınıflandırma (Parti, Makine) bazında kırılım.
- `exportable` — dışa aktarım düğmesi eklenmiş varyant.

**Durumlar**
- `default` — başlıklar sabit (sticky), satır yüksekliği 40 (`cozy`).
- `hover` — satır `surfaceHover`; hangi satırla grafikte hangi nokta eşleştiği vurgulanır (tooltip).
- `active` — seçili satır `surfaceSelected`; grafikte o nokta vurgulanır.
- `focus` — hücre navigasyonu (`↑/↓` hücre, `Tab` sütun), odak hücre çerçevelenir.
- `disabled` — hesaplanamayan sütunlar "—" ve "Hesaplanamadı" ipucu.
- `error` — hesap hatası olan satın kırmızı sol kenarı + mesaj.
- `empty` — "Bu filtreyle eşleşen satır yok" + "Filtreyi temizle".

**Erişilebilirlik:** `<table>` + `<caption class="sr-only">`, `<th scope="col">`, satır başlığı `<th scope="row">`. **Sayısal hücreler sağa hizalı ve `font-variant-numeric: tabular-nums`**; ondalık basamak sütun boyunca sabit; negatif değerlerde `−` (ASCII eksi değil); sütun başlığına "Büyükten küçüğe sırala" düğmesi eklenir (`aria-sort`).

---

## 7. Güven Kartı

**Amaç:** Sonucun güvenilirliğini tek bakışta anlatmak: "bu sonucu karar için kullanabilir miyim?"

**Varyantlar / durumlar**
| Durum | Renk | Anlamı | Başlık kalıbı |
|---|---|---|---|
| `ok` | `success` | Tüm kontroller geçti, ihlal yok | "Sonuç güvenilir" |
| `caution` (Dikkat) | `warning` | Sonuç hesaplandı ama uyarı/ihlal var; karar öncesi aksiyon gerekli | "Sonuç var, dikkat gerekiyor" |
| `risk` (Risk) | `danger` | Sonuç güvenilmez; limitler geçersiz veya veri yetersiz | "Sonuç güvenilmez" |

- `default` — kart: sol 4px durum şeridi, ikon, başlık, 1–3 kanıt satırı, çözüm satırı, birincil eylem düğmesi.
- `hover` — kart gölgesi `sm → md`; eylem düğmesi belirginleşir.
- `active` — "Detayı göster" ile açılır/kapanır (varsayım listesi).
- `focus` — açılır bölme ve içindeki düğmeler klavyeyle erişilebilir.
- `disabled` — "Henüz analiz yok" durumunda nötr gri gövde.
- `error` — kartın kendisi hata taşımaz; hata ayrı **Bildirim** olarak gösterilir.

**Erişilebilirlik:** `role="status"` + `aria-live="polite"` (sonuç hesaplanınca duyurulur); durum **yalnızca renkle anlatılmaz** — ikon + metin etiketi ("Dikkat") + ikonun `aria-label`'ı. Renk körlüğü veya gri tonlama kontrolünde anlam korunur.

---

## 8. Varsayım Kontrol Satırı

**Amaç:** Her varsayımın durumunu, kanıtını ve çözümünü tek satırda göstermek.

**Varyantlar**
- `pass` — Geçerli (ok ikonu, `success`).
- `warn` — Sınırda/Uyarı (uyarı ikonu, `warning`).
- `fail` — Başarısız (çarpı ikonu, `danger`).
- `info` — Bilgi (nötr, ör. "Uygulanmadı").

**Durumlar**
- `default` — [durum rozeti] [varsayım adı + test adı] [kanıt: sayı] [çözüm: eylem metni].
- `hover` — satır arka planı açılır; kanıtın tam hesabı tooltip'te.
- `active` — "Düzelt" bağlantısı ile ilgili ayar paneli açılır (yeni sekmede değil, yan panelde).
- `focus` — satır klavyeyle gezilebilir; `Enter` ile çözüm uygulanır.
- `disabled` — "Bu analiz için uygulanamaz" (satır soluk + gerekçe).
- `error` — hesaplama sırasında hata oluştu: kanıt yerine hata mesajı + "Tekrar dene".

**Erişilebilirlik:** Durum rozeti metin içerir ("Geçerli", "Uyarı", "Başarısız"); `aria-label="Varsayım kontrolü: 4 varsayım, 2 uyarı, 1 başarısız"` özeti `role="status"` ile duyurulur. Kanıt sayıları `tabular-nums` ile gösterilir.

---

## 9. Grafik Konteyneri

**Amaç:** Grafiği başlık, eksen, açıklama, lejant ve eylem çubuğuyla birleşen, yeniden boyutlanabilir bir yüzey olarak sunmak.

**Varyantlar**
- `chartCard` — kart içinde grafik (varsayılan).
- `full` — tam genişlik (I-MR kartı), yan panel açıkken.
- `split` — grafik + yan tablo (ölçülen değer tablosu).
- `mini` — pano içi küçük özet (küçük histogram).

**Durumlar**
- `default` — başlık satırı (başlık + sağda eylemler), SVG alanı, altta açıklama satırı (1 cümle + "Yöntem" bağlantısı).
- `hover` — nokta/alan üzerine gelince tooltip: değer, sıra, limit.
- `active` — seçilen nokta vurgulanır (kalın halka + dikey referans çizgisi); tablo ile senkron.
- `focus` — grafik odaklanabilir; `Tab`/`Shift+Tab` ile noktalar arasında gezinilir, `Enter` ile detay.
- `disabled` — veri yoksa iskelet.
- `error` — çizilemeyen grafik: açıklama + "PNG olarak indir" / "Veriyi kontrol et".
- `loading` — eksenler ve referans çizgileri önce çizilir, noktalar 500 ms animasyonla gelir.

**Erişilebilirlik:** `<svg role="img">` + `aria-label` ile özet ("I-MR kontrol kartı; 12. nokta üst kontrol sınırının dışında"); veri tablosu eşdeğer olarak her zaman mevcut (görsel okuma için); renk körlüğü için ihlal noktaları şekil + etiketle ayrışır.

---

## 10. Worksheet Grid (Veri tablosu)

**Amaç:** Ham veriyi okunabilir, düzenlenebilir ve filtrelenebilir biçimde göstermek.

**Varyantlar**
- `readonly` — yalnızca görüntüleme (varsayılan).
- `editable` — hücre içi düzenleme (sayı/metin).
- `virtual` — 10.000+ satırda sanal kaydırma.
- `sticky` — başlık + ilk sütun sabit (analiz edilen kolon görünür kalsın).

**Durumlar**
- `default` — başlık satırı: ad + tip rozeti + sıralama/filtre ikonu.
- `hover` — satır hover; kolon tipi rozeti belirginleşir.
- `active` — seçili hücre; kesikli odak çerçevesi.
- `focus` — hücre navigasyonu; `Enter` düzenleme, `Esc` iptal, `Ctrl+Enter` uygula.
- `disabled` — salt okunur kolon (hesaplanmış sütun).
- `error` — geçersiz değer (metin girilmiş sayısal kolon): kırmızı kenar + "Sayı girin" ipucu + hücrede kırmızı üçgen.
- `empty` — "Veri yok" + "CSV yükle" / "Örnek veri yükle" eylemleri.

**Erişilebilirlik:** Satır sayısı `aria-rowcount`, sütun `aria-colcount`; klavye ile tam gezinme; ekran okuyucu için "Sıra 12, Kalınlık, 10,38" biçiminde okunur; tablo üstünde özet satırı (`15 satır × 6 sütun`) `role="status"`.

---

## 11. Sekme (Tab)

**Amaç:** Aynı bağlamda görünen içerikleri düzenlemek (Veri / Analiz / Sonuç; Tablo / Grafik / Rapor).

**Varyantlar**
- `line` — üst çizgi (ikincil içerik).
- `enclosed` — kutu içinde (mobil).
- `segmented` — düğme grubu (hızlı görünüm değiştirme).

**Durumlar**
- `default` — etiket + sayı rozeti (varsa).
- `hover` — zemin `surfaceHover`.
- `active` — alt çizgi 2px `actionPrimary` + `aria-selected="true"`.
- `focus` — klavyeyle sekmeler arasında `←/→` geçişi (roving tabindex).
- `disabled` — koşula bağlı sekme (ör. "Rapor" veri yoksa) soluk + gerekçe.
- `error` — sekme içeriğinde hata varsa rozet: "1 hata".

**Erişilebilirlik:** `role="tablist"`, `role="tab"`, `role="tabpanel"`, `aria-controls`/`aria-labelledby` bağlı; otomatik aktivasyon (ok tuşu ile seçim anında geçiş) tercih edilir.

---

## 12. Bildirim (Toast / Banner)

**Amaç:** Kısa, eylem gerektirmeyen veya tek eylem isteyen sistem mesajlarını iletmek.

**Varyantlar**
- `toast` — sağ alt köşe, 6 saniye, geri al düğmesiyle.
- `banner` — ekranın üstünde tam genişlik, kalıcı (hata, bağlantı uyarısı).
- `inline` — bileşenin altında (form hatası).
- `progress` — uzun süren hesap için ilerleme satırı.

**Durumlar**
- `default` — ikon + tek cümle + eylem.
- `hover` — `surfaceRaised` gölge `md`.
- `active` — "Görüntüle" gibi eylem vurgulanır.
- `focus` — toast odaklanabilir, `Esc` ile kapatılabilir.
- `disabled` — sunucu bağlantısı yoksa "Çevrimdışı" rozeti.
- `error` — `danger`; 8 saniyede otomatik kapanmaz, elle kapatılır.

**Erişilebilirlik:** Toast `role="status"` (bilgi) / `role="alert"` (hata); `aria-live="polite"`; ekran okuyucu mesajı yalnızca bir kez okur (aynı mesaj tekrar edilmez).

---

## 13. Boş Durum (Empty state)

**Amaç:** Veri/sonuç yokken ekranı boş bırakmamak; kullanıcıya bir sonraki adımı göstermek.

**Varyantlar**
- `noData` — "Henüz veri yok" → CSV yükle / örnek veri yükle.
- `noResults` — filtre/sonuç yok → "Filtreyi temizle".
- `noSelection` — kolon/analiz seçilmedi → "Analiz seç" + rehber.
- `firstRun` — ilk kullanım → 3 adımlı öneri listesi.
- `errorNoResult` — analiz çalıştı ama sonuç üretmedi → "Neden? Yöntemi kontrol et".

**Durumlar**
- `default` — ikon (nötr, dekoratif değil — durumu anlatır), başlık, tek cümle açıklama, birincil eylem.
- `hover` — eylem butonu belirginleşir.
- `active` — eylem çalışır → durum anında değişir.
- `focus` — eylem odaklanabilir.
- `disabled` — eylem koşula bağlı (ör. yükleme sürüyor) → "Yükleniyor…".
- `error` — hata boş durumu: kırmızı ikon + "Tekrar dene".

**Erişilebilirlik:** `role="status"`; başlık `h2`/`h3` seviyesinde (ekran okuyucu başlık navigasyonunda görünür); dekoratif ikon `aria-hidden="true"`.

---

## 14. Yükleniyor İskeleti (Skeleton)

**Amaç:** Bekleme sırasında ekranın yapısını önceden göstermek; spinner ile boş ekran yerine "yerleşim önizlemesi" sunmak.

**Varyantlar**
- `table` — satır/sütur iskeleti (veri tablosu).
- `chart` — eksen çizgileri + nokta gölgeleri.
- `card` — Güven Kartı / metrik kartı iskeleti.
- `inline` — buton/metin satırı iskeleti.

**Durumlar**
- `default` — nötr bloklar (`surfaceSunken`), 1,5 s periyotlu hafif parlama.
- `hover` — yok (çift etkileşim anlamlı değil).
- `active` — yok.
- `focus` — iskelet odaklanmaz (`aria-hidden`).
- `disabled` — gerçek içerik yüklendi, iskelet kaldırılır.
- `error` — iskelet yerine hata durumu; "Yeniden dene" düğmesi.

**Erişilebilirlik:** İskelet `aria-hidden="true"`; yüklenen bölge için `aria-busy="true"`; `role="status"` ile "Sonuç hesaplanıyor…" duyurulur. `prefers-reduced-motion` açıksa parlama durur (statik blok).

---

## 15. Anahtar-Değer Listesi

**Amaç:** Etiket–değer ikililerini (analiz parametreleri, özet metrikler, rapor alanları) sıralı ve okunabilir biçimde göstermek.

**Varyantlar**
- `inline` — iki sütun (etiket solda, değer sağda) — varsayılan.
- `stacked` — etiket üstte, değer altta (dar alan).
- `metric` — büyük sayı + etiket (pano üstü metrik kartları).
- `editable` — değer alanı düzenlenebilir (tolerans sınırları).

**Durumlar**
- `default` — etiket `textSecondary`, değer `textPrimary` ve `tabular-nums`.
- `hover` — satır `surfaceHover` (düzenlenebilir varyantta düzenleme ikonu belirir).
- `active` — düzenleme modunda alan kenarlığı `actionPrimary`.
- `focus` — alan/bağlantı odaklanabilir.
- `disabled` — hesaplanamayan değer "—" + "Hesaplanamadı" ipucu.
- `error` — hatalı değer kırmızı + açıklama satırı.

**Erişilebilirlir:** `<dl>/<dt>/<dd>` semantiği; birim etiketi `dd` içinde `<span class="unit">` olarak; değerler `tabular-nums`; etiket–değer eşleşmesi ekran okuyucu tarafından doğru sırayla okunur.

---

## Ek Bileşenler (v1 kapsamı)

| Bileşen | Amaç | Erişilebilirlik notu |
|---|---|---|
| **Komut Paleti** (`Ctrl+K`) | Tüm eylemlere arama ile erişim | `role="dialog"`, odaki tuval, `Esc` kapatır |
| **Filtre Çubuğu** | Hızlı filtre (metin, aralık, kategori) | Her filtrenin "temizle" bağlantısı; aktif filtre sayısı rozeti |
| **Rozet / Etiket** | Durum, kategori, sayı | Renk + metin; `aria-label` ile tam okuma |
| **İpucu (Tooltip)** | Kısa açıklama | Klavyeyle açılabilir (`Esc` kapatır), hover'a bağlı değil |
| **Onay Diyaloğu** | Yıkıcı eylem onayı | `role="alertdialog"`, odak tuzağı, varsayılan odak iptal düğmesinde |
| **Tema Anahtarı** | Açık/koyu tema | `aria-pressed`, sistem tercihini varsayılan alır |
| **Yükleniyor Satırı** | Tablo içi kısa bekleme | `aria-busy`, satır yüksekliği korunur |
| **Grafik Kırılma/Zoom Kontrolleri** | Grafik yakınlaştırma | "+ / − / sığdır" düğmeleri, klavye destekli |

---

## Erişilebilirlik ve Kontrast Ölçütleri (tüm bileşenler)

| Ölçüt | Değer |
|---|---|
| Normal metin kontrastı (açık tema) | ≥ 4,5:1 (metin `textPrimary` / `surface` = 14,8:1) |
| Normal metin kontrastı (koyu tema) | ≥ 4,5:1 (`textPrimary` / `surface` = 13,9:1) |
| Büyük metin ve grafik çizgileri | ≥ 3:1 |
| Odak halkası | 2px solid + 2px offset, her durumda görünür |
| Dokunma hedefi | ≥ 40×40 px (ikon buton 32×32 + 8px hit-area) |
| Hareket | `prefers-reduced-motion: reduce` → süreler 0,01 ms, otomatik grafik animasyonu kapalı |
| Renk tek başına bilgi taşımaz | Her durum en az iki kanallı kodlanır (renk + ikon/metin) |

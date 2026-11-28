# Ölçüt — Tasarım İlkeleri

**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Kapsam:** Web tabanlı SPC / kalite analizi ürünü arayüzü (v1)  
**İlgili belgeler:** [`tokens.json`](tokens.json) · [`components.md`](components.md) · [`screens.md`](screens.md) · [`ui-copy-tr.md`](ui-copy-tr.md) · [`prototype/index.html`](prototype/index.html)

---

## 1. Analiz üç tıkta tamamlanır

**İlke:** Kullanıcı veri yükledikten sonra en fazla üç etkileşimle anlamlı bir istatistiksel sonuca ulaşmalıdır.

**Nasıl uygulanır**
- Varsayılan akış: **1) Veri ekranı → 2) Analiz seçici (arama varsayılan açık) → 3) Yapılandırma → Sonuç.** Analiz seçicide "seç" ve "yapılandır" ayrı ekranlara bölünmez; yapılandırma seçicinin içinde, canlı önizleme paneliyle birlikte verilir.
- "Analiz seç" her ekranda tek birincil düğme olarak bulunur; ikincil eylemler (CSV yükle, filtre, sütun tipi) asla aynı görsel ağırlıkta taşımaz.
- Analiz seçicide ilk 4 kategori öneri olarak öne alınır; arama kutusu odakta açılır ve sonuçlar klavye ile gezilir (↑/↓ + Enter).
- Menü hiçbir zaman 3 seviyeden derinleşmez. "Dosya > Analiz > SPC > Kontrol Kartı > I-MR" yerine tek ekranda arama.

**Ölçüt:** Görev başarı testi: yeni kullanıcı, ilk veri setinde **≤ 3 tık / ≤ 60 saniye** içinde bir kontrol kartı sonucu ve Güven Kartı görür; menü hiyerarşisi en fazla 2 seviyedir.

---

## 2. Varsayım her zaman görünür

**İlke:** Bir istatistiksel sonucun geçerli olup olmadığını belirleyen varsayımlar, sonuçtan önce ve her zaman görünür biçimde sunulur.

**Nasıl uygulanır**
- **Güven Kartı** her sonuç ekranının en üstünde, sabit konumda yer alır; üç durum: `Tamam` (ok) / `Dikkat` (uyarı) / `Risk` (hata).
- Her analiz, varsayım kontrol satırları (normallik, bağımsızlık, ölçek, alt grup, istatistiksel kontrol) listelenir. Satır biçimi sabittir: **durum · kanıt (sayı) · çözüm (eylem)**.
- Başarısız/geçersiz bir varsayım varsa ilgili metrik "hesaplanamadı" veya "yalnızca referans" etiketiyle gösterilir; sessizce yanlış değer basılmaz.
- Sonuç ekranında varsayım hatası varsa **sonuç özeti de uyarı taşır**; kullanıcı yorumu okurken uyarıyı kaçıramaz.
- Varsayım kontrolü isteğe bağlı kapatılamaz (yalnızca "detay" genişletilip daraltılabilir).

**Ölçüt:** Her sonuç ekranının ilk ekran görünümünde (scroll yok) Güven Kartı + varsayım durumu görünür; hiçbir varsayım başarısızlığı gizli kalmaz.

---

## 3. Sayı önce, süs sonra

**İlke:** Her ekranın ana amacı sayıyı karar verilebilir hâle getirmektir; görsel süsleme bu amaca hizmet etmiyorsa kullanılmaz.

**Nasıl uygulanır**
- Birincil içerik daima **sayı + birim + bağlam**: `10,37 mm · 14. ölçüm · tolerans üst sınırı dışında`.
- Sayısal tablolarda rakamlar **sağa hizalı**, `font-variant-numeric: tabular-nums` ile eş genişlikte; ondalık ayırıcı Türkçe **virgül**, binlik ayırıcı **nokta**, her sütunda sabit ondalık basamak.
- Grafiklerde metin etiketleri veri noktalarının üstüne binmez; okunabilirlik için alan bırakılır.
- Boşluk, gölge ve yuvarlatılmış köşeler yalnızca hiyerarşi kurmak için kullanılır; dekoratif degrade, doku, illüstrasyon yoktur.
- Yorum paragrafi en fazla 3 cümledir; ilk cümle kararı, ikinci cümle kanıtı, üçüncü cümle aksiyonu söyler.

**Ölçüt:** Sonuç ekranında karar verilebilir sayılar (Cpk, UCL, LCL, ihlal sayısı) ilk ekran görünümünde; tablo sütunları tam hizalı; yorum paragrafı ≤ 3 cümle.

---

## 4. Renk yalnızca anlam taşıdığında

**İlke:** Arayüzdeki her renk bir durumu, durumu veya veri kimliğini kodlar; dekoratif renk kullanılmaz.

**Nasıl uygulanır**
- Nötr yüzeyler (beyaz/gri) çerçeve oluşturur; renkli yüzeyler yalnızca `success / warn / danger / info` durumları ile grafik serilerinde kullanılır.
- Durum renkleri her zaman **ikon + metin etiketi** ile birlikte gösterilir; renk tek başına bilgi taşımaz (renk körlüğü ve gri tonlama).
- Grafik serileri 8 renkli, renk körü güvenli paletten seçilir ve **çizgi deseni / işaretçi şekli** ile de renkten bağımsız kodlanır (1–8 seri: solid/dashed/dotted + daire/kare/üçgen).
- Tek renk anlamı taşımadığı için **gölge**, degrade ve marka rengi dekorasyon olarak kullanılmaz; marka rengi yalnızca birincil eylem ve odak halkasında görünür.
- Grafikte "iyi" ve "kötü" renk kodlaması yapılmaz; veri noktaları serilerin kendi rengindedir, ihlal noktası durum rengiyle işaretlenir.

**Ölçüt:** Tasarım incelemesinde her renkli öğe "bu renk neyi kodluyor?" sorusunu cevaplayabilir; durum hiçbir yerde yalnızca renkle anlatılmaz.

---

## 5. Klavyeyle her şey yapılır

**İlke:** Fare olmadan bir analiz tamamlanabilir ve tüm etkileşimli bileşenler klavyeyle erişilebilir.

**Nasıl uygulanır**
- Global kısayollar: `Ctrl+K` komut paleti (arama + analiz çalıştır), `Ctrl+Enter` analizi çalıştır, `G` ardışık **Veri → Analiz → Sonuç** ekranları arasında geçiş, `?` kısayol yardımı, `Esc` seçiciyi kapatır.
- Tüm tablolar klavyeyle gezilir (`↑/↓` hücre, `Tab` sütun), sayfalama klavyeyle çalışır, grafik odaklanabilir ve veri noktaları `Tab` ile gezilir.
- Odak halkası her zaman görünür (2 px, `focus-visible`), sadece renk değişimiyle odak gösterilmez.
- Form alanlarında hata mesajı alanın `aria-describedby` ile bağlanır; hata hem kırmızı kenarlık hem ikon hem metinle bildirilir.
- Kısayol tuşları arayüzde parantez içinde görünür (ör. `Ctrl + Enter`).

**Ölçüt:** Klavye-only tam akış testi: veri yükleme → analiz seçme → yapılandırma → sonucu okuma → rapora ekleme; odak sırası mantıklı, hiçbir adımda tuş takılması yok.

---

## 6. Yavaş ağda bozulmaz

**İlke:** Ürün, yavaş veya kesintili bağlantıda da anlamlı ve düzenli görünür; ağ yavaşlığı asla "bozuk" görünmez.

**Nasıl uygulanır**
- İlk yükleme **tek dosya statik kabuk + yerel font yığını** ile çalışır; kritik CSS gömülü, ağ bağımlı font/CDN yok.
- Ağ isteği olan her bölüm kendi **iskelet yükleniyor** durumunu gösterir; sayfa iskeleti (spinner değil) ekranın yapısını önceden gösterir.
- Sonuç hesaplama yerelde veya sunucuda olsa da tablo/grafik iskeleti sabit yükseklikte ayrılmıştır; içerik geldiğinde düzen kaymaz (layout shift yok).
- İstekler iptal edilebilir; "İptal" ve "Yeniden dene" her bekleme durumunda görünür.
- Hata durumunda boş ekran değil, **ne oldu + ne yapabilirim** metni + tek eylem düğmesi sunulur.
- Grafikler progressive rendering: önce eksenler ve referans çizgileri, sonra noktalar; 500 ms'yi aşan hesaplarda "hesaplanıyor" ilerleme metni.

**Ölçüt:** 3G/slow-3G simülasyonunda her ekran yüklenebilir; hiçbir durumda beyaz ekran yok; düzen kayması (CLS) < 0.1.

---

## 7. Aynı dil, tek kaynak

**İlke:** Arayüz dili, terimleri ve sayı biçimleri tek bir kaynaktan beslenir; aynı kavram her ekranda aynı adla anılır.

**Nasıl uygulanır**
- Tüm istatistiksel terimler [`ui-copy-tr.md`](ui-copy-tr.md) sözlüğünde tanımlıdır; ekran metinleri bu sözlükten alınır (ör. *Capability → Süreç Yeterliliği*, *Control chart → Kontrol Kartı*).
- Sayı biçimi tek kuralla: Türkçe yerel ayarı — ondalık virgül, binlik nokta, tarih `GG.AA.YYYY`, saat `SS:dd`, aralık `9,80–10,20 mm`.
- Birim her sayının yanında (boşluksuz, ince ayraç): `10,37 mm`, `%3,21`, `σ = 0,0933 mm`.
- Ürün adı, özellik adı ve karar metni sabit: **Ölçüt**, **Kalite Panosu**, **Güven Kartı**, **Tanı Raporu**.
- Jargon ikinci kez geçtiğinde ilk kullanımda parantez içinde kısa açıklama verilir ("Süreç Yeterliliği (Cp/Cpk)").

**Ölçüt:** Sözlükteki 60 terimin %100'ü arayüzde aynı karşılıkla kullanılır; tarih/sayı biçimi tüm ekranlarda aynı; çeviri/içerik incelemesinde terim tutarlılığı hatası 0.

---

## İlke → Tasarım Kararı Özeti

| # | İlke | En somut kararı | Nerede görünür |
|---|------|------------------|----------------|
| 1 | Analiz 3 tıkta | Analiz seçici aramalı, yapılandırma canlı önizlemeli | `screens.md` §2–3 |
| 2 | Varsayım her zaman görünür | Güven Kartı sonuç ekranının en üstünde, sabit | `components.md` → Güven Kartı |
| 3 | Sayı önce, süs sonra | Tabular-nums + sağa hizalı + sabit ondalık | `tokens.json` → `typography.numeric` |
| 4 | Renk anlam taşır | 8 renkli CVD-güvenli seri + zorunlu ikon/etiket | `tokens.json` → `color.chart` |
| 5 | Klavyeyle her şey | `Ctrl+K`, `Ctrl+Enter`, `G`, `?` | `components.md` → Erişilebilirlik notları |
| 6 | Yavaş ağda bozulmaz | İskelet, iptal, hata eylemi, gömülü kritik CSS | `components.md` → Yükleniyor iskeleti |
| 7 | Aynı dil, tek kaynak | `ui-copy-tr.md` sözlüğü tek doğruluk kaynağı | `ui-copy-tr.md` |

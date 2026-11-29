# Ölçüt — Ekran Akışları

**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Bileşenler:** [`components.md`](components.md) · **Token:** [`tokens.json`](tokens.json) · **İlkeler:** [`principles.md`](principles.md)

## Akış haritası

```
┌────────────┐   ┌────────────┐   ┌──────────────┐   ┌─────────────┐   ┌──────────┐
│ 1. VERİ    │──▶│ 2. ANALİZ  │──▶│ 3. YAPILANDIR│──▶│ 4. SONUÇ    │──▶│ 6. RAPOR │
│ Worksheet  │   │ SEÇİCİ     │   │ (canlı öniz.)│   │ (Güven Kartı│   │ Tanı     │
│ yükle/filtre│   │ kategori+arama│ │ rol atama    │   │  en üstte)  │   │ Raporu   │
└────────────┘   └────────────┘   └──────────────┘   └─────────────┘   └──────────┘
                                        ▲                    │  │
                                        └────────────────────┘  ▼
                                                         5. KALİTE PANOSU
                                                            (tek ekranda karar)
```

**Tüm ekranlarda sabit yer alan 4 parça**
1. **Üst çubuk** — ürün adı (Ölçüt) · proje/veri seti adı · `Ctrl+K` komut paleti · tema · hesap durumu.
2. **Sol ray (ikon + etiket, 56 px)** — Veri · Analiz · Panosu · Rapor. 4 seçenek, alt menü yok.
3. **İçerik alanı** — ekrana özgü.
4. **Alt durum çubuğu** — `15 satır × 6 sütun` · son hesaplama zamanı · kredi/context göstergesi (ürün içi değil, uygulama içi şeffaflık).

---

## 1. Veri Ekranı (Worksheet)

**Amaç:** Veriyi yüklemek, tiplerini doğrulamak, analiz için hazırlamak.

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ Ölçüt  ▸  Hat-3 Kalınlık.csv            [⌘K Komut paleti]      ☀ Tema   ● Hazır     │
├────┬─────────────────────────────────────────────────────────────────────────────────┤
│ ▣  │ Veri   │  Analiz  │  Panosu  │  Rapor             [CSV yükle] [Analiz seç →]     │
│    ├─────────────────────────────────────────────────────────────────────────────────┤
│ 📊 │ ┌─ Veri özeti ────────────────────────────────────────────────────────────────┐ │
│ 🔬 │ │ 15 satır · 6 sütun · 1 sayısal · 2 metin · 1 tarih · 1 mantıksal           │ │
│ 🧭 │ │ [Kalınlık (mm) ▾] [Parti ▾] [Makine ▾] [Zaman ▾]  🔎 Hızlı filtre…         │ │
│ 📄 │ └────────────────────────────────────────────────────────────────────────────┘ │
│    │ ┌─ Worksheet ────────────────────────────────────────────────────────────────┐ │
│    │ │ #  │ Zaman        │ Parti │ Makine │ Kalınlık (mm) ¹ │ Uygun mu │ ⋯          │ │
│    │ │ 1  │ 28.11 08:00  │ A    │ M-01   │      10,00      │     ✓    │             │ │
│    │ │ 2  │ 28.11 08:30  │ A    │ M-01   │       9,98      │     ✓    │             │ │
│    │ │ 3  │ 28.11 09:00  │ A    │ M-02   │       9,95      │     ✓    │             │ │
│    │ │ …  │ …            │ …    │ …      │        …        │    …     │             │ │
│    │ │ 12 │ 28.11 14:00  │ B    │ M-02   │      10,38  ²   │     ✗    │             │ │
│    │ │ 15 │ 28.11 16:00  │ B    │ M-01   │       9,99      │     ✓    │             │ │
│    │ └────────────────────────────────────────────────────────────────────────────┘ │
│    │ ¹ Sayısal   ² 12. satır tolerans dışında — üst sınır 10,25 mm                   │
│    │ [15 satır]  ◀ 1 / 1 ▶   Satır: 15   Göster: 50 ▾   [Sütun tiplerini düzenle]  │
└────┴─────────────────────────────────────────────────────────────────────────────────┘
```

**Bölgeler ve etkileşim**
| Bölge | Etkileşim |
|---|---|
| Veri özeti | Satır/sütun sayısı; tıklayınca hangi sütunun analize uygun olduğunu özetler. |
| Kolon çipleri | Her çip: kolon adı + tip rozeti + `×` (kaldır). Boş bırakılırsa analiz seçici uyarır. |
| Hızlı filtre | Anlık filtreleme; `Ctrl+F` ile odaklanır. Aktif filtre sayısı rozeti; "temizle" bağresi. |
| Başlık satırı | Tıklama → sıralama (yükselen/azalan, `aria-sort`); tip rozeti tıklama → "Sütun tiplerini düzenle" yan paneli. |
| Hücre | `Enter` ile düzenle; sayısal olmayan kolonlarda hata: "Bu sütun sayısal değil" / "Sayı girin". |
| Alt durum | Satır sayısı, sayfa, gösterilen satır, filtre özeti. |

**Durumlar**
- `Yükleme` — tablo iskeleti (14 satır × 6 sütur), üstte "CSV ayrıştırılıyor…" ilerleme satırı; **iptal** düğmesi.
- `Hata` — "Sütun 4 sayısal değil: '10,0 mm'. Ayraç olarak virgül kullanılabilir." + "Otomatik düzelt" eylemi.
- `Boş` — "Henüz veri yok" + "CSV yükle" / "Örnek veri yükle" (örnek veri = Hat-3 senaryosu).
- `Çok büyük` — > 50.000 satırda sanal kaydırma + "İlk 10.000 satırı analiz et" uyarısı.

**Klavye:** `Ctrl+O` veri aç · `Ctrl+F` filtre · `Ctrl+Enter` analiz seçiciye geç · `Alt+↑/↓` kolon seçimi.

---

## 2. Analiz Seçimi

**Amaç:** "Ne yapmak istiyorum?" sorusunu analize bağlamak; menü yerine arama + kategori.

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ Ölçüt  ▸  Hat-3 Kalınlık.csv                                                         │
├────┬─────────────────────────────────────────────────────────────────────────────────┤
│    │  Analiz seç                                                     [Kapat  Esc]   │
│    │ ┌───────────────────────────────────────────┐ ┌─────────────────────────────────┐ │
│    │ │ 🔎 Ara: [süreç kararlı mı            ]  │ │ SON KULLANILANLAR              │ │
│    │ │                                           │ │ • I-MR kontrol kartı  (2 dk önce)│ │
│    │ │ ── SÜREÇ KONTROLÜ ─────────────────────── │ │ • Süreç yeterliliği            │ │
│    │ │  ● I-MR kontrol kartı        ⌘1        │ │ ─────────────────────────────── │ │
│    │ │  ● X̄-R kontrol kartı         ⌘2        │ │ NE YAPMAK İSTİYORSUN?           │ │
│    │ │  ● X̄-S kontrol kartı         ⌘3        │ │ ┌──────────┐ ┌──────────┐      │ │
│    │ │  ● P / NP / C / U kartları    ⌘4        │ │ │Sürecim   │ │Toleransı │      │ │
│    │ │ ── SÜREÇ YETERLİLİĞİ ───────────────── │ │ │kararlı mı?│ │karşılıyor│      │ │
│    │ │  ● Cp / Cpk / Pp / Ppk       ⌘5        │ │ │mı?       │ │mu?       │      │ │
│    │ │  ● Normallik kontrolü        ⌘6        │ │ └──────────┘ └──────────┘      │ │
│    │ │ ── DAĞILIM ───────────────────────────  │ │ ┌──────────┐ ┌──────────┐      │ │
│    │ │  ● Histogram · Boxplot · Pareto         │ │ │Hangi kusur│ │İki       │      │ │
│    │ │ ── İLİŞKİ ──────────────────────────────  │ │ │baskın?    │ │değişken  │      │ │
│    │ │  ● Saçılım · Korelasyon · Regresyon     │ │ │           │ │ilişkili mi│     │ │
│    │ │ ── RAPORLAMA ──────────────────────────  │ │ └──────────┘ └──────────┘      │ │
│    │ │  ● Tanı Raporu · Kapasite Raporu         │ └─────────────────────────────────┘ │
│    │ │                                           │ [Çalıştır  Ctrl+Enter]           │
│    │ └───────────────────────────────────────────┘                                   │
└────┴─────────────────────────────────────────────────────────────────────────────────┘
```

**Etkileşim**
- **Arama** odakta açılır; yazarken kategori grupları anında daralır (debounce 120 ms). Sonuç sayısı "7 sonuç" olarak duyurulur.
- **Kategori** başlıkları genişletilip daraltılabilir; ilk 4 kategori varsayılan açık.
- **Son kullanılanlar** (en fazla 5) tek tıkla yeniden çalıştırır.
- **Niyet kartları** ("Sürecim kararlı mı?" → I-MR kontrol kartını açar) — yeni kullanıcıyı analiz jargonuna sokmadan yönlendirir.
- **Çalıştır** `Ctrl+Enter`: seçili analiz için yapılandırma panelini açar (boşsa varsayılan rol ataması ile doğrudan çalıştırır).

**Durumlar**
- `Sonuç yok` — "'süreç' ile eşleşen analiz yok" + "Tüm analizleri göster".
- `Analiz seçilmedi` — Çalıştır düğmesi disabled + gerekçe ipucu ("Bir analiz seçin").
- `Veri uygun değil` — Analiz satırı soluk + "En az 20 gözlem gerekiyor; 15 var" + "Gözlem sayısını artır" eylemi.
- `Yükleme` — "Analiz şeması yükleniyor" iskeleti (kategori satırı blokları).

**Klavye:** `↑/↓` gezinme · `Enter` seç · `Ctrl+Enter` seç ve çalıştır · `Ctrl+K` komut paleti · `Esc` kapat.

---

## 3. Analiz Yapılandırma

**Amaç:** Rol ataması, parametreler ve canlı önizleme — "doğru mu?" sorusunu çalıştırmadan cevaplamak.

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ Ölçüt  ▸  Analiz  ▸  I-MR kontrol kartı                                               │
├────┬──────────────────────────────────────────┬──────────────────────────────────────┤
│    │ YAPILANDIRMA                             │ CANLI ÖNİZLEME                        │
│    │                                          │ ┌──────────────────────────────────┐ │
│    │ Rol ataması                              │ │  I-MR kontrol kartı (önizleme)    │ │
│    │ ┌──────────────────────────────────────┐ │ │      ·      ·      ●             │ │
│    │ │ Yanıt (ölçüm)  [Kalınlık (mm) ▾]    │ │ │  ──────────────────────────      │ │
│    │ │ Sıralama       [Zaman ▾]             │ │ │      ·      ·      ·             │ │
│    │ │ Alt grup       (n = 1)  [değiştir]    │ │ │  ──────────────────────────      │ │
│    │ └──────────────────────────────────────┘ │ │      ·     ●        ·            │ │
│    │                                          │ └──────────────────────────────────┘ │
│    │ Seçenekler                               │ Merkez 10,02 · UCL 10,25 · LCL 9,79   │
│    │ ┌──────────────────────────────────────┐ │ Tahmini σ 0,077 mm                   │
│    │ │ Kurallar      [Nelson 1–8 ✓]         │ │ ⚠ 1 olası ihlal önizleniyor           │
│    │ │ Alt grup n    [1]  (n>1 ise kart seç)│ │                                      │
│    │ │ Aşama (stage) [Yok ▾]                │ │ [Tam ekrana geç →]                   │
│    │ │ Varsayım kontrolü [Açık ✓]           │ │                                      │
│    │ └──────────────────────────────────────┘ │                                      │
│    │ Tolerans sınırları (yeterlilik için)    │                                      │
│    │ Alt sınır [9,75] mm  Üst sınır [10,25] mm                                     │
│    │                                          │                                      │
│    │ [Geri]                    [Çalıştır Ctrl+Enter]                                   │
└────┴──────────────────────────────────────────┴──────────────────────────────────────┘
```

**Etkileşim**
- **Rol ataması** her analiz için zorunludur; eksikse Çalıştır pasif ve gerekçe gösterilir ("Yanıt değişkeni seçilmedi").
- **Canlı önizleme**, parametre değiştikçe **300 ms debounce** ile güncellenir; hesap sırasında sağ üstte küçük spinner, sonuç gelince "Önizleme güncellendi" (`aria-live`).
- Önizleme, nihai sonuçla aynı grafik motoruyla çizilir (kullanıcı çıktıyı çalıştırmadan görür).
- **Varsayım kontrolü** kapatılırsa uyarı gösterilir: "Varsayım kontrolü kapalı — sonuç güvenilirliği doğrulanmaz." (varsayılan açık).
- **Çalıştır** `Ctrl+Enter` → 3. ekran (Sonuç) açılır; ayarlar geri dönüşte korunur.

**Durumlar**
- `Önizleme hesaplanıyor` — grafik iskeleti (eksenler çizilir, noktalar sonra).
- `Önizleme boş` — "Bu filtreyle veri kalmadı" + "Filtreyi temizle".
- `Çakışan parametre` — "Alt sınır üst sınırdan büyük olamaz" (satır içi hata, Çalıştır pasif).
- `Analiz değişti` — "Parametreler kaydedildi" bildirimi.

---

## 4. Sonuç Ekranı

**Amaç:** Kararı üretmek: önce güven, sonra yorum, sonra kanıt.

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ Ölçüt  ▸  I-MR kontrol kartı ▸ Kalınlık (mm)      [Yeniden çalıştır] [Rapora ekle]   │
├────┬─────────────────────────────────────────────────────────────────────────────────┤
│    │ ┌─ ⚠ GÜVEN KARTI ────────────────────────────────────────────────────────────┐ │
│    │ │ DİKKAT — Sonuç var, dikkat gerekiyor.                                     │ │
│    │ │ • 12. ölçüm (10,38 mm) üst kontrol sınırını (10,25 mm) aştı — Kural 1.     │ │
│    │ │ • Normallik testi sınırda (p = 0,074); tek uç nokta sonucu etkiliyor.       │ │
│    │ │ • 15 gözlem, önerilen 20'nin altında — kontrol limitleri geçici.           │ │
│    │ │ Çözüm: 12. ölçümü inceleyin, en az 20 gözlemle yeniden hesaplayın.        │ │
│    │ │ [Varsayım kontrollerini aç]  [Düzeltici aksiyon ekle]                      │ │
│    │ └────────────────────────────────────────────────────────────────────────────┘ │
│    │ ┌─ SADE DİL YORUMU ──────────────────────────────────────────────────────────┐ │
│    │ │ Kalınlık ölçümleri ortalama 10,02 mm etrafında ve bu değer 9,79–10,25 mm   │ │
│    │ │ tolerans bandına sığıyor. Ancak 12. ölçüm (10,38 mm) bu bandın dışında ve  │ │
│    │ │ üst kontrol sınırını da aştı: süreç bu noktada özel bir nedenden etkilenmiş│ │
│    │ │ görünüyor. Süreç yeterliliği (Cpk 1,01) bu nedenle yalnızca referans       │ │
│    │ │ amaçlıdır; karar vermeden önce 12. ölçümü inceleyin.                        │ │
│    │ └────────────────────────────────────────────────────────────────────────────┘ │
│    │ ┌─ SÜREÇ YETERLİLİĞİ ───────────┐ ┌─ KONTROL KARTI ────────────────────────┐ │
│    │ │ Cp  1,09   (yalnızca referans) │ │  I-MR kontrol kartı · Kalınlık (mm)    │ │
│    │ │ Cpk 1,01   (yalnızca referans) │ │  ┌───────────────────────────────────┐  │ │
│    │ │ σ (within) 0,077 mm             │ │  │   ·   ·   ·   ·   ·  ●(K1)        │  │ │
│    │ │ Tolerans 9,75–10,25 mm         │ │  │  ─────────────────────────────    │  │ │
│    │ │ Beklenen hata ≈ 1,5 ppm         │ │  │   ·   ·   ·   ·   ·   ·          │  │ │
│    │ └───────────────────────────────┘ │  └───────────────────────────────────┘  │ │
│    │ ┌─ VARSAYIM KONTROLLERİ ────────────────────────────────────────────────────┐ │
│    │ │ ✓ Veri sıralaması ve ölçek  · 15 ölçüm zaman sırasında, alt grup yok (n=1) │ │
│    │ │ ✓ Bağımsızlık (koşu testi) · p = 0,184 > 0,05                              │ │
│    │ │ ⚠ Normallik (Jarque-Bera)    · JB = 5,20, p = 0,074 — sınırda              │ │
│    │ │ ⚠ Gözlem sayısı              · 15 < 20 (önerilen)                          │ │
│    │ │ ✕ İstatistiksel kontrol      · Kural 1: 12. nokta 10,38 > 10,25           │ │
│    │ └────────────────────────────────────────────────────────────────────────────┘ │
│    │ ┌─ SONUÇ TABLOSU ────────────────────────────────────────────────────────────┐ │
│    │ │ Sıra │ Ölçüm (mm) │ MR    │ Merkez │ UCL   │ LCL   │ Durum                 │ │
│    │ │   1  │     10,00  │  —    │ 10,02  │ 10,25 │  9,79 │ ✓                     │ │
│    │ │  …   │      …     │  …    │   …   │   …   │   …   │ …                     │ │
│    │ │  12  │     10,38  │ 0,24  │ 10,02  │ 10,25 │  9,79 │ ✕ Kural 1             │ │
│    │ └────────────────────────────────────────────────────────────────────────────┘ │
│    │ [Tab ▾] [Grafik ▾]  [CSV indir] [Tanı Raporuna ekle]                           │
└────┴─────────────────────────────────────────────────────────────────────────────────┘
```

**Etkileşim**
- **Güven Kartı** her zaman en üstte ve sabit; "Varsayım kontrollerini aç" ile liste açılır/kapanır.
- **Sade dil yorumu** 3 cümle: (1) karar, (2) kanıt, (3) aksiyon. "Nasıl hesaplandı?" bağlantısı yöntemi açar.
- **Metrik kartları** tıklanabilir: "Cpk" → yeterlilik detayı, "σ" → hesap dökümü.
- **Grafik** ile **tablo** senkron: tablodaki satır seçilince grafikteki nokta vurgulanır ve tersi.
- **Yeniden çalıştır** sonucu günceller (aynı ayarlar) — `Ctrl+Enter`.
- **Rapora ekle** → Tanı Raporu'na yeni bölüm (Güven Kartı + yorum + grafik + tablo).
- **Sekmeler**: Tablo | Grafik | Yöntem — ilki "Tablo", grafik ekranın üstünde de görünür (grafik + tablo birlikte, kaydırarak).

**Durumlar**
- `Kararsız süreç` → yeterlilik değerleri "yalnızca referans" rozetiyle ve soluk; spec'e göre karar "Kararsız" yazılır.
- `Yetersiz veri` → "En az 20 gözlem gerekiyor" + analizi durduran boş durum.
- `Hesaplanıyor` → grafik + tablo iskeleti; eski sonuç soluk kalır (layout shift yok).
- `Hata` → "Analiz hesaplanamadı" + "Tekrar dene" + teknik detay katlanabilir alanı.

**Klavye:** `Ctrl+Enter` yeniden çalıştır · `R` rapora ekle · `G` grafik/tablo odak · `?` kısayollar.

---

## 5. Kalite Panosu

**Amaç:** Tek ekranda kontrol kartı + süreç yeterliliği + dağılım + karar vermek.

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ Ölçüt  ▸  Kalite Panosu — Hat 3 / Kalınlık (mm)          [Tanı Raporu ▾] [Yenile]   │
├────┬─────────────────────────────────────────────────────────────────────────────────┤
│    │ ┌─ KARAR KUTUSU ──────────────────────────────────────────────────────────────┐ │
│    │ │ ⚠ KARARSIZ — 1 ihlal · 2 uyarı                                            │ │
│    │ │ "Süreç kontrol altında değil: 12. ölçüm üst kontrol sınırını aştı."        │ │
│    │ │ [12. ölçümü incele]  [Varsayımları gör]  [Düzeltici aksiyon ekle]           │ │
│    │ └────────────────────────────────────────────────────────────────────────────┘ │
│    │ ┌─ Kontrol kartı ──────────────┐ ┌─ Süreç yeterliliği ─┐ ┌─ Dağılım ───────┐ │
│    │ │ I-MR · Kalınlık               │ │ Cpk  1,01  ⚠ ref.  │ │ ▁▂▄█▆▃▁  10 mm │ │
│    │ │ ┌───────────────────────────┐ │ │ Cp   1,09  ⚠ ref.  │ │ ┆ 9,75 ┆ 10,25 │ │
│    │ │ │  ·  ·  ·  ·  ·  ●         │ │ │ σ    0,077 mm      │ │ (normallik      │ │
│    │ │ │ ─────────────────────────  │ │ │ PPM  ~1,5          │ │  grafiği)       │ │
│    │ │ │  ·  ·  ·  ·  ·  ·         │ │ └────────────────────┘ └─────────────────┘ │
│    │ │ └───────────────────────────┘ │ ┌─ Son 25 gözlem ──────────────────────────┐ │
│    │ └───────────────────────────────┘ │ ▁▂▃▅█▇▅▃▂▁ (trend şeridi)                │ │
│    │                                                     └─────────────────────────┘ │
│    │ [Kontrol kartını büyüt]  [Yeterlilik detayı]  [Raporla]                        │
└────┴─────────────────────────────────────────────────────────────────────────────────┘
```

**Etkileşim**
- **Karar kutusu** panonun en üstünde, tek cümle karar + üç eylem; karar metni kurallı karar mantığından gelir (`STABLE_CAPABLE` / `STABLE_NOT_CAPABLE` / `UNSTABLE`).
- **Kontrol kartı** küçültülmüş (aynı motor, aynı renk kuralları); tıklanınca tam ekran Sonuç ekranına açılır.
- **Süreç yeterliliği** kartında kararsız süreçte değerler "yalnızca referans" rozetiyle gösterilir.
- **Dağılım** grafiğinde tolerans sınırları kesikli çizgi ile; normallik uyumsuzsa histogram altında uyarı satırı.
- **Son 25 gözlem** şeridi: yalnızca yön ve büyüklük, eksen etiketi yok (detay için tıkla).

**Durumlar**
- `Kararlı ve yeterli` → karar kutusu yeşil "Kararlı ve yeterli".
- `Kararlı, yetersiz` → sarı "Kararlı ama yetersiz (Cpk < hedef)".
- `Kararsız` → turuncu/kırmızı "Kararsız" + ihlal listesi.
- `Veri yok` → boş durum + "Veri yükle".

---

## 6. Rapor (Tanı Raporu)

**Amaç:** Sonuçları paydaşa sunulabilir, denetlenebilir bir belgeye dönüştürmek.

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ Ölçüt  ▸  Tanı Raporu — Hat 3 Kalınlık Analizi        [Önizleme] [Dışa aktar ▾]    │
├────┬───────────────────────────────────────────┬──────────────────────────────────────┤
│    │ BÖLÜMLER                                 │ ÖNİZLEME (A4 / Yazdırma)             │
│    │                                           │ ┌──────────────────────────────────┐ │
│    │ 1. Kapak ve özet           [⋮] [🗑]      │ │  ÖLÇÜT — Tanı Raporu              │ │
│    │ 2. Güven Kartı              [⋮] [🗑]      │ │  Hat 3 / Kalınlık · 28.11.2026    │ │
│    │ 3. Kontrol kartı (I-MR)     [⋮] [🗑]      │ │  ────────────────────────────────  │ │
│    │ 4. Süreç yeterliliği        [⋮] [🗑]      │ │  ⚠ DİKKAT — Sonuç var, dikkat…    │ │
│    │ 5. Varsayım kontrolleri     [⋮] [🗑]      │ │  ┌─────────────────────────────┐  │ │
│    │ 6. Veri tablosu             [⋮] [🗑]      │ │  │   ·  ·  ·  ●                │  │ │
│    │ + Bölüm ekle (analiz sonucu / metin /    │ │  └─────────────────────────────┘  │ │
│    │   tablo / görsel)                       │ │  Cpk 1,01 · Cp 1,09 · σ 0,077 mm  │ │
│    │                                       │ │  …                                 │ │
│    │ [Önizleme]  [Dışa aktar: PDF / HTML /   │ └──────────────────────────────────┘ │
│    │  XLSX / PNG]  [Yazdır]                 │  6 sayfa · 28.11.2026 14:32          │
└────┴───────────────────────────────────────────┴──────────────────────────────────────┘
```

**Etkileşim**
- **Bölüm ekle/çıkar**: sol listede sürükle-bırak ile sıralama; her bölüm `⋮` menüsünden "Yukarı/Aşağı taşı / Kopyala / Sil".
- **Bölüm türleri**: analiz sonucu (otomatik), metin (markdown), tablo, görsel, boşluk.
- **Dışa aktarım**: PDF (yazdırma stil sayfası), HTML (tek dosya, gömülü CSS), XLSX (sayısal hücreler gerçek sayı olarak), PNG (tek grafik).
- **Canlı önizleme**: soldaki değişiklik sağda anında görünür (debounce 200 ms).
- Her bölümde "Bu bölümü analizden güncelle" düğmesi; analiz yeniden çalıştırıldığında rapor **güncellenmemiş** olarak işaretlenir ve kullanıcıya sorulur ("Yeni sonuç geldi — bölümü güncelle").

**Durumlar**
- `Boş rapor` — "Rapora bölüm ekleyin" + "Sonuç ekranından ekle" önerisi.
- `Güncellenmemiş` — bölüm başlığında sarı nokta + "Güncelle" düğmesi.
- `Dışa aktarım sırası` — ilerleme + "İptal".
- `Yazdırma` — sayfa sonu kırılmaları korunur; grafikler vektörel (SVG) kalır.

---

## Ekranlar arası geçiş kuralları

| Geçiş | Korunan durum | Kayıp olan |
|---|---|---|
| Veri → Analiz | Filtreler, kolon rolleri, seçili kolonlar | — |
| Analiz → Yapılandırma | Seçili analiz, son kullanılanlar sırası | — |
| Yapılandırma → Sonuç | Tüm parametreler, canlı önizleme önbelleği | — |
| Sonuç → Panosu | Aktif analiz, panoya eklenen bölüm | Detay tablolar (panoda özet) |
| Sonuç → Rapor | Eklenen bölüm, seçili grafik/tablo | — |
| Herhangi biri → Veri | — | Sonuçlar yeniden hesaplanır (uyarı: "Filtre değişti, sonuçlar güncellenmeli") |

**Uyarı kuralı:** Filtre, kolon tipi veya rol ataması değiştiğinde açık bir sonuç ekranında "Veri değişti — sonuçlar güncel değil" bandı çıkar ve `Yeniden çalıştır` düğmesi vurgulanır. Sessizce yanlış sonuç gösterilmez.

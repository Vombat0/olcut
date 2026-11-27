# SPC Spesifikasyon Dokümanları — İndeks

**Ürün:** Ölçüt — Web tabanlı SPC ve Kalite Analizi Platformu  
**Sürüm:** 1.0 (Taslak)  
**Tarih:** 2026-11-28  
**Hedef Kitle:** Kalite ve Üretim Mühendisleri (Otomotiv IATF 16949/AIAG, Medikal ISO 13485, Genel Üretim)  
**Referans Standartlar:** AIAG SPC Kılavuzu (2. Baskı), Montgomery "Introduction to Statistical Quality Control" (8. Baskı), ISO 7870, ISO 22514

---

## Dosya Listesi

| Dosya | Açıklama | Durum |
|-------|----------|-------|
| [`control-charts.md`](control-charts.md) | Kontrol kartları: Değişkenler (I-MR, X̄-R, X̄-S) ve Nitelikler (P, NP, C, U) — formüller, sabitler, alt grup boyu kuralları, aşama desteği | ✅ Yazıldı |
| [`run-rules.md`](run-rules.md) | Nelson / Western Electric 8 kuralı — kesin tanımlar, pencere boyutları, ihlal koşulları, görsel işaretleme, Türkçe uyarı metinleri, önem dereceleri | ✅ Yazıldı |
| [`capability.md`](capability.md) | Süreç yeterliliği: Cp, Cpk, Pp, Ppk, Cpm — formüller, tahmin yöntemleri, normallik kontrolü, Box-Cox/Johnson, PPM, DPMO, yorum eşikleri (AIAG/VDA uyumlu) | ✅ Yazıldı |
| [`quality-dashboard.md`](quality-dashboard.md) | Kalite Panosu (tek ekran): kontrol kartı, capability özeti, histogram+spec limitleri, normallik grafiği, son 25 gözlem trendi, karar kutusu (kural tabanlı) | ✅ Yazıldı |
| [`pareto-run-chart.md`](pareto-run-chart.md) | Pareto analizi (sıralama, kümülatif %, %80 eşiği, birleştirme kuralı) ve Koşu grafiği (medyan, koşu sayısı, trend testi) | ✅ Yazıldı |
| [`data-requirements.md`](data-requirements.md) | Veri gereksinimleri: minimum gözlem sayısı, veri düzeni, zaman damgası, eksik veri, aykırı değer politikası | ✅ Yazıldı |

---

## Ortak Çıktı Şeması Anahtarları

Tüm modüller aşağıdaki anahtar isimleri **birebir** kullanır (JSON çıktı, API sözleşmesi):

### Kontrol Kartları
| Anahtar | Açıklama |
|---------|----------|
| `cl` | Merkez çizgisi (Center Line) |
| `ucl` | Üst kontrol limiti (Upper Control Limit) |
| `lcl` | Alt kontrol limiti (Lower Control Limit) |
| `sigma_within` | Alt grup içi standart sapma tahmini (within-sigma) |
| `sigma_overall` | Genel standart sapma (örneklem standart sapması) |
| `subgroup_size` | Alt grup boyutu (n) |
| `subgroup_sizes` | Değişken alt grup boyutları dizisi |
| `stage` | Aşama/etap tanımlayıcısı |
| `chart_type` | Kart tipi: `IMR`, `XBAR_R`, `XBAR_S`, `P`, `NP`, `C`, `U` |
| `violations` | İhlal edilen Nelson/WE kuralı dizisi (kural numarası, indeks, mesaj) |

### Süreç Yeterliliği
| Anahtar | Açıklama |
|---------|----------|
| `cp` | Cp (potansiyel yeterlilik) |
| `cpk` | Cpk (merkezsizliği hesaba katan yeterlilik) |
| `pp` | Pp (genel varyans ile potansiyel yeterlilik) |
| `ppk` | Ppk (genel varyans ile gerçek yeterlilik) |
| `cpm` | Cpm (hedef odaklı yeterlilik) |
| `ppm_expected` | Beklenen PPM (normal dağılım varsayımıyla) |
| `ppm_observed` | Gözlenen PPM (veriden sayım) |
| `yield_percent` | % Verim |
| `dpmo` | Defects Per Million Opportunities |
| `cpk_lower_confidence` | Cpk için alt güven sınırı (one-sided) |
| `normality_p_value` | Normallik testi p-değeri (Anderson-Darling önerilir) |
| `distribution_fit` | Uyan dağılım: `normal`, `boxcox`, `johnson`, `non_normal_<name>` |

### Kalite Panosu Karar Kutusu
| Anahtar | Açıklama |
|---------|----------|
| `process_stable` | `true` / `false` — Nelson/WE kuralı ihlali yok mu? |
| `process_capable` | `true` / `false` — Cpk ≥ hedef eşiği mi? |
| `decision` | `STABLE_CAPABLE` \| `STABLE_NOT_CAPABLE` \| `UNSTABLE` |
| `decision_tr` | Türkçe karar metni |

---

## Varsayılan Eşikler (Yapılandırılabilir)

| Parametre | Varsayılan | Açıklama |
|-----------|------------|----------|
| `cpk_target_automotive` | 1.67 | Otomotiv (IATF 16949 / AIAG) hedefi |
| `cpk_target_medical` | 1.33 | Medikal cihaz (ISO 13485) hedefi |
| `cpk_target_general` | 1.33 | Genel üretim hedefi |
| `cpk_marginal_min` | 1.00 | Marjinal alt sınır |
| `cpk_capable_min` | 1.33 | Yeterli alt sınır |
| `cpk_excellent_min` | 1.67 | İyi/üstün alt sınır |
| `min_subgroups_limits` | 20 | Kontrol limitleri için minimum alt grup sayısı |
| `min_subgroups_capability` | 25 | Yeterlilik analizi için minimum alt grup sayısı |
| `nelson_rules_enabled` | `[1,2,3,4,5,6,7,8]` | Aktif kural numaraları (1-8) |
| `run_chart_median_window` | 25 | Koşu grafiği medyan penceresi |
| `pareto_pareto_threshold` | 80 | Pareto %80 kuralı eşiği |
| `pareto_combine_others_threshold` | 5 | "Diğer" birleştirme alt sınırı (%) |

---

## Geliştiricinin En Çok Hata Yapacağı 5 Nokta

1. **`sigma_within` vs `sigma_overall` karıştırılması**  
   - `Cp/Cpk` → **within-sigma** (R̄/d2 veya S̄/c4) kullanılır.  
   - `Pp/Ppk` → **overall-sigma** (örneklem standart sapması, n-1 paydası) kullanılır.  
   - Yanlış sigma kullanımı Cpk/Ppk'yi %20-40 saplatır.

2. **Sabitlerin (d2, d3, c4, A2, A3, B3, B4, D3, D4) n'ye göre tablo değerinin hesaplanmaması**  
   - Sabitler **n=2..25** için tablo değerleridir, formül ile hesaplanmaz.  
   - `n=1` (I-MR) özel durumu: MR kartı için d2=1.128, D4=3.267 kullanılır; X̄ kartı CL = X̄, UCL/LCL = X̄ ± 2.66·MR̄.  
   - Değişken alt grup boyunda (nᵢ değişen) her alt grup için kendi n'ine ait sabit seçilmeli.

3. **I-MR kartında I ve MR kartlarının *birlikte* yorumlanmaması**  
   - MR kartı **kararsızsa** (kontrol limiti ihlali), I kartı limitleri **anlamsızdır** — önce MR düzeltilmeli.  
   - Kodda: MR ihlali varsa I kartı uyarısı bastırılmalı/etiketlenmeli.

4. **Normallik ön kontrolü olmadan Cpk hesaplanıp raporlanması**  
   - Veri normal değilse Cpk **yanıltıcıdır**.  
   - Zorunlu akış: Anderson-Darling testi → p < 0.05 ise Box-Cox / Johnson dönüşümü → yine normal değilse non-normal capability (perzentil yöntemi) → sonuçta `distribution_fit` alanı doldurulmalı.  
   - `normality_p_value` ve `distribution_fit` çıkışı olmadan capability raporu **geçersizdir**.

5. **Karar kutusundaki mantık zincirinin ters/eksik kurulması**  
   - Doğru sıra:  
     1. Süreç kararlı mı? (Nelson/WE ihlali yok mu?) → `process_stable`  
     2. **Hayır** → `decision = UNSTABLE`, yeterlilik **hesaplanmaz/raporlanmaz** (veya "hesaplanamaz" etiketi).  
     3. **Evet** → Cpk ≥ hedef mi? → `process_capable`  
     4. Karar: `STABLE_CAPABLE` / `STABLE_NOT_CAPABLE`  
   - Yanlış: kararsız süreçte Cpk hesaplayıp "yetersiz" demek — bu **SPC kurallarına aykırıdır**.

---

## Referans Belgeler (Gerçek, Doğrulanabilir)

- **AIAG SPC Reference Manual**, 2nd Edition (2005) — Kontrol kartı sabitleri, yorum kuralları, Cpk tanımı
- **Douglas C. Montgomery**, *Introduction to Statistical Quality Control*, 8th Edition — Formüller, sabit tablolar, PERT/CPM, Nelson kuralları
- **ISO 7870-1:2017** — Control charts — Part 1: General guidelines
- **ISO 7870-2:2013** — Control charts — Part 2: Shewhart control charts
- **ISO 22514-2:2017** — Statistical methods in process management — Capability and performance
- **ISO 22514-3:2020** — Process capability for non-normal distributions
- **NIST/SEMATECH e-Handbook of Statistical Methods**, Chapter 6 — Constant tables, Western Electric rules
- **AIAG/VDA FMEA Handbook** (2019) — Terim uyumu (Cpk vs Ppk terminolojisi)

---

## Versiyon Geçmişi

| Sürüm | Tarih | Değişiklik |
|-------|-------|------------|
| 1.0 | 2026-11-28 | İlk taslak — 6 ana spesifikasyon dosyası oluşturuldu |

---
# Güç Analizi ve Örneklem Büyüklüğü (Power Analysis and Sample Size)
**Dosya:** `13-power-sample-size.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz kodu:** `basic/13-power`  
**İlişki:** `00-index.md` §2 (ortak çıkış zarfı), §3 (ortak kontroller), §4 (minimum n)
---

## 1. Amaç
Bir çalışma veya analiz planı için üç soruyu yanıtlar:
1. Belirli bir etkiyi belirli bir güçle tespit etmek için kaç gözlem gerekir? (`a priori sample size`)
2. Sabit örneklemde gerçekleşen testin gücü nedir? (`power`)
3. Verilen örneklemde en küçük hangi etki tespit edilebilir? (`MDE`, minimum detectable effect)
Desteklenen analizler:
- Tek örneklem t testi.
- İki bağımsız örneklem t testi; eşit veya farklı grup oranları.
- Eşleştirilmiş t testi.
- Tek yönlü ANOVA (one-way ANOVA).
- Tek ve iki oran testi için z yaklaşımı.
`p` hesaplanmaz; çalışma bir null hipotez testi değil, planlama hesabıdır.

## 2. Girdiler
| Girdi | Tip | Zorunlu | Varsayılan / açıklama |
|-------|-----|---------|----------------------|
| `analysis_type` | string | Evet | `one_sample_t`, `two_sample_t`, `paired_t`, `anova`, `one_proportion`, `two_proportion` |
| `effect_size` | float | t / ANOVA | Cohen `d`, paired `d_z` veya ANOVA `f`; `>0` |
| `p1`, `p2` | float | Oran | Mutlak olasılıklar; `0<p<1`; `p1≠p2` |
| `p0` | float | Tek oran | Referans oran; `0<p0<1`; `p1≠p0` |
| `k` | int | ANOVA | Grup sayısı; `k≥2` |
| `alpha` | float | Hayır | `0.05` |
| `target_power` | float | Hayır | `0.80` |
| `alternative` | string | Hayır | `two-sided` / `less` / `greater`; varsayılan `two-sided` |
| `allocation_ratio` | float | İki grup | `n2/n1`; varsayılan `1.0` |
| `requested_n` | int | Güç hesabı | Tek örneklem/paired/tek oran: toplam n; iki grup/ANOVA: grup başına n |
| `n_range` | 2 int | Güç eğrisi | `[n_min,n_max]`; tek örneklem/paired/tek oran toplam n, diğerleri grup başına n; artış `n_step` |
- Cohen `d = δ/σ`; paired `d_z = mean(d)/sd(d)`.
- ANOVA `f = sqrt(Σ(μ_j−μ̄)²/k)/σ_within`; sabit grup etkileri altında `ncp=N·f²`.
- Oran etkisi mutlak fark `|p1−p2|` veya Cohen `h = 2[asin(√p1)−asin(√p2)]` olarak raporlanır.
- Eşit olmayan iki grupta `allocation_ratio=r` ise `n2=r·n1`; yuvarlama sonrası gerçek oran raporlanır.

## 3. Seçenekler
| Seçenek | Değerler | Varsayılan | Davranış |
|---------|---------|-----------|----------|
| `mode` | `required_n`, `achieved_power`, `power_curve`, `mde` | `required_n` | Hesap modu |
| `method` | `normal`, `noncentral` | `noncentral` | t/ANOVA için noncentral t/F; oran için normal z |
| `alternative` | `two-sided`, `less`, `greater` | `two-sided` | t/oran için kritik eşiği değiştirir; ANOVA yalnız `two-sided` kabul eder |
| `n_step` | int | 1 | Güç eğrisi adımı; `≥1` |
| `curve_points` | int | 50 | Eğri grafiğinde azami nokta; aday sayısı aşarsa eşit aralıkla örneklenir; `≥2` |
Mod davranışı:
- `required_n`: hedef güce ulaşan en küçük örneklemi bulur.
- `achieved_power`: `requested_n` için gücü hesaplar.
- `power_curve`: `n_range` üzerinde güç eğrisi üretir.
- `mde`: `requested_n` için minimum tespit edilebilir etkiyi bulur.

## 4. Varsayımlar ve kontroller
| CTRL ID | Kontrol | Kesin eşik / eylem |
|---------|---------|-------------------|
| `CTRL-MIN-N` | Geçerli tasarım | Tek örneklem: `n≥2`; iki örneklem: her grupta `n≥2`; paired: `n≥2`; ANOVA: `k≥2` ve `N≥k+1`; oran: `n≥1`; aksi halde hata |
| `CTRL-MISSING` | Ham veri | Uygulanmaz: planlama veri gözlemi üzerinde yapılır |
| `CTRL-NORM` | Normallik | Uygulanmaz: ham veri ve normallik testi yoktur |
| `CTRL-OUTLIER` | Grubbs aykırılık | Uygulanmaz: ham veri ve hata aykırılığı analizi yoktur |
- `0 < alpha < 1`; varsayılan `0.05`.
- `0 < target_power < 1`; varsayılan `0.80`.
- `effect_size > 0` ve sonlu; ANOVA `f>0`. `alternative=greater` pozitif etki, `less` negatif etki yönünü ifade eder; oranda `p1−p0` veya `p1−p2` yönüyle uyumlu olmalıdır.
- `0 < p0,p1,p2 < 1`; oran testinde `p1≠p0` veya `p1≠p2`.
- `allocation_ratio > 0` ve sonlu.
- `n_step≥1`; `curve_points≥2`; `requested_n` pozitif tamsayı.
- Planlama dağılımı, ölçüm skalası ve testin gerçek veride kullanılacak varyans/varyans bileşimiyle uyumlu varsayılır; bunlar raporda açıkça yazılır.
- T-testi gücü için population standart sapması biliniyor varsayılır; örneklem varyansı tahmini belirsizlik dahil edilmez.

## 5. Hesap

### 5.1 Ortak kritik değerler
`zcrit = Φ⁻¹(1−α/2)` (two-sided) veya `Φ⁻¹(1−α)` (one-sided).
`zpower = Φ⁻¹(power)`.
Güç (power): `P(H0 reddedilir | H1 doğrudur)`.
Cohen etki referansları:

| Ölçek | Küçük | Orta | Büyük |
|-------|------:|-----:|------:|
| Cohen `d` / `d_z` | 0.20 | 0.50 | 0.80 |
| ANOVA `f` | 0.10 | 0.25 | 0.40 |
| Cohen `h` (oran) | 0.20 | 0.50 | 0.80 |

### 5.2 t testi: gerekli örneklem
Normal yaklaşım (`method=normal`; noncentral modda başlangıç):
- Tek örneklem: `n = ceil[(zcrit+zpower)²/d²]`.
- İki bağımsız örneklem, eşit n: `n/group = ceil[2(zcrit+zpower)²/d²]`.
- İki bağımsız örneklem, `r=n2/n1`: `n1 = ceil[(zcrit+zpower)²(1+r)/(r·d²)]`; `n2=ceil(r·n1)`.
- Eşleştirilmiş: `n = ceil[(zcrit+zpower)²/d_z²]`.
`method=noncentral` ile tamsayı araması ve doğrulama; tek yönlü `greater` için `s=+1`, `less` için `s=−1` ve ncp işareti `s` ile çarpılır:
- Tek: `df=n−1`, `ncp=d·sqrt(n)`.
- İki bağımsız eşit n: `df=2n−2`, `ncp=d·sqrt(n/2)`.
- Paired: `df=n−1`, `ncp=d_z·sqrt(n)`.
- Güç: `P(T_noncentral > t_crit)`; one-sided için uygun kuyruk seçilir; `n_required` hedef güce ulaşan en küçük n'dir.
İki bağımsız eşit olmayan n, eşit popülasyon SD varsayımıyla: `df=n1+n2−2`, `ncp=d/sqrt(1/n1+1/n2)`; farklı varyans oranı bu sürümde desteklenmez.

### 5.3 ANOVA: gerekli örneklem
Dengeli tasarım: `N=k·n_group`; `n_group≥2` tamsayıdır (`df2=N−k≥1`).
Her aday N için:
- `df1=k−1`, `df2=N−k`, `ncp=N·f²`.
- Kritik: `F_crit=F⁻¹(1−α; df1,df2)`.
- Güç: `P(F_noncentral > F_crit)`.
- En küçük `n_group`/`N`, hedef güce ulaşana kadar tamsayı adımıyla artırılır; kapalı formül sonucu doğrudan kullanılmaz.

### 5.4 Oran: gerekli örneklem
Tek oran (`p0` karşı `p1`):
`n = ceil[(zcrit+zpower)²{p0(1−p0)+p1(1−p1)}/(p1−p0)²]`.
İki oran, eşit n:
`n/group = ceil[(zcrit+zpower)²{p1(1−p1)+p2(1−p2)}/(p1−p2)²]`.
İki oran, `r=n2/n1`:
`n1 = ceil[(zcrit+zpower)²{r·p1(1−p1)+p2(1−p2)}/{r(p1−p2)²}]`; `n2=ceil(r·n1)`.
- `p0` altında planlanan `n·p0<5` veya `n·(1−p0)<5` ise normal z gücü “küçük örneklem uyarısı” ile verilir; bu sürümde exact binomial güç hesabı yapılmaz.
- İki oran Fisher güç hesabı bu sürümde desteklenmez; desteklenmediği açıkça belirtilir.

### 5.5 Güç eğrisi
- `n_range` içindeki her aday n için yönteme göre güç hesaplanır.
- Eğri ilk hedefi aşan n'yi işaretler: `target_achieved=true/false`.
- Çıktı noktaları: `n`, `power`, `n_total`, varsa `n_per_group`.
- MDE modunda `requested_n` sabit; çıktıda `mde` ve `mde_metric` bulunur.

### 5.6 MDE
t testi, normal yaklaşım:
- Tek: `d_MDE=(zcrit+zpower)/sqrt(n)`.
- İki eşit n: `d_MDE=(zcrit+zpower)·sqrt(2/n)`.
- Paired: `d_z,MDE=(zcrit+zpower)/sqrt(n)`.
ANOVA `f_MDE`: noncentral F gücü hedef güce eşit olana kadar `f` kökü bulunur. Oran MDE: aynı ters n formülüyle `p1` veya `p2` çözülür; referans oran sabit tutulur. Eşit olmayan iki grupta t MDE, §5.2 güç denklemi sayısal köküyle bulunur.

## 6. Çıktı şeması
Ortak zarf: `00-index.md` §2. `results` içindeki skaler anahtarlar:
| Anahtar | Tip | Açıklama |
|---------|-----|----------|
| `statistic` | null | Güç analizinde test istatistiği yok |
| `p` | null | p-değeri hesaplanmaz |
| `df` | float/null | Uygulanan noncentral t/F tasarımına göre |
| `effect_size` | float | t: Cohen `d`/`d_z`; ANOVA: `f`; oran: Cohen `h`; MDE modunda hesaplanan etki |
| `effect_size_label` | string/null | Cohen referansına göre `küçük` / `orta` / `büyük` |
| `ci_low`, `ci_high` | null | Güven aralığı bu modülde üretilmez |
| `power` | float | `required_n` modunda ulaşılan güç; diğer modda hesaplanan güç |
| `n_required` | int/null | Hedef güce ulaşan toplam n; modda gerekmiyorsa `null` |
Ek alanlar: `n_per_group`, `allocation_ratio`, `alpha`, `target_power`, `alternative`, `method`, `effect_difference`, `achieved_power`, `target_achieved`, `mde`, `mde_metric`, `curve`, `assumptions`, `reference_only`.
`n_required` toplam gözlem sayısıdır; iki grup ve ANOVA için `n_per_group` ayrıca verilir. Tüm floatlar `round(x,6)`; `n_required` ve `n_per_group` tamsayıdır.

## 7. Kenar durumlar
| Durum | Davranış |
|-------|----------|
| `effect_size=0` | Sınırsız büyüklükte etki; `n_required` üretilemez, hata |
| Oran `p1=p2` | Sıfır etki; hata |
| `alpha≥1` veya `target_power≥1` | Aralık hatası |
| ANOVA `N≤k` | `CTRL-MIN-N` hatası |
| Eşit olmayan n yuvarlaması | Gerçek `n1,n2` ve gerçek oran yeniden raporlanır |
| `requested_n` minimumu sağlamıyor | Hata; sonuç üretilmez |
| Oran için `n·p0<5` | Küçük örneklem uyarısı; exact yöntem önerilir |
| ANOVA df2 değişir | Noncentral F her aday N için yeniden hesaplanır |
| `n_range` ters | `n_min≤n_max` değilse hata |
| Eğri hedefi hiç geçmiyor | `target_achieved=false`; en yüksek güç noktası raporlanır |
| MDE modu | `n_required=null`; `mde` doldurulur |

## 8. Yorum şablonu
- **required_n:** “*Belirtilen etki, α=… ve hedef güç … için toplam n=… gözlem gerekir (grup başına n=…).*”
- **achieved_power:** “*n=… örneklemde, δ=… etkisi için gerçekleşen güç …’tür.*”
- **Güç hedefi sağlanıyorsa:** “*Planlanan örneklem hedef güce ulaşır.*”
- **Güç hedefi sağlanmıyorsa:** “*Planlanan örneklem hedef güce ulaşmaz; n=… gerekir.*”
- **power_curve:** “*Güç eğrisi n=… ile n=… aralığında incelenmiştir; eğri … noktasında hedefi geçer.*”
- **MDE:** “*n=… örneklemde tespit edilebilir minimum etki …’tür (Cohen d=…).*”
- **Tek yönlü:** “*Bu sonuç yalnız [tanımlı yön] hipotezi için geçerlidir.*”
- **Küçük örneklem uyarısı:** “*Normal yaklaşımın varsayımı sağlanmıyor; exact yöntem veya daha büyük örneklem değerlendirilmelidir.*”

## 9. Referans
- Cohen, J., *Statistical Power Analysis for the Behavioral Sciences*, 2nd Ed., Lawrence Erlbaum, 1988.
- Faul, F., Erdfelder, E., Buchner, A. & Gasser, T., “G*Power 3.1”, *Behavior Research Methods, Instruments, & Computers*, 2007.
- Chow, S.-C., Shao, J. & Wang, H., *Sample Size Calculations in Clinical Research*, 2nd Ed., Chapman & Hall/CRC, 2008.
- NIST/SEMATECH e-Handbook of Statistical Methods, §1.3.5 ve §7.
- `scipy.stats.nct`, `scipy.stats.ncf` ve `scipy.stats.norm` resmi dokümantasyonu.
- `statsmodels.stats.power` resmi dokümantasyonu.
---

## Geliştirici Notları
Önerilen saf Python arayüzleri:
```python
power_t_test(analysis_type, effect_size, *, requested_n=None, alpha=0.05,
             target_power=0.80, alternative="two-sided", allocation_ratio=1.0)
power_anova(effect_size, k, *, requested_n=None, alpha=0.05,
            target_power=0.80, alternative="two-sided")
power_proportion(p1, *, p0=None, p2=None, requested_n=None, alpha=0.05,
                 target_power=0.80, alternative="two-sided", allocation_ratio=1.0)
mde(analysis_type, requested_n, *, alpha=0.05, target_power=0.80,
    alternative="two-sided", p0=None, k=None)
power_curve(analysis_type, n_range, **kwargs)
```
- Girdi validasyonu, `CTRL-MIN-N`, etki ve oran sınırları hesap öncesi zorunlu.
- `required_n` sonucu yalnız noncentral t/F veya z tabanlı formül tutarlılığını sağladıktan sonra kabul edilir; iki bağımsız t testinde eşit popülasyon SD varsayımı açıkça raporlanır.
- Eşlik testi toleransı: güç `atol=1e-10`; ncp `atol=1e-10`; etki/MDE `atol=1e-10`; `n_required` tam sayı ve tam eşitlik; df tam sayı.
- `statsmodels.stats.power` ile desteklenen tasarımlarda karşılaştırma toleransı `rtol=1e-7, atol=1e-10`; fark varsa formül/kritik değer kaynağı rapora eklenir.
- `curve` JSON dizisinde yalnız `n` ve `power` gibi ölçeklenebilir alanlar tutulur; geçici hesap nesneleri API'ye sızmaz.

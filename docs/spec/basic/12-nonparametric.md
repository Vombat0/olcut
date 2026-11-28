# Nonparametrik Testler (Nonparametric Tests)

**Dosya:** `12-nonparametric.md`  
**Sürüm:** 1.0  
**Tarih:** 2026-11-28  
**Analiz kodu:** `basic/12-nonparametric`  
**İlişki:** `00-index.md` §2 (ortak çıkış zarfı), §3 (ortak kontroller), §4 (minimum n)

---

## 1. Amaç

Dağılım biçimi varsayımı güvenilir olmayan, küçük örneklemli veya sıralı (ordinal) verilerde konum (location) farklarını test eder.

| Test | Tasarım | Karşılaştırma |
|------|---------|----------------|
| Mann–Whitney U | İki bağımsız grup | A grubu B grubundan farklı mı? |
| Wilcoxon işaretli sıra | Eşleştirilmiş ölçümler | Öncesi/sonrası farklı mı? |
| Kruskal–Wallis H | `k ≥ 2` bağımsız grup | En az bir grup farklı mı? |

Nonparametrik test şu durumlarda tercih edilir:

- Normallik varsayımı ihlal edilmişse; özellikle ağır kuyruk veya çarpık dağılımda.
- Küçük örneklemde parametrik testin p-değeri kararlılığı zayıfsa.
- Veri sıralıysa: yalnız sıra bilgisi anlamlıysa ortalama yerine sıra istatistiği kullanılır.
- Aykırı değerler bulunduğunda: sıra testleri ortalamadan daha az etkilenir; aykırı değer yine de atılmaz.

Varsayımlar sağlanıyorsa parametrik test genellikle daha güçlüdür. “Nonparametrik” her koşulda parametrik testten üstün değildir. `n ≥ 30` olduğunda CLT (central limit theorem) nedeniyle parametrik t testi hâlâ geçerli bir yaklaşımdır; özellikle Welch t testinde grup başına `n ≥ 30` pratik referanstır.

## 2. Girdiler

| Girdi | Tip | Zorunlu | Açıklama |
|-------|-----|---------|----------|
| `value_col` | sayısal | Tüm testler | Ölçüm değerleri; sıralı veri de sayısal kodlanabilir |
| `group_col` | metin/kategorik | MW, KW | Grup etiketi; en az iki grup |
| `pair_id` | metin | Wilcoxon | Aynı denek/üniteyi eşleştiren anahtar |
| `before_col`, `after_col` | sayısal | Wilcoxon | Alternatif: iki eşleştirilmiş ölçüm kolonu |
| `alternative` | string | Hayır | `two-sided` / `less` / `greater`; varsayılan `two-sided` |
| `method` | string | Hayır | `auto`, `exact`, `asymptotic`; varsayılan `auto` |
| `alpha` | float | Hayır | Varsayılan `0.05` |

- MW yalnız iki grup kabul eder; üç veya daha fazla grup için Kruskal–Wallis kullanılır.
- Wilcoxon her denek için tam bir çift ister; eksik çift listwise silinir.
- `CTRL-MISSING`: `n_dropped > 0` → `warn`; silinen satır sayısı raporlanır.

## 3. Seçenekler

| Seçenek | Değerler | Varsayılan | Davranış |
|---------|---------|-----------|----------|
| `test` | `mann_whitney`, `wilcoxon`, `kruskal_wallis` | zorunlu | Seçilen test |
| `method` | `auto`, `exact`, `asymptotic` | `auto` | Exact yalnız uygun küçük örneklem ve tie yoksa |
| `alternative` | `two-sided`, `less`, `greater` | `two-sided` | Tek yönlü hipotezin yönü |
| `correct_ties` | `true`, `false` | `true` | Asymptotik varyans için tie düzeltmesi |
| `post_hoc` | `none`, `dunn` | `none` | KW sonrası Dunn pairwise karşılaştırması |
| `multiplicity` | `bonferroni`, `holm` | `bonferroni` | Dunn p-değeri düzeltmesi |

Exact yöntem kuralları:

- MW: `min(n1,n2) ≤ 8` ve tie yoksa exact; diğer durumda asymptotic.
- Wilcoxon: sıfır olmayan fark sayısı `n_eff ≤ 25` ve tie yoksa exact; diğer durumda asymptotic.
- KW: yalnız asymptotic; küçük örneklem exact/permutation uygulanmaz ve uyarı verilir.

## 4. Varsayımlar ve kontroller

| CTRL ID | Kontrol | Kesin eşik / eylem |
|---------|---------|-------------------|
| `CTRL-MISSING` | Listwise silme | `n_dropped > 0` → `warn`; silinen satır `data_summary` içinde |
| `CTRL-MIN-N` | Minimum örneklem | MW: her grupta `n ≥ 4`; Wilcoxon: `n ≥ 6`; KW: her grupta `n ≥ 5`; aksi halde hesap yapılmaz, hata |
| `CTRL-NORM` | Normallik bataryası | AD (`n≥8`) + SW (`3≤n≤5000`) + RJ (`4≤n≤1000`); `p ≥ 0.05` → pass; `0.01 ≤ p < 0.05` → warn; `p < 0.01` → fail; MW/KW’de teşhis amaçlı |
| `CTRL-OUTLIER` | Grubbs aykırılık | `G_max > G_krit` → `warn`; değer atılmaz |
| `CTRL-SHAPE` | MW dağılım şekli | Levene(ranks): `p ≥ 0.05` → pass; `0.01 ≤ p < 0.05` → warn; `p < 0.01` → fail |
| `CTRL-INDEP` | Gözlemlerin bağımsızlığı | `timestamp` varsa runs testi `p < 0.05` → `fail`; timestamp yoksa açık kullanıcı beyanı zorunlu, beyan yoksa `fail` |

- MW/KW için gözlemler arasında ve gruplar arası bağımsızlık gerekir; aynı denek iki grupta yer alamaz. Wilcoxon çiftleri içinde bağımlılık beklenir; çiftler arası bağımsızlık gerekir.
- `CTRL-NORM` küçük n'de düşük güçlüdür; `p < 0.05` olmadığı için parametrik test önerilmez.
- `CTRL-SHAPE` `fail` ise MW sonucu “medyan farkı” diye yorumlanmaz; dağılım/stochastic dominance farkı aranır.
- Grubbs uyarısı testi durdurmaz; duyarlılık koşusu önerilir, değer sessizce silinmez.

## 5. Hesap

### 5.1 Mann–Whitney U

Birleşik örneklem küçükten büyüğe sıralanır; ortalama sıralar (average ranks) verilir. `R1` birinci grubun sıra toplamıdır:

`U = R1 − n1(n1+1)/2`.

`μ_U = n1n2/2`.

Tie düzeltmeli asymptotic varyans:

`σ²_U = n1n2/12 × [N+1 − Σ(t_j³−t_j)/(N(N−1))]`.

- `t_j`: birleşik örneklemde aynı değeri taşıyan tie grubunun boyutu.
- İki yönlü z testi: `z = (U−μ_U−sgn(U−μ_U)·0.5)/σ_U`; süreklilik düzeltmesi `0.5`.
- Exact p, tie yokken sabit kenar toplamları altındaki olasılık dağılımından hesaplanır; iki yönlü p `min(1, 2·min[P(U≤U_obs), P(U≥U_obs)])`, tek yönlü p seçilen kuyruktur.
- Rank-biserial etki (U birinci gruba ait): `r_rb = 2U/(n1n2) − 1`, `−1 ≤ r_rb ≤ 1`.
- `r_rb > 0`: birinci grup daha yüksek sıralarda; `r_rb < 0`: daha düşük sıralarda.

### 5.2 Wilcoxon işaretli sıra

- Çift farkları `d_i = after_i − before_i`; sıfır farklar sıralamadan çıkarılır. `n`: geçerli çift sayısı; `n_eff`: sıfır olmayan fark sayısı; `CTRL-MIN-N` için `n` kullanılır.
- Mutlak farklar sıralanır; ortalama sıralar verilir.
- `W+ = Σ_{d_i>0} rank(|d_i|)`; `W− = Σ_{d_i<0} rank(|d_i|)`; raporlanan `W = min(W+,W−)`.
- Test istatistiği: `V = W+ − n_eff(n_eff+1)/4`; exact iki yönlü p `min(1, 2·min[P(W+≤W+_obs), P(W+≥W+_obs)])`, tek yönlü p seçilen kuyruktur.
- Tie düzeltmeli asymptotic varyans: `σ²_W = n_eff(n_eff+1)(2n_eff+1)/24 − Σ(t_j³−t_j)/48`.
- Rank-biserial etki: `r_rb = 2W+ / [n_eff(n_eff+1)/2] − 1`, `−1 ≤ r_rb ≤ 1`.
- “Medyan farkı” yorumu fark dağılımının simetrik olduğu ek varsayımına bağlıdır.

### 5.3 Kruskal–Wallis H

`H = 12/[N(N+1)] × Σ(R_j²/n_j) − 3(N+1)`.

Tie düzeltmesi:

`C = 1 − Σ(t_j³−t_j)/(N³−N)`; `H_corrected = H/C`.

- `df = k−1`; `p = P(χ²_df ≥ H_corrected)`.
- `C ≤ 0` ise hesap yapılamaz; tüm değerler aynıysa `H=0` bilgisine rağmen varyans da sıfırdır.
- Etki büyüklüğü: `ε² = max(0, min(1, (H_corrected−(k−1))/(N−k)))`.
- Anlamlı H yalnız “en az bir grup farklıdır” der; hangi grupların farklılaştığını Dunn belirler.

### 5.4 Dunn post-hoc

- Tüm gözlemler birlikte sıralanır; grup ortalama sıraları `R̄_i` hesaplanır.
- Tie düzeltmeli standart hata: `SE_ij = sqrt{[N(N+1)/12 − Σ(t³−t)/(12(N−1))] × (1/n_i+1/n_j)}`.
- `z_ij = (R̄_i−R̄_j)/SE_ij`; ham p-değeri iki taraflı standart normal dağılımdan.
- Çoklu karşılaştırma: `bonferroni` varsayılan, `holm` seçenek; `p_raw` ve `p_adj` birlikte raporlanır.

## 6. Çıktı şeması

Ortak zarf: `00-index.md` §2. `results` içindeki skaler anahtarlar:

| Anahtar | Tip | Açıklama |
|---------|-----|----------|
| `statistic` | float | MW: U; Wilcoxon: W; KW: H_corrected |
| `p` | float | Ham p-değeri |
| `df` | float/null | KW: `k−1`; MW/Wilcoxon: `null` |
| `effect_size` | float | MW/Wilcoxon: `r_rb`; KW: `ε²` |
| `effect_size_label` | string | MW/Wilcoxon: mutlak `r_rb` ile etiket; KW: `ε²` ile etiket |
| `ci_low`, `ci_high` | float/null | Raporlanan CI yoksa `null` |
| `power`, `n_required` | null | Bu analizde hesaplanmaz |

Ek alanlar: `method`, `statistic_name`, `n1`, `n2`, `n_pairs`, `k`, `n_used`, `n_dropped`, `post_hoc`, `reference_only`.

Etki etiketleri: mutlak `r_rb < 0.10` → `zayıf`; `0.10 ≤ |r_rb| < 0.30` → `orta`; `|r_rb| ≥ 0.30` → `güçlü`; KW `ε² < 0.06` → `küçük`, `0.06–0.14` → `orta`, `≥0.14` → `büyük`.

## 7. Kenar durumlar

| Durum | Davranış |
|-------|----------|
| Minimum n sağlanmıyor | Hesap yapılmaz; `error` |
| MW'de üçten fazla grup | Hata; KW seçilmeli |
| Exact yöntemde tie | Exact kullanılamaz; asymptotic + tie düzeltmesi |
| Wilcoxon'da tüm farklar sıfır | Hata; varyans/test tanımsız |
| Wilcoxon'da geçerli çift sayısı `n<6` | Hata; sıfır farklar hesaplanan testten çıkarılır |
| KW'de `k=1` veya `N≤k` | Hata |
| KW'de `C≤0` | Hata; rank varyansı hesaplanamaz |
| MW şekli farklı | Etki “medyan farkı” olarak adlandırılmaz |
| Çok büyük N | p küçük olsa bile etki büyüklüğü raporlanır; CI bu sürümde `null` kalır |
| `n_dropped > 0` | Sonuç üretilir; `warn` ve silinen sayı raporlanır |
| Grubbs uyarısı | Değer atılmaz; duyarlılık koşusu önerilir |

## 8. Yorum şablonu

- **MW, p `< 0.05`, şekil benzer:** “*A grubunun konum dağılımı B grubundan farklıdır (U=…, p=…, r_rb=…). Medyanlar arasında fark olduğu dağılım şekli benzerliğiyle uyumludur.*”
- **MW, p `< 0.05`, şekil farklı:** “*Grupların konum veya dağılım sıralaması farklıdır; yalnız medyan farkına indirgenemez.*”
- **Wilcoxon, p `< 0.05`:** “*Eşleştirilmiş ölçümlerde yönü hesaba katılan orta fark sıfırdan farklıdır (W=…, p=…, r_rb=…).*”
- **KW, p `< 0.05`, Dunn yok:** “*En az bir grup farklıdır; hangi çiftlerin farklılaştığı belirlenmemiştir.*”
- **KW, p `< 0.05`, Dunn sonucu:** “*Dunn düzeltilmiş karşılaştırmalarına göre farklı çiftler: ….*”
- **p `≥ 0.05`:** “*Bu örneklemde fark bulunamadı; bu, eşitlik kanıtı değildir.*”
- **CTRL-MIN-N hatası:** “*Minimum örneklem koşulu sağlanmadığı için inferansal test yapılmadı.*”

## 9. Referans

- Mann, H.B. & Whitney, D.R., “On a Test of Whether One of Two Random Variables Is Stochastically Larger Than the Other”, *Annals of Mathematical Statistics*, 1947.
- Wilcoxon, F., “Individual Comparisons by Ranking Methods”, *Biometrics Bulletin*, 1945.
- Kruskal, W.H. & Wallis, W.A., “Use of Ranks for One-Way Analysis of Variance”, *Journal of the American Statistical Association*, 1957.
- Dunn, O.J., “Multiple Comparisons Using Rank Sums”, *Technometrics*, 1964.
- Brown, A.C. & Forsythe, A.F., “Robust Tests for the Equality of Variances”, *Biometrika*, 1974.
- NIST/SEMATECH e-Handbook of Statistical Methods, §1.3.5 ve §7.
- `scipy.stats.mannwhitneyu`, `wilcoxon` ve `kruskal` resmi dokümantasyonu.

---

## Geliştirici Notları

Önerilen saf Python arayüzleri:

```python
mann_whitney_u(groups, *, alternative="two-sided", method="auto", alpha=0.05)
wilcoxon_signed_rank(pairs, *, alternative="two-sided", method="auto", alpha=0.05)
kruskal_wallis(groups, *, alpha=0.05, post_hoc="none", multiplicity="bonferroni")
```

- `groups`: bağımsız grupların sayı dizileri; `pairs`: eşleştirilmiş `(before, after)` çiftleri.
- Uygulama sırası: eksikleri sil → grup/çift sayısını doğrula → `CTRL-MIN-N` → sırala ve ortalama rank ver → yöntem seç → tie düzeltmesi → p ve etki.
- Exact p için aynı marjinal tablo olasılıkları altında olasılık dağılımını kullan; tie varsa exact yolu aç.
- Eşlik testi toleransı: U/W/H `atol=1e-10, rtol=1e-7`; p `atol=1e-10`; df tam sayı; `r_rb` ve `ε²` `atol=1e-10`; ortalama rank `atol=1e-12`.
- `scipy.stats` ile aynı seçim kuralı kullanılıyorsa yöntem sınırını `method` alanında kaydet; yaklaşık ve exact p'ler aynı `results.p` içinde karıştırılmaz.
- `n≥30` t testi geçerliliği yalnız bir varsayım notudur; bu modülün hesapladığı test t testi değildir.

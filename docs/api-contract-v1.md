# Ölçüt API Sözleşmesi v1

Bu dosya **tek doğru kaynaktır**. Compute servisi (`services/compute`, port 8000) ile web
uygulaması (`apps/web`, port 3000) arasındaki sözleşmeyi tanımlar. Bir taraf bunu değiştirirse
önce bu dosya güncellenir.

Tüm yanıtlar JSON. Tüm hata yanıtları `{"error": {"code": "...", "message_tr": "..."}}`.
Türkçe alanlar `_tr` sonekiyle biter.

---

## 1. Veri yükleme

### `POST /api/datasets`

`multipart/form-data`, alan adı `file`. CSV, TSV, XLSX. Maksimum 100 MB.

Yanıt `201`:

```json
{
  "dataset_id": "ds_ab12cd34",
  "source_name": "olcumler.xlsx",
  "row_count": 125,
  "column_count": 3,
  "columns": [
    {
      "name": "cap",
      "dtype": "numeric",
      "index": 0,
      "missing_count": 0,
      "unique_count": 118,
      "confidence": 0.98,
      "stats": { "min": 8.12, "max": 12.44, "mean": 10.03, "std": 0.71 }
    },
    {
      "name": "vardiya",
      "dtype": "categorical",
      "index": 1,
      "missing_count": 0,
      "unique_count": 3,
      "confidence": 0.95,
      "stats": { "levels": ["A", "B", "C"] }
    }
  ],
  "preview": {
    "rows": [["10.2", "A"], ["10.5", "B"]],
    "truncated": true
  },
  "warnings": ["1 kolonda Türkçe ondalık ayırıcı algılandı."]
}
```

`dtype` ∈ `numeric | categorical | datetime | boolean | empty`.
`preview.rows` en fazla 20 satır, değerler **string** (kayıpsız gösterim).

Hatalar: `400 INVALID_FILE`, `413 FILE_TOO_LARGE`, `422 UNPARSEABLE`.

### `GET /api/datasets/{dataset_id}`

Yükleme yanıtının aynısı (preview dahil). `404 DATASET_NOT_FOUND`.

### `DELETE /api/datasets/{dataset_id}`

`204`. Bellek/temp temizliği.

---

## 2. Analiz çalıştırma

### `POST /api/analyses`

```json
{
  "dataset_id": "ds_ab12cd34",
  "analysis_id": "imr_chart",
  "params": {
    "value_column": "cap",
    "subgroup_size": 1,
    "usl": 12.0,
    "lsl": 8.0,
    "target": 10.0,
    "rules": "nelson"
  }
}
```

`analysis_id` desteklenen değerler (v1):

| analysis_id | Zorunlu params | Amaç |
|---|---|---|
| `descriptive` | `value_column` | Tanımlayıcı istatistik + histogram verisi |
| `imr_chart` | `value_column` | I-MR kontrol kartı |
| `xbar_r_chart` | `value_column`, `subgroup_size` | X̄-R kontrol kartı |
| `capability` | `value_column`, `usl` veya `lsl` | Süreç yeterliliği |
| `quality_dashboard` | `value_column`, `usl`/`lsl`, `subgroup_size` | Kontrol kartı + yeterlilik + karar |

Opsiyonel: `usl`, `lsl`, `target`, `subgroup_size` (varsayılan 1), `stage_column`, `alpha` (0.05).

Yanıt `200` — **AnalysisResult** (mevcut `packages/contracts/AnalysisResult.json` şeması) **artı**
UI için gerekli iki alan:

```json
{
  "run_id": "run_9876",
  "analysis_id": "quality_dashboard",
  "status": "ok",
  "executed_at": "2026-11-28T12:00:00Z",

  "graphs": [
    {
      "id": "i_chart",
      "type": "control_chart",
      "title_tr": "Bireysel Değerler (I) Kartı",
      "spec": {
        "series": [10.2, 10.5, 9.8],
        "x_labels": ["1", "2", "3"],
        "center": 10.03,
        "ucl": 12.07,
        "lcl": 9.18,
        "sigma": 0.48,
        "spec_limits": { "usl": 12.0, "lsl": 8.0, "target": 10.0 },
        "violations": [ { "index": 30, "rule": 1, "label_tr": "3σ dışında" } ]
      }
    }
  ],

  "checks": [
    {
      "check": "capability_normality",
      "status": "pass",
      "evidence": { "test": "Anderson-Darling", "stat": 0.42, "p": 0.2 },
      "message_tr": "Dağılım normal (AD p = 0,200); ...",
      "remedy_tr": "Normallik sağlanıyor; ...",
      "weight": 2
    }
  ],

  "report_card": {
    "status": "ok",
    "score": 90.0,
    "summary_tr": "Sonuç genel olarak güvenilir. ...",
    "counts": { "pass": 4, "warn": 1, "fail": 0, "na": 0 }
  },

  "decision": {
    "decision": "STABLE_CAPABLE",
    "decision_tr": "KARARLI ve YETERLİ",
    "icon": "🟢",
    "color": "green",
    "recommended_actions": ["Süreci izlemeye devam edin"]
  }
}
```

`decision` yalnızca `quality_dashboard` için dolu; diğerlerinde `null`.

`graphs[].spec` tipleri:

**`control_chart`** — `series` (sayı dizisi), `x_labels`, `center`, `ucl`, `lcl`,
`spec_limits` (opsiyonel), `violations` (opsiyonel `[{index, rule, label_tr}]`),
`zones` (opsiyonel: 1σ ve 2σ sınırları).

**`histogram`** — `bins: [{x0, x1, count}]`, `spec_limits` (opsiyonel), `normal_curve: [{x, y}]` (opsiyonel).

**`pareto`** — `categories: [{name, count, cumulative_pct}]`.

**`scatter`** — `points: [{x, y, label?}]`, `fit_line` (opsiyonel `{slope, intercept, r2}`).

Hatalar: `404 DATASET_NOT_FOUND`, `400 MISSING_PARAM`, `422 ANALYSIS_FAILED`
(`message_tr` kullanıcıya ne yapacağını söyler).

### `GET /api/analyses/{run_id}`

Aynı AnalysisResult. Sonuçlar süreç belleğinde 1 saat tutulur.

---

## 3. Analiz kataloğu

### `GET /api/analyses/catalog`

```json
{
  "categories": [
    {
      "id": "spc",
      "name_tr": "Süreç Kontrolü",
      "analyses": [
        {
          "id": "imr_chart",
          "name_tr": "I-MR Kontrol Kartı",
          "description_tr": "Tek ölçümlü süreçlerde kararlılık takibi",
          "requires": ["value_column"],
          "optional": ["usl", "lsl"]
        }
      ]
    }
  ]
}
```

---

## 4. Sağlık

### `GET /health`

`{"status": "ok", "service": "compute", "version": "0.2.0", "analyses": 5}`

---

## 5. Web tarafı proxy

Web, tarayıcıdan gelen istekleri `/api/compute/*` üzerinden compute'a iletir
(`COMPUTE_API_URL`, varsayılan `http://localhost:8000`). Proxy **gövdeyi olduğu gibi**
aktarır, durum kodunu korur, 60 saniye zaman aşımı uygular.

## 6. UI davranış kuralları

- `report_card.status` = `ok` → yeşil, `caution` → sarı, `risk` → kırmızı, `na` → gri.
- `check.status` = `pass` → ✓, `warn` → !, `fail` → ✕, `na` → —.
- Sayı biçimi: ondalık **virgül**, binlik **nokta**, `p < 0,001` özel gösterim.
- Grafikler SVG ile çizilir; harici grafik kütüphanesi yok.
- Yükleme sırasında iskelet gösterilir; hata mesajı `message_tr` olduğu gibi gösterilir.

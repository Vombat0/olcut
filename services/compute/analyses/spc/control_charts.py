"""Ölçüt — Kontrol Kartları (Değişkenler ve Nitelikler).

I-MR, X̄-R, X̄-S (değişkenler) ve P, NP, C, U (nitelikler) kartları.
Formüller ve sabitler docs/spec/spc/control-charts.md'den birebir alınmıştır.

Her fonksiyon saf (pure) ve deterministiktir; ``AnalysisResult`` şemasına
uyun sözlük döndürür: ``scalars``, ``tables``, ``graphs``, ``warnings``
(+ ek olarak tam doküman yapısı ``chart`` ve düzleştirilmiş ``violations``).

Sabit kaynakları: docs/spec/spc/control-charts.md §2 (tablolar),
AIAG SPC 2nd Ed. Appendix A, Montgomery Tables VI-VII.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import constants as C
from .run_rules import check_nelson_rules

# --------------------------------------------------------------- #
# Girdi doğrulama yardımcıları
# --------------------------------------------------------------- #


def _as_float_1d(values, name: str = "values") -> np.ndarray:
    """Girdiyi sonlu float64 dizisine çevirir; hatalarda Türkçe mesaj."""

    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1:
        # 2D tek kolon kabul et (shape (m, 1)).
        if arr.ndim == 2 and arr.shape[1] == 1:
            arr = arr.ravel()
        else:
            raise ValueError(
                f"{name} tek boyutlu sayısal dizi olmalıdır, gelen boyut: "
                f"{arr.ndim} (şekil {arr.shape})."
            )
    if arr.size == 0:
        raise ValueError(f"{name} boş — en az bir gözlem gerekir.")
    if not np.all(np.isfinite(arr)):
        raise ValueError(
            f"{name} NaN/Inf içeriyor — önce eksik veya bozuk değerleri temizleyin."
        )
    return arr


def _validate_stage(stage: Optional[Sequence], m: int) -> np.ndarray:
    """Nokta bazlı aşama etiketlerini doğrular; yoksa tek aşama üretir."""

    if stage is None:
        return np.array(["S1"] * m, dtype=object)
    labels = np.asarray([str(s) for s in stage], dtype=object)
    if labels.shape[0] != m:
        raise ValueError(
            f"stage dizisi uzunluğu ({labels.shape[0]}) nokta sayısına ({m}) "
            "eşit olmalıdır."
        )
    return labels


def _stage_blocks(labels: np.ndarray) -> List[Tuple[str, int, int]]:
    """Ardışık aynı etiketli blokları [(etiket, başlangıç, bitiş)] döndürür."""

    blocks: List[Tuple[str, int, int]] = []
    start = 0
    for i in range(1, labels.shape[0] + 1):
        if i == labels.shape[0] or labels[i] != labels[start]:
            blocks.append((str(labels[start]), start, i - 1))
            start = i
    return blocks


def _parse_subgroups(
    data,
    subgroup_size: Optional[int],
    name: str = "data",
) -> Tuple[List[np.ndarray], List[str]]:
    """Alt grupları ayrıştırır ve uyarı listesi döndürür.

    Kabul edilen girdiler:
      - düz değer dizisi + ``subgroup_size=n`` → ardışık n'li parçalar
      - listelerin listesi / 2B dizi → her satır bir alt grup (değişken n)

    Kısmi son alt grup korunur (data-requirements.md ``reduce_n`` politikası);
    n < 2 olan alt gruplar atılır ve uyarı üretilir.
    """

    warnings: List[str] = []

    # 2B girdi mi? (listelerin listesi veya 2D array; satır uzunlukları değişken olabilir)
    if isinstance(data, (list, tuple)) and len(data) > 0 and all(
        isinstance(r, (list, tuple, np.ndarray)) for r in data
    ):
        rows: List[np.ndarray] = []
        for j, row in enumerate(data):
            arr = _as_float_1d(row, name=f"{name}[{j}]")
            rows.append(arr)
        if subgroup_size is not None:
            sizes = {r.shape[0] for r in rows}
            if len(sizes) == 1 and next(iter(sizes)) != int(subgroup_size):
                warnings.append(
                    f"subgroup_size={subgroup_size} verildi ama veri satırları "
                    f"n={next(iter(sizes))}; satır yapısı kullanıldı."
                )
    else:
        flat = _as_float_1d(data, name=name)
        if subgroup_size is None:
            raise ValueError(
                f"{name} düz dizi verildiğinde subgroup_size belirtilmelidir "
                "(örn. 5) ya da veri alt grup listesi olarak verilmelidir."
            )
        if isinstance(subgroup_size, bool) or not isinstance(subgroup_size, (int, np.integer)):
            raise ValueError(
                f"subgroup_size tam sayı olmalıdır, gelen: {subgroup_size!r}."
            )
        if subgroup_size < 2:
            raise ValueError(
                f"X̄-R / X̄-S için subgroup_size >= 2 olmalıdır, gelen: {subgroup_size}. "
                "n=1 veri için imr_chart kullanın."
            )
        n = int(subgroup_size)
        rows = []
        for start in range(0, flat.shape[0], n):
            rows.append(flat[start : start + n])
        if flat.shape[0] % n != 0:
            warnings.append(
                f"Son alt grup eksik: {flat.shape[0]} gözlem {n}'ye tam "
                "bölünmüyor — eksik alt grup reduced-n ile değerlendirildi."
            )

    # n < 2 alt grupları atla (uyarı ile).
    keep: List[np.ndarray] = []
    for j, row in enumerate(rows):
        if row.shape[0] < 2:
            warnings.append(
                f"Alt grup {j + 1} tek gözlemli (n=1) — X̄-R/S için atıldı; "
                "n=1 gözlemler için imr_chart kullanın."
            )
        else:
            keep.append(row)
    return keep, warnings


def _scalar(key: str, value: float, label_tr: str, fmt: str = "%.4f") -> Dict:
    """AnalysisResult.scalars girdisi üretir."""
    return {"value": float(value), "label_tr": label_tr, "format": fmt}


def _table(table_id: str, title_tr: str, columns: List[Dict], rows: List[Dict]) -> Dict:
    """AnalysisResult.tables girdisi üretir."""
    return {"id": table_id, "title_tr": title_tr, "columns": columns, "rows": rows}


def _graph(graph_id: str, graph_type: str, spec: Dict) -> Dict:
    """AnalysisResult.graphs girdisi üretir."""
    return {"id": graph_id, "type": graph_type, "spec": spec}


def _build_result(
    chart_type: str,
    stages_payload: List[Dict],
    overall: Dict,
    warnings: List[str],
    points_rows: List[Dict],
    violations: List[Dict],
    aux_rows: Optional[List[Dict]] = None,
    aux_table_id: Optional[str] = None,
    aux_title_tr: Optional[str] = None,
) -> Dict:
    """Ortak AnalysisResult sözlüğünü kurar.

    stages_payload: control-charts.md §6 StageOutput yapısı.
    overall: tüm veri üzerinden hesaplanan ortak değerler.
    """

    tables = [
        _table(
            "chart_points",
            f"{chart_type} kart noktaları ve limitleri",
            [
                {"key": "index", "label_tr": "İndeks", "type": "integer"},
                {"key": "stage", "label_tr": "Aşama", "type": "string"},
                {"key": "value", "label_tr": "Değer", "type": "number"},
                {"key": "cl", "label_tr": "Merkez çizgisi (CL)", "type": "number"},
                {"key": "ucl", "label_tr": "Üst kontrol limiti (UCL)", "type": "number"},
                {"key": "lcl", "label_tr": "Alt kontrol limiti (LCL)", "type": "number"},
                {"key": "violations", "label_tr": "İhlal edilen kurallar", "type": "string"},
            ],
            points_rows,
        )
    ]
    if aux_rows is not None and aux_table_id is not None:
        tables.append(
            _table(
                aux_table_id,
                aux_title_tr or "",
                [
                    {"key": "index", "label_tr": "İndeks", "type": "integer"},
                    {"key": "stage", "label_tr": "Aşama", "type": "string"},
                    {"key": "value", "label_tr": "Değer", "type": "number"},
                    {"key": "cl", "label_tr": "Merkez çizgisi (CL)", "type": "number"},
                    {"key": "ucl", "label_tr": "Üst kontrol limiti (UCL)", "type": "number"},
                    {"key": "lcl", "label_tr": "Alt kontrol limiti (LCL)", "type": "number"},
                    {"key": "violations", "label_tr": "İhlal edilen kurallar", "type": "string"},
                ],
                aux_rows,
            )
        )

    viol_rows = [
        {
            "rule": v["rule"],
            "index": v["index"],
            "window_start": v["window_start"],
            "window_end": v["window_end"],
            "severity": v["severity"],
            "message_tr": v["message_tr"],
        }
        for v in violations
    ]
    if viol_rows:
        tables.append(
            _table(
                "violations",
                "Nelson/WE kural ihlalleri",
                [
                    {"key": "rule", "label_tr": "Kural no", "type": "integer"},
                    {"key": "index", "label_tr": "Nokta indeksi (0-tabanlı)", "type": "integer"},
                    {"key": "window_start", "label_tr": "Pencere başlangıcı", "type": "integer"},
                    {"key": "window_end", "label_tr": "Pencere sonu", "type": "integer"},
                    {"key": "severity", "label_tr": "Önem", "type": "string"},
                    {"key": "message_tr", "label_tr": "Açıklama", "type": "string"},
                ],
                viol_rows,
            )
        )

    # scalars — 00-index.md ortak anahtar adları.
    scalars: Dict[str, Dict] = {}
    if overall.get("cl") is not None:
        scalars["cl"] = _scalar("cl", overall["cl"], "Merkez çizgisi (CL)")
    if overall.get("ucl") is not None:
        scalars["ucl"] = _scalar("ucl", overall["ucl"], "Üst kontrol limiti (UCL)")
    if overall.get("lcl") is not None:
        scalars["lcl"] = _scalar("lcl", overall["lcl"], "Alt kontrol limiti (LCL)")
    if overall.get("sigma_within") is not None:
        scalars["sigma_within"] = _scalar(
            "sigma_within", overall["sigma_within"], "Alt grup içi standart sapma"
        )
    if overall.get("sigma_overall") is not None:
        scalars["sigma_overall"] = _scalar(
            "sigma_overall", overall["sigma_overall"], "Genel standart sapma"
        )
    if overall.get("subgroup_size") is not None:
        scalars["subgroup_size"] = _scalar(
            "subgroup_size", overall["subgroup_size"], "Alt grup boyutu (n)", "%d"
        )
    scalars["n_subgroups"] = _scalar(
        "n_subgroups", overall.get("n_subgroups", len(points_rows)), "Alt grup sayısı (m)", "%d"
    )
    scalars["n_violations"] = _scalar(
        "n_violations", len(violations), "Toplam kural ihlali sayısı", "%d"
    )
    scalars["n_critical"] = _scalar(
        "n_critical",
        sum(1 for v in violations if v["severity"] == "critical"),
        "Kritik ihlal sayısı",
        "%d",
    )
    if overall.get("aux_cl") is not None:
        scalars["aux_cl"] = _scalar("aux_cl", overall["aux_cl"], "Yardımcı kart CL (MR/R/S)")
        scalars["aux_ucl"] = _scalar("aux_ucl", overall["aux_ucl"], "Yardımcı kart UCL (MR/R/S)")
        scalars["aux_lcl"] = _scalar("aux_lcl", overall["aux_lcl"], "Yardımcı kart LCL (MR/R/S)")

    graph_spec = {
        "chart_type": chart_type,
        "stages": stages_payload,
        "overall": overall,
        "violations": violations,
    }

    return {
        "scalars": scalars,
        "tables": tables,
        "graphs": [_graph(f"{chart_type.lower()}_chart", "control_chart", graph_spec)],
        "warnings": warnings,
        "chart_type": chart_type,
        "chart": {
            "chart_type": chart_type,
            "stages": stages_payload,
            "overall": overall,
        },
        "violations": violations,
    }


# --------------------------------------------------------------- #
# 3.1 I-MR Kartı (n = 1) — control-charts.md §3.1
# --------------------------------------------------------------- #


def imr_chart(values, stage=None, rules=None, **kw) -> Dict:
    """I-MR (Bireyseller ve Hareketli Aralık) kontrol kartı.

    Formüller (control-charts.md §3.1):

    - I kartı:  CL = X̄,  UCL = X̄ + 2.66·MR̄,  LCL = X̄ - 2.66·MR̄
      (2.66 = 3/d2(2) doküman değeri; d2(2)=1.128)
    - MR kartı: CL = MR̄, UCL = D4(2)·MR̄ = 3.267·MR̄, LCL = D3(2)·MR̄ = 0
    - σ_within = MR̄ / d2(2) = MR̄ / 1.128
    - MR = |xᵢ - xᵢ₋₁|, i = 2..m

    ZORUNLU birlikte yorumlama kuralı (control-charts.md §3.1):
    MR kartı kontrol limitlerini ihlal ediyorsa I kartı limitleri
    GEÇERSİZDİR → ``i_chart_valid = False`` + uyarı.

    Parameters
    ----------
    values:
        Zaman sıralı bireysel gözlemler (n=1).
    stage:
        Gözlem bazlı aşama etiketleri. Her aşama için ayrı CL/limitler;
    rules:
        Aktif Nelson kural numaraları (varsayılan 1-8).

    Returns
    -------
    dict
        AnalysisResult uyumlu sözlük + ``chart`` (doküman yapısı) +
        ``i_chart_valid`` bayrağı ``chart`` içinde.
    """

    arr = _as_float_1d(values)
    m = arr.shape[0]
    labels = _validate_stage(stage, m)
    warnings: List[str] = []

    # Kenar durum: tek gözlem — limitler hesaplanamaz (control-charts.md §5).
    if m == 1:
        warnings.append(
            "En az 2 alt grup gerekli (limitler için 20-25 önerilir). "
            "Tek gözlemle kontrol limitleri hesaplanamaz."
        )
        overall = {
            "cl": float(arr[0]),
            "ucl": None,
            "lcl": None,
            "sigma_within": 0.0,
            "sigma_overall": 0.0,
            "subgroup_size": 1,
            "n_subgroups": 1,
        }
        stages_payload = [{
            "stage_id": str(labels[0]),
            "start_index": 0,
            "end_index": 0,
            "cl": float(arr[0]),
            "ucl": None,
            "lcl": None,
            "sigma_within": 0.0,
            "subgroup_size": 1,
            "subgroup_sizes": [1],
            "limits": [
                {
                    "index": 0,
                    "value": float(arr[0]),
                    "ucl": None,
                    "lcl": None,
                    "cl": float(arr[0]),
                    "violations": [],
                }
            ],
        }]
        result = _build_result(
            "IMR", stages_payload, overall, warnings,
            [{"index": 0, "stage": str(labels[0]), "value": float(arr[0]),
              "cl": float(arr[0]), "ucl": None, "lcl": None, "violations": ""}],
            [],
        )
        result["chart"]["i_chart_valid"] = True
        result["chart"]["mr_violations"] = []
        return result

    # Aşama bloklarına göre hesapla.
    stages_payload: List[Dict] = []
    all_i_viol: List[Dict] = []
    all_mr_viol: List[Dict] = []
    i_points = np.empty(m)
    i_cl = np.empty(m)
    i_ucl = np.empty(m)
    i_lcl = np.empty(m)
    mr_points = np.empty(m)
    mr_cl = np.empty(m)
    mr_ucl = np.empty(m)
    mr_lcl = np.empty(m)

    for stage_id, s, e in _stage_blocks(labels):
        block = arr[s : e + 1]
        mb = block.shape[0]
        mean_b = float(np.mean(block))
        mr_b = np.abs(np.diff(block)) if mb > 1 else np.array([])
        mr_bar_b = float(np.mean(mr_b)) if mr_b.shape[0] > 0 else 0.0
        sigma_w = mr_bar_b / C.IMR_D2  # d2(2) = 1.128

        if mr_bar_b == 0.0:
            # Sabit veri (σ=0) — control-charts.md §5.
            ucl_i = lcl_i = mean_b
            warnings.append(
                "Aşama " + stage_id + ": Süreç varyansı sıfır — kontrol kartı "
                "anlamsız, ölçüm sistemini doğrulayın."
            )
        else:
            ucl_i = mean_b + C.IMR_E2 * mr_bar_b
            lcl_i = mean_b - C.IMR_E2 * mr_bar_b

        # I kartı noktaları (aşama içinde MR noktaları aşama sınırını aşmaz).
        for k in range(mb):
            gi = s + k
            i_points[gi] = block[k]
            i_cl[gi] = mean_b
            i_ucl[gi] = ucl_i
            i_lcl[gi] = lcl_i
        # MR noktaları: aşama içi farklar; aşamanın ilk noktası MR'sız (NaN yerine
        # kart dışı işaretlenir — tabloda null).
        mr_cl[s : e + 1] = mr_bar_b
        mr_ucl[s : e + 1] = C.IMR_D4 * mr_bar_b
        mr_lcl[s : e + 1] = C.IMR_D3 * mr_bar_b
        mr_points[s] = np.nan  # ilk noktanın MR'ı yok
        for k in range(1, mb):
            mr_points[s + k] = mr_b[k - 1]

        # Kural değerlendirmesi (aşama bazlı — pencere aşama sınırını geçemez).
        stage_slice = slice(s, e + 1)
        stage_labels_slice = labels[stage_slice]
        if mr_bar_b == 0.0:
            i_viol: List[Dict] = []  # sabit veri → ihlal yok (doküman kuralı)
            mr_viol: List[Dict] = []
        else:
            rr_i = check_nelson_rules(
                block, mean_b, sigma_w, ucl=ucl_i, lcl=lcl_i,
                chart_type="IMR_I", rules=rules, stages=stage_labels_slice,
            )
            i_viol = rr_i["violations"]
            # MR kartı: yalnızca Kural 1 (run-rules.md §3 matris).
            # sigma = (UCL - CL)/3 = MR̄·(D4(2)-1)/3 (sadece limit türetme için).
            mr_sigma = mr_bar_b * (C.IMR_D4 - 1.0) / 3.0
            rr_mr = check_nelson_rules(
                mr_b, mr_bar_b, mr_sigma,
                ucl=C.IMR_D4 * mr_bar_b, lcl=C.IMR_D3 * mr_bar_b,
                chart_type="IMR_MR", rules=[1],
            )
            # MR ihlal indekslerini global'e taşı (aşama içi indeks + s + 1).
            mr_viol = []
            for v in rr_mr["violations"]:
                v_g = dict(v)
                v_g["index"] = s + 1 + v["index"]
                v_g["window_start"] = s + 1 + v["window_start"]
                v_g["window_end"] = s + 1 + v["window_end"]
                mr_viol.append(v_g)
        for v in i_viol:
            v_g = dict(v)
            v_g["index"] += s
            v_g["window_start"] += s
            v_g["window_end"] += s
            all_i_viol.append(v_g)
        all_mr_viol.extend(mr_viol)

        limits_rows = []
        for k in range(mb):
            gi = s + k
            pt_viol = [v for v in i_viol if v["index"] == k]
            limits_rows.append({
                "index": gi,
                "value": float(block[k]),
                "cl": mean_b,
                "ucl": ucl_i,
                "lcl": lcl_i,
                "violations": pt_viol,
            })

        stages_payload.append({
            "stage_id": stage_id,
            "start_index": s,
            "end_index": e,
            "cl": mean_b,
            "ucl": ucl_i,
            "lcl": lcl_i,
            "sigma_within": sigma_w,
            "subgroup_size": 1,
            "subgroup_sizes": [1] * mb,
            "limits": limits_rows,
        })

    # I-MR birlikte yorumlama kuralı (control-charts.md §3.1 — ZORUNLU).
    i_chart_valid = len(all_mr_viol) == 0
    if not i_chart_valid:
        mr_rules = sorted({v["rule"] for v in all_mr_viol})
        mr_idx = sorted({v["index"] for v in all_mr_viol})
        warnings.append(
            "MR kartı KARARSIZ (ihlaller: kurallar "
            f"{mr_rules}, noktalar {[i + 1 for i in mr_idx]}). "
            "I kartı limitleri ANLAMSIZDIR — önce MR kartındaki özel nedenler "
            "giderilmeli, sonra I kartı yeniden hesaplanmalı."
        )

    # MR kartı sigma: 3σ bandı (UCL-CL)/3.
    # Overall: tüm veri tek aşama gibi.
    mr_all = np.abs(np.diff(arr))
    mr_bar_all = float(np.mean(mr_all))
    overall = {
        "cl": float(np.mean(arr)),
        "ucl": float(np.mean(arr) + C.IMR_E2 * mr_bar_all),
        "lcl": float(np.mean(arr) - C.IMR_E2 * mr_bar_all),
        "sigma_within": mr_bar_all / C.IMR_D2,
        "sigma_overall": float(np.std(arr, ddof=1)),
        "subgroup_size": 1,
        "n_subgroups": m,
        "aux_cl": mr_bar_all,
        "aux_ucl": C.IMR_D4 * mr_bar_all,
        "aux_lcl": C.IMR_D3 * mr_bar_all,
    }
    if mr_bar_all == 0.0:
        overall["ucl"] = overall["lcl"] = float(np.mean(arr))
        overall["aux_ucl"] = 0.0

    # Tablo satırları.
    i_rows = []
    for i in range(m):
        i_rows.append({
            "index": i,
            "stage": str(labels[i]),
            "value": float(i_points[i]),
            "cl": float(i_cl[i]),
            "ucl": float(i_ucl[i]) if np.isfinite(i_ucl[i]) else None,
            "lcl": float(i_lcl[i]) if np.isfinite(i_lcl[i]) else None,
            "violations": ", ".join(
                f"K{v['rule']}" for v in all_i_viol if v["index"] == i
            ),
        })
    mr_rows = []
    for i in range(m):
        mr_rows.append({
            "index": i,
            "stage": str(labels[i]),
            "value": None if np.isnan(mr_points[i]) else float(mr_points[i]),
            "cl": float(mr_cl[i]),
            "ucl": float(mr_ucl[i]),
            "lcl": float(mr_lcl[i]),
            "violations": ", ".join(
                f"K{v['rule']}" for v in all_mr_viol if v["index"] == i
            ),
        })

    result = _build_result(
        "IMR", stages_payload, overall, warnings, i_rows,
        all_i_viol + [
            _retag(v, "IMR_MR") for v in all_mr_viol
        ],
        aux_rows=mr_rows,
        aux_table_id="mr_points",
        aux_title_tr="MR (hareketli aralık) kart noktaları",
    )
    result["chart"]["i_chart_valid"] = i_chart_valid
    result["chart"]["mr_violations"] = all_mr_viol
    result["chart"]["i_violations"] = all_i_viol
    result["i_chart_valid"] = i_chart_valid
    return result


def _retag(v: Dict, chart_type: str) -> Dict:
    """İhlal kaydına kart tipi etiketi ekler (kopya üzerinde)."""
    out = dict(v)
    out["chart_type"] = chart_type
    return out

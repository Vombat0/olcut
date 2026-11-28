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

from ..pipeline import attach_checks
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


def _is_subgroup_rows(data) -> bool:
    """Girdi alt grup satırları mı (listelerin listesi / 2B dizi)?"""

    if isinstance(data, np.ndarray):
        return data.ndim == 2
    return (
        isinstance(data, (list, tuple))
        and len(data) > 0
        and all(isinstance(r, (list, tuple, np.ndarray)) for r in data)
    )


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
    if _is_subgroup_rows(data):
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


def _with_spc_checks(
    result: Dict,
    analysis_id: str,
    values: np.ndarray,
    context: Optional[Dict] = None,
) -> Dict:
    """Kart sonucuna varsayım kontrollerini ve Güven Kartını ekler.

    ``CHECKS_BY_ANALYSIS[analysis_id]`` setindeki kontroller (process_stability,
    subgroup_size, sample_size, missing_data, constant_column) çalıştırılır;
    Nelson ihlalleri kartın kendi limitleriyle ``process_stability`` kontrolüne
    kanıt olarak geçirilir (``chart_points`` tablosundaki çizilen noktalar).
    Hesaplama mantığı değişmez; yalnızca ``checks`` + ``report_card`` eklenir.
    """

    return attach_checks(result, analysis_id, values, context=context)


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
        return _with_spc_checks(
            result, "imr_chart", arr,
            {"subgroup_size": 1, "n_subgroups": 1},
        )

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
            if mr_b.shape[0] == 0:
                mr_viol = []  # tek noktalı aşama → MR noktası yok
            else:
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
    return _with_spc_checks(result, "imr_chart", arr, {"subgroup_size": 1})


def _retag(v: Dict, chart_type: str) -> Dict:
    """İhlal kaydına kart tipi etiketi ekler (kopya üzerinde)."""
    out = dict(v)
    out["chart_type"] = chart_type
    return out


# --------------------------------------------------------------- #
# 3.2 / 3.3 X̄-R ve X̄-S Kartları — control-charts.md §3.2, §3.3
# --------------------------------------------------------------- #


def _xbar_chart_impl(
    data,
    subgroup_size: Optional[int],
    stage: Optional[Sequence],
    rules: Optional[Sequence[int]],
    kind: str,
) -> Dict:
    """X̄-R / X̄-S ortak uygulaması (control-charts.md §3.2-§3.3).

    kind="R": R̄, A2/D3/D4, σ_within = R̄/d2.
    kind="S": S̄, A3/B3/B4, σ_within = S̄/c4.
    Değişken alt group boyutunda her alt grup kendi nᵢ sabitini kullanır;
    σ_within = mean(Rᵢ/d2(nᵢ)) veya mean(Sᵢ/c4(nᵢ)) (Montgomery Ch. 6).
    """

    subgroups, warnings = _parse_subgroups(data, subgroup_size)
    if not subgroups:
        raise ValueError(
            "Geçerli alt grup kalmadı — X̄-R/X̄-S için en az bir n>=2 alt grup gerekir."
        )
    m = len(subgroups)
    labels = _validate_stage(stage, m)

    # Alt grup istatistikleri.
    n_arr = np.array([sg.shape[0] for sg in subgroups], dtype=int)
    xbar = np.array([float(np.mean(sg)) for sg in subgroups])
    if kind == "R":
        aux_vals = np.array([float(np.max(sg) - np.min(sg)) for sg in subgroups])
    else:
        aux_vals = np.array([float(np.std(sg, ddof=1)) for sg in subgroups])

    # n > 25 → n=25 sabitleri + uyarı (control-charts.md §5, V1 kuralı).
    for j, nj in enumerate(n_arr):
        if nj > C.MAX_N:
            warnings.append(
                f"Alt grup {j + 1}: n={nj} > 25 — tablo sabitleri n=25'e "
                "kestirildi (yaklaşıklama), limitler dikkatle yorumlanmalı."
            )

    # Kenar durum: tek alt grup — limitler hesaplanamaz (control-charts.md §5).
    if m == 1:
        warnings.append(
            "En az 2 alt grup gerekli (limitler için 20-25 önerilir). "
            "Tek alt grupla kontrol limitleri hesaplanamaz."
        )
        sg = subgroups[0]
        const = C.get_constants(int(n_arr[0]))
        cl_v = float(np.mean(sg))
        stages_payload = [{
            "stage_id": str(labels[0]),
            "start_index": 0,
            "end_index": 0,
            "cl": cl_v,
            "ucl": None,
            "lcl": None,
            "sigma_within": 0.0,
            "subgroup_size": int(n_arr[0]),
            "subgroup_sizes": [int(n_arr[0])],
            "limits": [{
                "index": 0,
                "subgroup_mean": cl_v,
                "subgroup_range" if kind == "R" else "subgroup_sigma":
                    float(aux_vals[0]),
                "ucl": None, "lcl": None, "cl": cl_v, "violations": [],
            }],
        }]
        overall = {
            "cl": cl_v, "ucl": None, "lcl": None, "sigma_within": 0.0,
            "sigma_overall": float(np.std(sg, ddof=1)) if n_arr[0] > 1 else 0.0,
            "subgroup_size": int(n_arr[0]),
            "subgroup_sizes": [int(n_arr[0])] if m == 1 else n_arr.tolist(),
            "n_subgroups": 1,
        }
        rows = [{"index": 0, "stage": str(labels[0]), "value": cl_v,
                 "cl": cl_v, "ucl": None, "lcl": None, "violations": ""}]
        aux_rows = [{"index": 0, "stage": str(labels[0]),
                     "value": float(aux_vals[0]), "cl": None,
                     "ucl": None, "lcl": None, "violations": ""}]
        result = _build_result(
            f"XBAR_{kind}", stages_payload, overall, warnings, rows, [],
            aux_rows=aux_rows,
            aux_table_id=f"{kind.lower()}_points",
            aux_title_tr="R kartı (aralik) noktaları" if kind == "R"
            else "S kartı (standart sapma) noktaları",
        )
        result["chart"]["aux_violations"] = []
        return _with_spc_checks(
            result, f"xbar_{kind.lower()}_chart",
            np.concatenate(subgroups),
            {"subgroup_size": subgroup_size},
        )

    chart_type = f"XBAR_{kind}"
    main_ct = f"{chart_type}_XBAR"
    aux_ct = f"{chart_type}_{kind}"

    # Aşama bazlı hesap.
    stages_payload: List[Dict] = []
    all_main_viol: List[Dict] = []
    all_aux_viol: List[Dict] = []
    main_cl = np.empty(m); main_ucl = np.empty(m); main_lcl = np.empty(m)
    aux_cl = np.empty(m); aux_ucl = np.empty(m); aux_lcl = np.empty(m)

    for stage_id, s, e in _stage_blocks(labels):
        idx = np.arange(s, e + 1)
        xb_s = xbar[idx]
        aux_s = aux_vals[idx]
        n_s = n_arr[idx]
        xbar_bar = float(np.mean(xb_s))
        aux_bar = float(np.mean(aux_s))

        # σ_within: sabit n → R̄/d2 (veya S̄/c4); değişken n → ort. Rᵢ/d2(nᵢ).
        if kind == "R":
            per_sigma = [aux_vals[j] / C.get_constants(int(n_arr[j]))["d2"] for j in idx]
        else:
            per_sigma = [aux_vals[j] / C.get_constants(int(n_arr[j]))["c4"] for j in idx]
        sigma_w = float(np.mean(per_sigma))

        zero_var = bool(np.all(aux_s == 0.0))
        if zero_var:
            warnings.append(
                f"Aşama {stage_id}: Süreç varyansı sıfır — kontrol kartı "
                "anlamsız, ölçüm sistemini doğrulayın."
            )

        limits_rows = []
        for k, j in enumerate(idx):
            const = C.get_constants(int(n_arr[j]))
            if kind == "R":
                a_k, d_lo, d_hi = const["A2"], const["D3"], const["D4"]
            else:
                a_k, d_lo, d_hi = const["A3"], const["B3"], const["B4"]
            if zero_var:
                ucl_main = lcl_main = xbar_bar
                ucl_aux = lcl_aux = aux_bar
            else:
                ucl_main = xbar_bar + a_k * aux_bar
                lcl_main = xbar_bar - a_k * aux_bar
                ucl_aux = d_hi * aux_bar
                lcl_aux = d_lo * aux_bar
            main_cl[j], main_ucl[j], main_lcl[j] = xbar_bar, ucl_main, lcl_main
            aux_cl[j], aux_ucl[j], aux_lcl[j] = aux_bar, ucl_aux, lcl_aux
            limits_rows.append({
                "index": int(j),
                "subgroup_mean": float(xbar[j]),
                "subgroup_range" if kind == "R" else "subgroup_sigma": float(aux_vals[j]),
                "subgroup_size": int(n_arr[j]),
                "ucl": float(ucl_main), "lcl": float(lcl_main), "cl": float(xbar_bar),
                "violations": [],
            })

        stage_slice = slice(s, e + 1)
        if zero_var:
            main_viol: List[Dict] = []   # doküman: sabit veri → ihlal yok
            aux_viol: List[Dict] = []
        else:
            rr_main = check_nelson_rules(
                xb_s, xbar_bar, sigma_w,
                ucl=main_ucl[stage_slice], lcl=main_lcl[stage_slice],
                chart_type=main_ct, rules=rules, stages=labels[stage_slice],
            )
            main_viol = rr_main["violations"]
            aux_sigma = float(np.mean((aux_ucl[stage_slice] - aux_cl[stage_slice]) / 3.0))
            if not np.isfinite(aux_sigma) or aux_sigma <= 0:
                aux_sigma = max(float(np.std(aux_s, ddof=1)), 1e-12)
            rr_aux = check_nelson_rules(
                aux_s, aux_bar, aux_sigma,
                ucl=aux_ucl[stage_slice], lcl=aux_lcl[stage_slice],
                chart_type=aux_ct, rules=[1],
            )
            aux_viol = rr_aux["violations"]

        for v in main_viol:
            v_g = dict(v)
            v_g["index"] += s; v_g["window_start"] += s; v_g["window_end"] += s
            all_main_viol.append(v_g)
        for v in aux_viol:
            v_g = dict(v)
            v_g["index"] += s; v_g["window_start"] += s; v_g["window_end"] += s
            all_aux_viol.append(v_g)
        for row in limits_rows:
            row["violations"] = [
                dict(v) for v in main_viol if v["index"] == row["index"] - s
            ]

        stages_payload.append({
            "stage_id": stage_id,
            "start_index": int(s),
            "end_index": int(e),
            "cl": xbar_bar,
            "ucl": float(main_ucl[s]),
            "lcl": float(main_lcl[s]),
            "sigma_within": sigma_w,
            "subgroup_size": int(n_arr[s]) if np.all(n_s == n_s[0]) else None,
            "subgroup_sizes": n_s.tolist(),
            "limits": limits_rows,
        })

    # Overall: tüm alt gruplar tek aşama gibi.
    xbar_all = float(np.mean(xbar))
    aux_bar_all = float(np.mean(aux_vals))
    const_all = C.get_constants(int(round(float(np.mean(n_arr)))))
    if np.all(n_arr == n_arr[0]):
        if kind == "R":
            sigma_w_all = aux_bar_all / const_all["d2"]
            a_all = const_all["A2"]; lo_all = const_all["D3"]; hi_all = const_all["D4"]
        else:
            sigma_w_all = aux_bar_all / const_all["c4"]
            a_all = const_all["A3"]; lo_all = const_all["B3"]; hi_all = const_all["B4"]
    else:
        if kind == "R":
            sigma_w_all = float(np.mean(aux_vals / np.array(
                [C.get_constants(int(nj))["d2"] for nj in n_arr])))
        else:
            sigma_w_all = float(np.mean(aux_vals / np.array(
                [C.get_constants(int(nj))["c4"] for nj in n_arr])))
        a_all = None; lo_all = None; hi_all = None

    pooled = np.concatenate(subgroups)
    zero_all = bool(np.all(aux_vals == 0.0))
    if zero_all:
        ucl_all = lcl_all = xbar_all
        aux_ucl_all = aux_lcl_all = aux_bar_all
    elif a_all is not None:
        ucl_all = xbar_all + a_all * aux_bar_all
        lcl_all = xbar_all - a_all * aux_bar_all
        aux_ucl_all, aux_lcl_all = hi_all * aux_bar_all, lo_all * aux_bar_all
    else:
        # Değişken n: overall limitler nokta bazlı; ortalamasını raporla.
        ucl_all = float(np.mean(main_ucl))
        lcl_all = float(np.mean(main_lcl))
        aux_ucl_all = float(np.mean(aux_ucl))
        aux_lcl_all = float(np.mean(aux_lcl))

    overall = {
        "cl": xbar_all,
        "ucl": float(ucl_all),
        "lcl": float(lcl_all),
        "sigma_within": sigma_w_all,
        "sigma_overall": float(np.std(pooled, ddof=1)),
        "subgroup_size": int(n_arr[0]) if np.all(n_arr == n_arr[0]) else None,
        "subgroup_sizes": n_arr.tolist(),
        "n_subgroups": m,
        "aux_cl": aux_bar_all,
        "aux_ucl": float(aux_ucl_all),
        "aux_lcl": float(aux_lcl_all),
    }

    main_rows = []
    for j in range(m):
        main_rows.append({
            "index": j, "stage": str(labels[j]), "value": float(xbar[j]),
            "cl": float(main_cl[j]), "ucl": float(main_ucl[j]),
            "lcl": float(main_lcl[j]),
            "violations": ", ".join(
                f"K{v['rule']}" for v in all_main_viol if v["index"] == j),
        })
    aux_rows = []
    for j in range(m):
        aux_rows.append({
            "index": j, "stage": str(labels[j]), "value": float(aux_vals[j]),
            "cl": float(aux_cl[j]), "ucl": float(aux_ucl[j]),
            "lcl": float(aux_lcl[j]),
            "violations": ", ".join(
                f"K{v['rule']}" for v in all_aux_viol if v["index"] == j),
        })

    result = _build_result(
        chart_type, stages_payload, overall, warnings, main_rows,
        all_main_viol + [_retag(v, aux_ct) for v in all_aux_viol],
        aux_rows=aux_rows,
        aux_table_id=f"{kind.lower()}_points",
        aux_title_tr="R kartı (aralık) noktaları" if kind == "R"
        else "S kartı (standart sapma) noktaları",
    )
    result["chart"]["aux_violations"] = all_aux_viol
    result["chart"]["main_violations"] = all_main_viol
    return _with_spc_checks(
        result, f"xbar_{kind.lower()}_chart",
        pooled,
        {"subgroup_size": subgroup_size},
    )


def xbar_r_chart(data, subgroup_size=None, **kw) -> Dict:
    """X̄-R (Ortalama ve Aralık) kontrol kartı — control-charts.md §3.2.

    Formüller:
    - X̄ kartı: CL = X̄̄, UCL/LCL = X̄̄ ± A2(nᵢ)·R̄
    - R kartı: CL = R̄, UCL = D4(nᵢ)·R̄, LCL = D3(nᵢ)·R̄
    - σ_within = R̄ / d2(nᵢ)

    Parameters
    ----------
    data:
        Düz gözlem dizisi (+ ``subgroup_size``) veya alt grup listesi
        (listelerin listesi / 2B dizi; değişken nᵢ desteklenir).
    subgroup_size:
        Düz dizi verildiğinde alt grup boyutu (2..25, >25 → n=25 sabitleri).
    stage:
        Alt grup bazlı aşama etiketleri (kw ile). Her aşama için ayrı limitler.
    rules:
        Aktif Nelson kuralları (kw ile; varsayılan 1-8, R kartında sadece 1).

    Returns
    -------
    dict
        AnalysisResult uyumlu sözlük + ``chart`` (doküman yapısı).
    """

    return _xbar_chart_impl(
        data, subgroup_size, kw.get("stage"), kw.get("rules"), kind="R"
    )


def xbar_s_chart(data, subgroup_size=None, **kw) -> Dict:
    """X̄-S (Ortalama ve Standart Sapma) kontrol kartı — control-charts.md §3.3.

    Formüller:
    - X̄ kartı: CL = X̄̄, UCL/LCL = X̄̄ ± A3(nᵢ)·S̄
    - S kartı: CL = S̄, UCL = B4(nᵢ)·S̄, LCL = B3(nᵢ)·S̄
    - σ_within = S̄ / c4(nᵢ)
    - Sᵢ = örneklem standart sapması (nᵢ-1 paydalı)

    Parametreler ve çıktı ``xbar_r_chart`` ile aynı yapıda.
    """

    return _xbar_chart_impl(
        data, subgroup_size, kw.get("stage"), kw.get("rules"), kind="S"
    )


# --------------------------------------------------------------- #
# 4. Nitelikler (Attributes) Kontrol Kartları — control-charts.md §4
# --------------------------------------------------------------- #


def _attribute_chart_impl(
    chart_type: str,
    points: np.ndarray,
    make_limits,
    stage: Optional[Sequence],
    rules: Optional[Sequence[int]],
    warnings: List[str],
    point_spec_fields,
    limits_title_tr: str,
) -> Dict:
    """P / NP / C / U kartları için ortak uygulama.

    ``make_limits(idx)`` → (cl_skaler, sigma_dizi, ucl_dizi, lcl_dizi,
    zero_var, extra_satırlar). Değişken alt grup boyutunda (P/U) her
    noktanın kendi limiti hesaplanır (control-charts.md §4, §5).
    """

    m = points.shape[0]
    labels = _validate_stage(stage, m)

    stages_payload: List[Dict] = []
    all_viol: List[Dict] = []
    cl_arr = np.empty(m); ucl_arr = np.empty(m); lcl_arr = np.empty(m)
    sig_arr = np.empty(m)

    for stage_id, s, e in _stage_blocks(labels):
        idx = np.arange(s, e + 1)
        cl_s, sig_s, ucl_s, lcl_s, zero_var, extra_rows = make_limits(idx)
        k_len = idx.shape[0]
        cl_arr[idx] = cl_s
        sig_arr[idx] = sig_s
        ucl_arr[idx] = ucl_s
        lcl_arr[idx] = lcl_s
        if zero_var:
            warnings.append(
                f"Aşama {stage_id}: Süreç varyansı sıfır — kontrol kartı "
                "anlamsız, ölçüm sistemini doğrulayın."
            )
            viol_s: List[Dict] = []  # doküman: sabit veri → ihlal yok
        else:
            rr = check_nelson_rules(
                points[idx], float(cl_s), sig_s, ucl=ucl_s, lcl=lcl_s,
                chart_type=chart_type, rules=rules, stages=labels[idx],
            )
            viol_s = rr["violations"]
        for v in viol_s:
            v_g = dict(v)
            v_g["index"] += s; v_g["window_start"] += s; v_g["window_end"] += s
            all_viol.append(v_g)
        limits_rows = []
        for k in range(k_len):
            row = {
                "index": int(s + k),
                "value": float(points[s + k]),
                "ucl": float(ucl_s[k]),
                "lcl": float(lcl_s[k]),
                "cl": float(cl_s),
                "violations": [dict(v) for v in viol_s if v["index"] == k],
            }
            row.update(extra_rows[k] if extra_rows else {})
            limits_rows.append(row)
        stages_payload.append({
            "stage_id": stage_id,
            "start_index": int(s),
            "end_index": int(e),
            "cl": float(cl_s),
            "ucl": float(ucl_s[0]),
            "lcl": float(lcl_s[0]),
            "sigma_within": float(np.mean(sig_s)),
            "subgroup_size": None,
            "subgroup_sizes": [],
            "limits": limits_rows,
        })

    # Overall: tüm noktalar tek aşama gibi.
    cl_all, sig_all, ucl_all, lcl_all, _, _ = make_limits(np.arange(m))
    overall = {
        "cl": float(cl_all),
        "ucl": float(np.mean(ucl_all)),
        "lcl": float(np.mean(lcl_all)),
        "sigma_within": float(np.mean(sig_all)),
        "sigma_overall": float(np.std(points, ddof=1)) if m > 1 else 0.0,
        "subgroup_size": None,
        "subgroup_sizes": [],
        "n_subgroups": m,
    }

    rows = []
    for j in range(m):
        rows.append({
            "index": j, "stage": str(labels[j]), "value": float(points[j]),
            "cl": float(cl_arr[j]), "ucl": float(ucl_arr[j]),
            "lcl": float(lcl_arr[j]),
            "violations": ", ".join(
                f"K{v['rule']}" for v in all_viol if v["index"] == j),
        })

    return _build_result(chart_type, stages_payload, overall, warnings, rows, all_viol)


def _validate_counts(defectives, sample_sizes, chart: str) -> Tuple[np.ndarray, np.ndarray]:
    """P/NP girdilerini doğrular: 0 ≤ dᵢ ≤ nᵢ, nᵢ ≥ 1."""

    d = _as_float_1d(defectives, name="defectives")
    n = _as_float_1d(sample_sizes, name="sample_sizes")
    if d.shape[0] != n.shape[0]:
        raise ValueError(
            f"defectives ({d.shape[0]}) ve sample_sizes ({n.shape[0]}) "
            "uzunlukları eşit olmalıdır."
        )
    if np.any(n < 1):
        raise ValueError("sample_sizes değerleri >= 1 olmalıdır.")
    if np.any(d < 0) or np.any(d > n):
        raise ValueError(
            "Hatalı birim sayısı (defectives) 0 ile örneklem boyutu "
            "(sample_sizes) arasında olmalıdır — defectives > total bulundu."
        )
    if np.any(d != np.round(d)) or np.any(n != np.round(n)):
        raise ValueError("defectives ve sample_sizes tam sayı olmalıdır.")
    return d, n


def p_chart(defectives, sample_sizes, **kw) -> Dict:
    """P kartı (hatalı birim oranı) — control-charts.md §4.1.

    Formüller (değişken alt grup boyutu — her noktanın kendi limiti):
    - p̄ = Σnpᵢ / Σnᵢ (ağırlıklı genel oran)
    - CLᵢ = p̄
    - UCLᵢ = p̄ + 3·√[p̄(1-p̄)/nᵢ]
    - LCLᵢ = max(0, p̄ - 3·√[p̄(1-p̄)/nᵢ])

    Parameters
    ----------
    defectives:
        Alt grup başına hatalı birim sayıları.
    sample_sizes:
        Alt grup örneklem boyutları (değişken olabilir).
    stage, rules:
        kw ile: aşama etiketleri ve aktif Nelson kuralları.

    Returns
    -------
    dict
        AnalysisResult uyumlu sözlük + ``chart``.
    """

    d, n = _validate_counts(defectives, sample_sizes, "P")
    p = d / n
    warnings: List[str] = []

    def make_limits(idx: np.ndarray):
        d_s, n_s = d[idx], n[idx]
        total_d = float(np.sum(d_s)); total_n = float(np.sum(n_s))
        p_bar = total_d / total_n if total_n > 0 else 0.0
        sig = np.sqrt(p_bar * (1.0 - p_bar) / n_s)
        ucl = p_bar + 3.0 * sig
        lcl = np.maximum(0.0, p_bar - 3.0 * sig)
        zero_var = (p_bar == 0.0) or (p_bar == 1.0)
        if zero_var:
            ucl = np.full(idx.shape[0], p_bar)
            lcl = np.full(idx.shape[0], p_bar)
        extra = [
            {"subgroup_defects": float(d_s[k]), "subgroup_size": float(n_s[k])}
            for k in range(idx.shape[0])
        ]
        return p_bar, sig, ucl, lcl, zero_var, extra

    result = _attribute_chart_impl(
        "P", p, make_limits, kw.get("stage"), kw.get("rules"),
        warnings, None, "P kartı noktaları",
    )
    result["chart"]["p_bar"] = float(np.sum(d) / np.sum(n))
    return _with_spc_checks(
        result, "p_chart", p,
        {"subgroup_sizes": n.tolist(), "n_subgroups": int(n.shape[0])},
    )


def np_chart(defectives, sample_sizes, **kw) -> Dict:
    """NP kartı (hatalı birim sayısı) — control-charts.md §4.2.

    Formüller (sabit n):
    - p̄ = Σnpᵢ / (m·n), CL = n·p̄
    - UCL = n·p̄ + 3·√[n·p̄(1-p̄)], LCL = max(0, n·p̄ - 3·√[n·p̄(1-p̄)])

    Değişken n verilirse uyarı ile nokta bazlı limitler hesaplanır
    (data-requirements.md §6: "NP kartı için sabit n bekleniyor — P kartı
    önerilir"). n·p̄ < 5 ise normal yaklaştırma uyarısı verilir.
    """

    d, n = _validate_counts(defectives, sample_sizes, "NP")
    warnings: List[str] = []
    if np.any(n != n[0]):
        warnings.append(
            "NP kartı için sabit n bekleniyor, değişken n tespit edildi — "
            "P kartı önerilir. Limitler nokta bazlı hesaplandı."
        )
    total_n = float(np.sum(n))
    p_bar = float(np.sum(d) / total_n) if total_n > 0 else 0.0
    if n[0] * p_bar < 5:
        warnings.append(
            f"n·p̄ = {n[0] * p_bar:.2f} < 5 — normal yaklaştırma zayıf; "
            "exact binomial limitler V2'de planlanıyor (control-charts.md §4.2)."
        )

    def make_limits(idx: np.ndarray):
        d_s, n_s = d[idx], n[idx]
        p_bar_s = float(np.sum(d_s) / np.sum(n_s))
        # Sabit n için CL = n·p̄ (doküman formülü). Değişken n'de limitler
        # nokta bazlı; kuralların merkez çizgisi n̄·p̄ ile yaklaşılır.
        cl = float(np.mean(n_s) * p_bar_s)
        sig = np.sqrt(n_s * p_bar_s * (1.0 - p_bar_s))
        ucl = n_s * p_bar_s + 3.0 * sig
        lcl = np.maximum(0.0, n_s * p_bar_s - 3.0 * sig)
        zero_var = (p_bar_s == 0.0) or (p_bar_s == 1.0)
        if zero_var:
            ucl = np.full(idx.shape[0], cl)
            lcl = np.full(idx.shape[0], cl)
        extra = [
            {"subgroup_defects": float(d_s[k]), "subgroup_size": float(n_s[k])}
            for k in range(idx.shape[0])
        ]
        return cl, sig, ucl, lcl, zero_var, extra

    result = _attribute_chart_impl(
        "NP", d, make_limits, kw.get("stage"), kw.get("rules"),
        warnings, None, "NP kartı noktaları",
    )
    result["chart"]["p_bar"] = p_bar
    return _with_spc_checks(
        result, "np_chart", d,
        {"subgroup_sizes": n.tolist(), "n_subgroups": int(n.shape[0])},
    )


def c_chart(defects, **kw) -> Dict:
    """C kartı (kusur sayısı, sabit fırsat alanı) — control-charts.md §4.3.

    Formüller:
    - CL = c̄ = Σcᵢ/m
    - UCL = c̄ + 3·√c̄, LCL = max(0, c̄ - 3·√c̄)

    c̄ < 5 ise normal yaklaştırma uyarısı verilir.
    """

    c = _as_float_1d(defects, name="defects")
    if np.any(c < 0) or np.any(c != np.round(c)):
        raise ValueError("defects değerleri negatif olmayan tam sayı olmalıdır.")
    warnings: List[str] = []
    c_bar_all = float(np.mean(c))
    if 0 < c_bar_all < 5:
        warnings.append(
            f"c̄ = {c_bar_all:.2f} < 5 — normal yaklaştırma zayıf; Poisson "
            "exact limitler V2'de planlanıyor (control-charts.md §4.3)."
        )

    def make_limits(idx: np.ndarray):
        c_s = c[idx]
        c_bar = float(np.mean(c_s))
        sig = np.sqrt(c_bar)
        ucl = np.full(idx.shape[0], c_bar + 3.0 * sig)
        lcl = np.full(idx.shape[0], max(0.0, c_bar - 3.0 * sig))
        zero_var = c_bar == 0.0
        if zero_var:
            ucl = np.full(idx.shape[0], c_bar)
            lcl = np.full(idx.shape[0], c_bar)
        extra = [{"subgroup_defects": float(c_s[k])} for k in range(idx.shape[0])]
        return c_bar, np.full(idx.shape[0], sig), ucl, lcl, zero_var, extra

    result = _attribute_chart_impl(
        "C", c, make_limits, kw.get("stage"), kw.get("rules"),
        warnings, None, "C kartı noktaları",
    )
    result["chart"]["c_bar"] = c_bar_all
    return _with_spc_checks(result, "c_chart", c)


def u_chart(defects, areas, **kw) -> Dict:
    """U kartı (birim başına kusur sayısı, değişken fırsat alanı) — §4.4.

    Formüller (her noktanın kendi limiti):
    - uᵢ = cᵢ/aᵢ, ū = Σcᵢ/Σaᵢ
    - CLᵢ = ū, UCLᵢ = ū + 3·√(ū/aᵢ), LCLᵢ = max(0, ū - 3·√(ū/aᵢ))
    """

    c = _as_float_1d(defects, name="defects")
    a = _as_float_1d(areas, name="areas")
    if c.shape[0] != a.shape[0]:
        raise ValueError(
            f"defects ({c.shape[0]}) ve areas ({a.shape[0]}) uzunlukları "
            "eşit olmalıdır."
        )
    if np.any(c < 0) or np.any(c != np.round(c)):
        raise ValueError("defects değerleri negatif olmayan tam sayı olmalıdır.")
    if np.any(a <= 0):
        raise ValueError("areas (fırsat alanı) değerleri > 0 olmalıdır.")
    u = c / a
    warnings: List[str] = []

    def make_limits(idx: np.ndarray):
        c_s, a_s = c[idx], a[idx]
        total_c = float(np.sum(c_s)); total_a = float(np.sum(a_s))
        u_bar = total_c / total_a if total_a > 0 else 0.0
        sig = np.sqrt(u_bar / a_s)
        ucl = u_bar + 3.0 * sig
        lcl = np.maximum(0.0, u_bar - 3.0 * sig)
        zero_var = u_bar == 0.0
        if zero_var:
            ucl = np.full(idx.shape[0], u_bar)
            lcl = np.full(idx.shape[0], u_bar)
        extra = [
            {"subgroup_defects": float(c_s[k]), "area_of_opportunity": float(a_s[k])}
            for k in range(idx.shape[0])
        ]
        return u_bar, sig, ucl, lcl, zero_var, extra

    result = _attribute_chart_impl(
        "U", u, make_limits, kw.get("stage"), kw.get("rules"),
        warnings, None, "U kartı noktaları",
    )
    result["chart"]["u_bar"] = float(np.sum(c) / np.sum(a))
    return _with_spc_checks(result, "u_chart", u)

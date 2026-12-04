"""Ölçüt — Grafik adaptörü: motor grafiği → UI spec (sözleşme v1 §2).

Motor (``analyses.spc``) kontrol kartlarını doküman yapısıyla üretir:
``spec.stages[].limits[]`` satırları + ``spec.overall``. UI ise düz bir
``control_chart`` spec'i bekler: ``series``, ``x_labels``, ``center``,
``ucl``, ``lcl``, ``sigma``, ``violations[{index, rule, label_tr}]``.

``to_ui_graph`` ``control_chart``, ``histogram``, ``qq_plot``, ``trend``
tiplerini dönüştürür; diğer tipler (pareto, scatter, ...) olduğu gibi geçer.
Eksik alan çökme nedeni değildir: ``None`` bırakılır.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

__all__ = ["to_ui_graph"]

TITLE_BY_ID = {
    "control_chart": "Kontrol Kartı",
    "i_chart": "Bireysel Değerler (I) Kartı",
    "mr_chart": "Hareketli Aralık (MR) Kartı",
    "xbar_chart": "X̄ (Ortalama) Kartı",
    "r_chart": "R (Açıklık) Kartı",
    "xbar_s_chart": "X̄-S Kontrol Kartı",
    "p_chart": "P (Hatalı Birim Oranı) Kartı",
    "np_chart": "NP (Hatalı Birim Sayısı) Kartı",
    "c_chart": "C (Hata Sayısı) Kartı",
    "u_chart": "U (Birim Başına Hata) Kartı",
    "histogram": "Dağılım Histogramı",
    "qq_plot": "Normal Olasılık Grafiği",
    "residual_fitted": "Artık vs Uygun Değer",
    "residual_order": "Artıkların Sıra Diyagramı",
    "trend": "Zaman Trendi",
    "pareto": "Pareto Grafiği",
    "gage_components": "Gage Bileşenleri",
    "gage_interaction": "Operatör × Parça Etkileşimi",
    "gage_operator_xbar": "Operatör Başına Ortalama (X̄)",
    "gage_operator_r": "Operatör Başına Açıklık (R)",
}


def _limit_rows(spec: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Limit satırlarını düzleştirir: üst düzey ``limits`` veya ``stages[].limits``."""

    rows = spec.get("limits")
    if isinstance(rows, list) and rows:
        return [r for r in rows if isinstance(r, dict)]
    rows = []
    for stage in spec.get("stages") or []:
        if isinstance(stage, dict):
            rows.extend(r for r in (stage.get("limits") or []) if isinstance(r, dict))
    return rows


def _flatten_violations(limit_rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Tüm limit satırlarındaki ihlalleri ``{index, rule, label_tr}`` yapar."""

    out: List[Dict[str, Any]] = []
    for row in limit_rows:
        for v in row.get("violations") or []:
            if not isinstance(v, dict):
                continue
            out.append({
                "index": v.get("index", row.get("index")),
                "rule": v.get("rule"),
                "label_tr": (
                    v.get("label_tr")
                    or v.get("message_tr")
                    or f"Kural {v.get('rule')} ihlali"
                ),
            })
    return out


def _varies(values: List[Any]) -> bool:
    """Değer listesi gerçekten değişiyor mu (None güvenli)?"""
    return any(v != values[0] for v in values[1:]) if values else False


def _control_chart_ui_spec(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Motor control_chart spec'ini UI düz spec'ine çevirir (çökmez)."""

    limit_rows = _limit_rows(spec)
    series = spec.get("values")
    if series is None:
        series = spec.get("series")
    if series is None and limit_rows:
        series = [r.get("value") for r in limit_rows]

    first = limit_rows[0] if limit_rows else {}
    overall = spec.get("overall") if isinstance(spec.get("overall"), dict) else {}
    stages = spec.get("stages") or []
    stage0 = stages[0] if stages and isinstance(stages[0], dict) else {}

    sigma = first.get("sigma_within")
    if sigma is None:
        sigma = overall.get("sigma_within", stage0.get("sigma_within"))

    n = len(series) if isinstance(series, (list, tuple)) else 0
    ui: Dict[str, Any] = {
        "series": list(series) if isinstance(series, (list, tuple)) else series,
        "x_labels": [str(i) for i in range(1, n + 1)],
        "center": first.get("cl", overall.get("cl")),
        "ucl": first.get("ucl", overall.get("ucl")),
        "lcl": first.get("lcl", overall.get("lcl")),
        "sigma": sigma,
        "violations": _flatten_violations(limit_rows),
    }
    # Değişken alt grup boyutlu kartlar (P/U; değişken n'de NP/X̄): her noktanın
    # kendi kontrol limiti vardır. Sabit ucl/lcl skalerleri sözleşmede korunur;
    # nokta bazlı limitler EK alan olarak taşınır (sözleşmeye ekleme, kırma değil).
    ucl_series = [r.get("ucl") for r in limit_rows]
    lcl_series = [r.get("lcl") for r in limit_rows]
    if _varies(ucl_series) or _varies(lcl_series):
        ui["ucl_series"] = ucl_series
        ui["lcl_series"] = lcl_series
        ui["cl_series"] = [r.get("cl") for r in limit_rows]
    for extra in ("spec_limits", "zones"):
        if spec.get(extra) is not None:
            ui[extra] = spec[extra]
    return ui


def to_ui_graph(motor_graph: dict) -> dict:
    """Motor grafiği UI spec'ine çevirir. Bilinmeyen tip -> olduğu gibi döner."""

    if not isinstance(motor_graph, dict):
        return motor_graph
    graph_type = motor_graph.get("type")
    spec = motor_graph.get("spec")
    if not isinstance(spec, dict):
        return dict(motor_graph)

    # title_tr: motor'dan gelirse kullan, yoksa id'den üret
    title_tr = motor_graph.get("title_tr") or TITLE_BY_ID.get(motor_graph.get("id")) or TITLE_BY_ID.get(graph_type)

    if graph_type == "control_chart":
        ui_spec = _control_chart_ui_spec(spec)
    elif graph_type == "histogram":
        # bins: motor {start, end, count} -> UI {x0, x1, count}
        ui_spec = dict(spec)
        raw_bins = ui_spec.get("bins") or []
        ui_spec["bins"] = [
            {
                "x0": b.get("x0", b.get("start")),
                "x1": b.get("x1", b.get("end")),
                "count": b.get("count", 0),
            }
            for b in raw_bins
            if isinstance(b, dict)
        ]
        # normal_curve: None ise alanı kaldır (undefined olsun, null değil).
        nc = ui_spec.get("normal_curve")
        if nc is None:
            ui_spec.pop("normal_curve", None)
        elif not isinstance(nc, list):
            ui_spec["normal_curve"] = None

        # spec_lines'i spec_limits'e çevir (usl, lsl, target, mean korunsun)
        if "spec_lines" in ui_spec:
            sl = ui_spec.pop("spec_lines")
            if isinstance(sl, dict):
                ui_spec["spec_limits"] = sl
    elif graph_type == "qq_plot":
        # Q-Q plot: points[{theoretical, observed}] -> {theoretical: [], sample: []}
        points = spec.get("points") or []
        theoretical = [p.get("theoretical") for p in points if p.get("theoretical") is not None]
        sample = [p.get("observed") for p in points if p.get("observed") is not None]
        ui_spec = {"theoretical": theoretical, "sample": sample}
    elif graph_type == "trend":
        # Trend: points[{index, value, violation_rules}] + center_line + trend_line -> UI format
        points = spec.get("points") or []
        ui_spec = {
            "points": [{"x": p.get("index", i), "y": p.get("value")} for i, p in enumerate(points)],
            "center_line": spec.get("center_line"),
            "trend_line": spec.get("trend_line"),
        }
    elif graph_type == "group_boxplots":
        # Boxplot: groups dizisindeki group -> name çevirisi
        groups = spec.get("groups") or []
        renamed = []
        for g in groups:
            gg = dict(g)
            gg["name"] = gg.pop("group", gg.get("name"))
            renamed.append(gg)
        ui_spec = {"groups": renamed}
    else:
        return dict(motor_graph)

    ui = {k: v for k, v in motor_graph.items() if k != "spec"}
    ui["spec"] = ui_spec
    if title_tr:
        ui["title_tr"] = title_tr
    return ui

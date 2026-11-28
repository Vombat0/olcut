"""Ölçüt — Grafik adaptörü: motor grafiği → UI spec (sözleşme v1 §2).

Motor (``analyses.spc``) kontrol kartlarını doküman yapısıyla üretir:
``spec.stages[].limits[]`` satırları + ``spec.overall``. UI ise düz bir
``control_chart`` spec'i bekler: ``series``, ``x_labels``, ``center``,
``ucl``, ``lcl``, ``sigma``, ``violations[{index, rule, label_tr}]``.

``to_ui_graph`` yalnızca ``control_chart`` ve ``histogram`` tiplerini
dönüştürür; diğer tipler (pareto, scatter, qq_plot, trend, ...) olduğu gibi
geçer. Eksik alan çökme nedeni değildir: ``None`` bırakılır.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

__all__ = ["to_ui_graph"]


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
    for extra in ("spec_limits", "zones"):
        if spec.get(extra) is not None:
            ui[extra] = spec[extra]
    return ui


def to_ui_graph(motor_graph: dict) -> dict:
    """Motor grafiğini UI spec'ine çevirir. Bilinmeyen tip -> olduğu gibi döner."""

    if not isinstance(motor_graph, dict):
        return motor_graph
    graph_type = motor_graph.get("type")
    spec = motor_graph.get("spec")
    if not isinstance(spec, dict):
        return dict(motor_graph)

    if graph_type == "control_chart":
        ui_spec = _control_chart_ui_spec(spec)
    elif graph_type == "histogram":
        # bins korunur; spec_limits varsa geçirilir (yoksa çağıran enjekte eder).
        ui_spec = dict(spec)
    else:
        return dict(motor_graph)

    ui = {k: v for k, v in motor_graph.items() if k != "spec"}
    ui["spec"] = ui_spec
    return ui

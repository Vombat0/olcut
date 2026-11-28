"""Ölçüt — Kalite Panosu (tek ekran, 6 bileşen).

Karar mantığı (quality-dashboard.md §3.6.1 — EN KRİTİK BİLEŞEN):
1. Nelson/WE kritik ihlal var mı? → ``process_stable``
2. Hayır → ``decision = UNSTABLE``; yeterlilik HESAPLANMAZ
   ("kararsız süreçte Cpk hesaplayıp 'yetersiz' demek SPC kurallarına
   aykırıdır" — 00-index.md §"5. Geliştiricinin En Çok Hata Yapacağı").
3. Evet → Cpk ≥ hedef mi? → ``process_capable``
4. Karar: ``STABLE_CAPABLE`` / ``STABLE_NOT_CAPABLE``

Not: ``process_stable`` tanımı run-rules.md §6'dan gelir: critical ihlal
YOKSA true (warning seviyesi sinyaller kararsızlık sayılmaz).

Minitab "Sixpack" adı KULLANILMAZ (quality-dashboard.md öncülü).
"""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
from scipy import stats as sps

from .control_charts import (
    imr_chart,
    xbar_r_chart,
    xbar_s_chart,
    _as_float_1d,
    _is_subgroup_rows,
)
from .capability import capability_analysis, CPK_TARGETS
from .run_rules import RULE_NAMES_TR
from ..pipeline import attach_checks, narrative_engine

# Karar kutusu metinleri — quality-dashboard.md §3.6.1.
DECISION_TEXTS = {
    "UNSTABLE": {
        "decision_tr": "KARARSIZ — Yeterlilik hesaplanamaz",
        "icon": "🔴",
        "color": "red",
        "actions": [
            "Özel nedenleri araştırın",
            "Kontrol kartı ihlallerini giderin",
            "Süreç kararlı hale gelene kadar yeterlilik hesaplanmamalıdır",
        ],
    },
    "STABLE_CAPABLE": {
        "decision_tr": "KARARLI VE YETERLİ",
        "icon": "🟢",
        "color": "green",
        "actions": [
            "Süreç kontrol altındadır",
            "Mevcut durumu koruyun",
            "Periyodik izleme yeterli",
        ],
    },
    "STABLE_NOT_CAPABLE": {
        "decision_tr": "KARARLI AMA YETERSİZ",
        "icon": "🟡",
        "color": "amber",
        "actions": [
            "Süreç kararlı ama spec karşılanmıyor",
            "Süreç iyileştirme projesini başlatın (Six Sigma DMAIC)",
            "Merkez kayması (Cpk << Cp) mı, varyans mı? → Cp/Cpk karşılaştır",
        ],
    },
}


def _detect_chart_type(subgroup_size: Optional[int], data) -> str:
    """Otomatik kart tipi seçimi — quality-dashboard.md §3.1.

    n=1 → IMR, n=2..10 → X̄-R, n>10 → X̄-S. Alt grup listesi verilmişse
    ortalama alt grup boyutuna göre.
    """

    if subgroup_size is not None:
        n = int(subgroup_size)
    elif _is_subgroup_rows(data):
        n = int(round(float(np.mean([len(r) for r in data]))))
    else:
        n = 1
    if n <= 1:
        return "IMR"
    if n <= 10:
        return "XBAR_R"
    return "XBAR_S"


def quality_dashboard(
    data,
    usl: Optional[float] = None,
    lsl: Optional[float] = None,
    target: Optional[float] = None,
    subgroup_size: Optional[int] = None,
    chart_type: str = "auto",
    target_profile: str = "general",
    trend_window: int = 25,
    **kw,
) -> Dict:
    """Kalite Panosu — 6 bileşenin verisini tek sözlükte toplar.

    Bileşenler (quality-dashboard.md §1):
    1. Kontrol kartı (``chart``)
    2. Yeterlilik özeti (``capability`` — yalnızca süreç kararlıysa)
    3. Histogram + spec limitleri (``histogram``)
    4. Normallik Q-Q grafiği (``qq_plot``)
    5. Son N gözlem trendi (``trend``)
    6. Karar kutusu (``decision``)

    Parameters
    ----------
    data:
        Zaman sıralı gözlemler (düz dizi + ``subgroup_size`` veya alt grup
        listeleri).
    usl, lsl, target:
        Spesifikasyon limitleri ve hedef.
    chart_type:
        "auto" | "IMR" | "XBAR_R" | "XBAR_S".
    target_profile:
        "automotive" (1.67) | "medical" (1.33) | "general" (1.33).
    trend_window:
        Son kaç gözlemin trendde gösterileceği (varsayılan 25).

    Returns
    -------
    dict
        AnalysisResult uyumlu (scalars/tables/graphs/warnings) +
        ``dashboard`` (6 bileşen + karar kutusu).
    """

    if target_profile not in CPK_TARGETS:
        raise ValueError(
            f"Geçersiz target_profile: {target_profile!r}. Geçerli değerler: "
            f"{sorted(CPK_TARGETS)} (otomotiv=1.67, medikal=1.33, genel=1.33)."
        )
    target_cpk = CPK_TARGETS[target_profile]

    values = (
        np.concatenate([_as_float_1d(r) for r in data])
        if _is_subgroup_rows(data)
        else _as_float_1d(data, name="data")
    )
    n_total = values.shape[0]

    # ---- Bileşen 1: Kontrol kartı ------------------------------- #
    ct = _detect_chart_type(subgroup_size, data) if chart_type == "auto" else chart_type.upper()
    stage = kw.get("stage")
    if ct == "IMR":
        chart = imr_chart(values, stage=stage)
        primary_points = values
        aux_violations = chart["chart"]["mr_violations"]
    elif ct == "XBAR_R":
        chart = xbar_r_chart(data, subgroup_size, stage=stage)
        primary_points = np.array(
            [row["value"] for row in chart["tables"][0]["rows"]], dtype=np.float64
        )
        aux_violations = chart["chart"]["aux_violations"]
    elif ct == "XBAR_S":
        chart = xbar_s_chart(data, subgroup_size, stage=stage)
        primary_points = np.array(
            [row["value"] for row in chart["tables"][0]["rows"]], dtype=np.float64
        )
        aux_violations = chart["chart"]["aux_violations"]
    else:
        raise ValueError(
            f"Geçersiz chart_type: {chart_type!r}. Geçerli değerler: auto, "
            "IMR, XBAR_R, XBAR_S (nitelik kartları P/NP/C/U için ayrı API)."
        )

    main_violations = chart["chart"].get(
        "i_violations", chart["chart"].get("main_violations", [])
    )
    critical_count = sum(
        1 for v in main_violations if v["severity"] == "critical"
    ) + sum(1 for v in aux_violations if v["severity"] == "critical")
    warning_count = sum(
        1 for v in main_violations if v["severity"] == "warning"
    )
    triggered_rules = sorted({
        v["rule"] for v in main_violations + aux_violations
    })

    # IMR özel kuralı: MR kararsızsa I kartı geçersiz (control-charts.md §3.1).
    i_chart_valid = chart["chart"].get("i_chart_valid", True)
    process_stable = (critical_count == 0) and i_chart_valid

    run_rules_summary = {
        "critical_count": critical_count,
        "warning_count": warning_count,
        "rules_triggered": triggered_rules,
        "process_stable": process_stable,
    }

    # ---- Bileşen 2: Yeterlilik (SADECE kararlıysa) -------------- #
    warnings: List[str] = list(chart["warnings"])
    cpk_value = None
    cpk_lower = None
    ppm_expected = 0.0
    yield_percent = None
    distribution_fit = None
    capability = None
    if not process_stable:
        capability = {
            "indices": {
                "cp": None, "cpk": None, "pp": None, "ppk": None, "cpm": None,
                "cpk_lower_confidence": None,
            },
            "assessment": {"message_tr": "Süreç kararsız — yeterlilik hesaplanmadı"},
        }
    else:
        if usl is None and lsl is None:
            capability = {
                "indices": {
                    "cp": None, "cpk": None, "pp": None, "ppk": None, "cpm": None,
                    "cpk_lower_confidence": None,
                },
                "assessment": {"message_tr": "USL/LSL belirtilmemiş — yeterlilik hesaplanamaz"},
            }
            warnings.append("USL/LSL belirtilmemiş — yeterlilik bileşeni hesaplanmadı.")
        else:
            capability = capability_analysis(
                data, usl=usl, lsl=lsl, target=target,
                subgroup_size=subgroup_size, **{
                    k: v for k, v in kw.items()
                    if k.startswith("bootstrap")
                },
            )
            cpk_value = capability["capability"]["indices"]["cpk"]
            cpk_lower = capability["capability"]["indices"]["cpk_lower_confidence"]
            ppm_expected = capability["capability"]["ppm"]["expected"]
            yield_percent = capability["capability"]["ppm"]["yield_percent"]
            distribution_fit = capability["distribution_fit"]
            warnings.extend(capability["warnings"])

    process_capable = cpk_value is not None and cpk_value >= target_cpk

    # ---- Bileşen 3: Histogram ------------------------------------ #
    n_bins = int(np.ceil(1.0 + np.log2(max(n_total, 2))))  # Sturges
    counts, bin_edges = np.histogram(values, bins=n_bins)
    hist_spec = {
        "bins": [
            {"start": float(bin_edges[i]), "end": float(bin_edges[i + 1]),
             "count": int(counts[i])}
            for i in range(n_bins)
        ],
        "spec_lines": {
            "usl": usl, "lsl": lsl, "target": target,
            "mean": float(np.mean(values)),
        },
        "normal_curve": bool(distribution_fit in (None, "normal")),
    }
    histogram = hist_spec

    # ---- Bileşen 4: Q-Q grafiği ---------------------------------- #
    sorted_vals = np.sort(values)
    nn = sorted_vals.shape[0]
    p_pos = (np.arange(1, nn + 1) - 0.5) / nn  # Φ⁻¹((i-0.5)/N)
    theoretical = sps.norm.ppf(p_pos)
    q1, q3 = np.percentile(sorted_vals, [25, 75])
    z1, z3 = sps.norm.ppf([0.25, 0.75])
    # Referans çizgisi (Q1, Q3) quarterlarından geçer (robust fit).
    slope = (q3 - q1) / (z3 - z1) if z3 != z1 else 0.0
    intercept = q1 - slope * z1
    # %95 güven bandı: normal teori, order statistic standart hatası.
    sigma_hat = float(np.std(values, ddof=1)) if nn > 1 else 0.0
    band_lower, band_upper = [], []
    for k in range(nn):
        z_k = theoretical[k]
        pdf_k = sps.norm.pdf(z_k)
        se = (sigma_hat * np.sqrt(p_pos[k] * (1 - p_pos[k]) / nn) / pdf_k
              if pdf_k > 0 else 0.0)
        ref_k = intercept + slope * z_k
        band_lower.append(float(ref_k - 1.96 * se))
        band_upper.append(float(ref_k + 1.96 * se))
    qq_plot = {
        "points": [
            {"theoretical": float(theoretical[k]), "observed": float(sorted_vals[k])}
            for k in range(nn)
        ],
        "reference_line": {"slope": float(slope), "intercept": float(intercept)},
        "confidence_band": [
            {"theoretical": float(theoretical[k]),
             "lower": band_lower[k], "upper": band_upper[k]}
            for k in range(nn)
        ],
        "ad_p_value": (capability or {}).get("capability", {}).get(
            "normality", {}
        ).get("p_value"),
        "is_normal": distribution_fit in (None, "normal"),
    }

    # ---- Bileşen 5: Son N gözlem trendi -------------------------- #
    window = min(trend_window, n_total)
    if window < trend_window:
        warnings.append(
            f"Trend penceresi {window} gözlem (25 önerilir)."
        )
    tail = values[-window:]
    t_axis = np.arange(1, window + 1)
    if window >= 3 and float(np.std(tail)) > 0:
        lr = sps.linregress(t_axis, tail)
        trend_slope, trend_intercept = float(lr.slope), float(lr.intercept)
        trend_p, trend_r2 = float(lr.pvalue), float(lr.rvalue ** 2)
    else:
        trend_slope, trend_intercept = 0.0, float(np.mean(tail))
        trend_p, trend_r2 = None, 0.0
    cl_chart = chart["chart"]["overall"]["cl"]
    tail_viol = {}
    for v in main_violations:
        # Global indeksi trend penceresine çevir.
        gi = v["index"]
        if gi >= n_total - window:
            tail_viol.setdefault(gi - (n_total - window), []).append(v["rule"])
    if trend_p is not None and trend_p < 0.05:
        trend_dir = "artan" if trend_slope > 0 else "azalan"
    else:
        trend_dir = "yatay"
    trend = {
        "points": [
            {"index": int(k), "value": float(tail[k]),
             "violation_rules": tail_viol.get(k, [])}
            for k in range(window)
        ],
        "center_line": float(cl_chart),
        "trend_line": {
            "slope": trend_slope, "intercept": trend_intercept,
            "p_value": trend_p, "r_squared": trend_r2,
        },
        "summary_tr": (
            f"Son {window} gözlem: Trend {trend_dir} "
            f"(eğim={trend_slope:.4f}, "
            f"p={'%.3f' % trend_p if trend_p is not None else 'N/A'}). "
            f"{len(main_violations)} ihlal."
        ),
    }

    # ---- Bileşen 6: Karar kutusu --------------------------------- #
    if not process_stable:
        decision_key = "UNSTABLE"
    elif process_capable:
        decision_key = "STABLE_CAPABLE"
    else:
        decision_key = "STABLE_NOT_CAPABLE"
    txt = DECISION_TEXTS[decision_key]
    decision = {
        "process_stable": process_stable,
        "process_capable": process_capable if process_stable else None,
        "target_used": target_cpk,
        "cpk_value": cpk_value,
        "cpk_lower_confidence": cpk_lower,
        "decision": decision_key,
        "decision_tr": txt["decision_tr"],
        "icon": txt["icon"],
        "color": txt["color"],
        "violations_summary": {
            "critical_count": critical_count,
            "warning_count": warning_count,
            "triggered_rules": triggered_rules,
        },
        "capability_summary": {
            "cp": (capability or {}).get("indices", {}).get("cp"),
            "cpk": cpk_value,
            "ppk": (capability or {}).get("indices", {}).get("ppk"),
            "ppm_expected": ppm_expected,
        },
        "recommended_actions": txt["actions"],
    }

    dashboard = {
        "chart": chart["chart"],
        "capability": capability,
        "run_rules": {
            "violations": main_violations,
            "summary": run_rules_summary,
        },
        "histogram": histogram,
        "qq_plot": qq_plot,
        "trend": trend,
        "decision": decision,
        "target_profile": target_profile,
    }

    # ---- AnalysisResult çıktısı ---------------------------------- #
    scalars: Dict[str, Dict] = {}
    scalars["n_total"] = {"value": float(n_total), "label_tr": "Toplam gözlem", "format": "%d"}
    scalars["n_critical"] = {"value": float(critical_count), "label_tr": "Kritik ihlal", "format": "%d"}
    scalars["n_warning"] = {"value": float(warning_count), "label_tr": "Uyarı ihlal", "format": "%d"}
    scalars["process_stable"] = {
        "value": 1.0 if process_stable else 0.0,
        "label_tr": "Süreç kararlı (1=evet, 0=hayır)", "format": "%d",
    }
    if cpk_value is not None:
        scalars["cpk"] = {"value": float(cpk_value), "label_tr": "Cpk", "format": "%.3f"}
    if cpk_lower is not None:
        scalars["cpk_lower_confidence"] = {
            "value": float(cpk_lower),
            "label_tr": "Cpk alt %95 güven sınırı", "format": "%.2f",
        }
    scalars["target_used"] = {"value": float(target_cpk), "label_tr": "Hedef Cpk", "format": "%.2f"}
    if yield_percent is not None:
        scalars["yield_percent"] = {
            "value": float(yield_percent), "label_tr": "Verim (%)", "format": "%.2f",
        }

    tables = [{
        "id": "decision_box",
        "title_tr": "Karar kutusu",
        "columns": [
            {"key": "key", "label_tr": "Alan", "type": "string"},
            {"key": "value", "label_tr": "Değer", "type": "string"},
        ],
        "rows": [
            {"key": "decision", "value": decision_key},
            {"key": "decision_tr", "value": txt["decision_tr"]},
            {"key": "process_stable", "value": str(process_stable)},
            {"key": "process_capable",
             "value": str(process_capable) if process_stable else "N/A"},
            {"key": "cpk", "value": f"{cpk_value:.3f}" if cpk_value is not None else "N/A"},
            {"key": "target", "value": f"{target_cpk:.2f}"},
            {
                "key": "triggered_rules",
                "value": ", ".join(
                    f"K{r} ({RULE_NAMES_TR[r]})" for r in triggered_rules
                ) or "Yok",
            },
        ],
    }]

    graphs = [
        {"id": "control_chart", "type": "control_chart",
         "spec": chart["chart"]},
        {"id": "histogram", "type": "histogram", "spec": histogram},
        {"id": "qq_plot", "type": "qq_plot", "spec": qq_plot},
        {"id": "trend", "type": "trend", "spec": trend},
    ]

    # Narrative — spc_stability şablonu NarrativeEngine ile render edilir
    # (rules/templates/spc_stability.json); ayrıntı cümlesi ikinci paragraf.
    narrative_paragraphs: List[str] = []
    try:
        rendered = narrative_engine().render(
            "spc_stability",
            {"karar": decision_key, "durum_tr": txt["decision_tr"]},
        )
        narrative_paragraphs.extend(rendered.get("paragraphs_tr") or [])
    except (KeyError, ValueError, OSError):
        narrative_paragraphs = []
    narrative_paragraphs.append(
        f"Kalite Panosu — Karar: {txt['icon']} {txt['decision_tr']}. "
        + (
            f"{critical_count} kritik, {warning_count} uyarı ihlal; "
            "yeterlilik hesaplanmadı."
            if not process_stable
            else f"Cpk = {cpk_value:.2f}" if cpk_value is not None
            else "Yeterlilik hesaplanamadı (spec yok)."
        )
    )
    narrative = {
        "template_id": "spc_stability",
        "paragraphs_tr": narrative_paragraphs,
        "params": {
            "karar": decision_key,
            "durum_tr": txt["decision_tr"],
            "cpk": cpk_value,
        },
    }

    result = {
        "scalars": scalars,
        "tables": tables,
        "graphs": graphs,
        "warnings": warnings,
        "dashboard": dashboard,
        "decision": decision,
        "narrative": narrative,
    }

    # ---- Bileşen 7: Varsayım kontrolleri + Güven Kartı ----------- #
    # CHECKS_BY_ANALYSIS["quality_dashboard"] = tüm kontroller. Süreç
    # kararlılığı, kart ÜZERİNDEKİ noktalar ve kartın kendi limitleriyle
    # değerlendirilir (X̄ kartlarında limitler alt grup ortalamalarına
    # göredir — ham değerlere uygulanmaz).
    chart_overall = chart["chart"]["overall"]
    plotted = np.asarray(
        [row["value"] for row in chart["tables"][0]["rows"]], dtype=np.float64
    )
    # Tüm kritik ihlalleri (I kartı + MR/aux kartı) process_stability kontrolüne
    # aktar — böylece kart ve pano aynı sayıyı gösterir.
    # Kontrol `message` anahtarını bekler; kart ihlallerinde `message_tr` var.
    def _to_check_violation(v: dict) -> dict:
        out = dict(v)
        if "message_tr" in out and "message" not in out:
            out["message"] = out.pop("message_tr")
        return out

    all_violations = [_to_check_violation(v) for v in main_violations + aux_violations]
    result = attach_checks(
        result,
        "quality_dashboard",
        values,
        context={
            "cl": chart_overall.get("cl"),
            "ucl": chart_overall.get("ucl"),
            "lcl": chart_overall.get("lcl"),
            "sigma_within": chart_overall.get("sigma_within"),
            "n_subgroups": chart_overall.get("n_subgroups"),
            "subgroup_sizes": chart_overall.get("subgroup_sizes") or None,
            "subgroup_size": subgroup_size,
            "violations_override": all_violations,
        },
        stability_values=plotted,
    )

    # Karar kutusu artık Güven Kartıyla beslenir (quality-dashboard.md §3.6.1):
    # rules katmanındaki kontrollerden gelen durum ve skor kararın yanında
    # gösterilir; karar mantığının kendisi (Nelson + Cpk) değişmez.
    card = result["report_card"]
    decision["report_card"] = {
        "status": card["status"],
        "score": card["score"],
        "summary_tr": card["summary_tr"],
    }
    tables[0]["rows"].append({
        "key": "guven_karti",
        "value": (
            f"{card['status']} (skor: {card['score']:.0f})"
            if card["score"] is not None
            else f"{card['status']} (skor: N/A)"
        ),
    })
    return result

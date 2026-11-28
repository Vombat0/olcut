"""Ölçüt — Pareto Analizi ve Koşu Grafiği.

Pareto: kategorileri sıklığa göre azalan sıralama, kümülatif %, %80
ekiği (vital few), %5 altındaki kategorilerin "Diğer"e birleştirilmesi
(pareto-run-chart.md §1, V1 stratejisi).

Koşu grafiği: medyan merkez, koşu sayımı (medyan'a eşit nokta koşuyu
keser), koşu testi (normal yaklaştırma), trend testi (lineer regresyon)
(pareto-run-chart.md §2).

Kaynaklar: AIAG SPC 2nd Ed. §5, Montgomery Ch. 3, Juran's Quality
Handbook, ISO 7870-1.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
from scipy import stats as sps

# Varsayılan eşikler — 00-index.md "Varsayılan Eşikler".
PARETO_THRESHOLD_DEFAULT = 80.0
COMBINE_OTHERS_THRESHOLD_DEFAULT = 5.0

# Koşu testi için minimum etkin gözlem — pareto-run-chart.md §2.2.
RUNS_TEST_MIN_N = 10


def _as_float_1d(values, name: str = "values") -> np.ndarray:
    """Girdiyi sonlu float64 dizisine çevirir."""

    arr = np.asarray(values, dtype=np.float64)
    if arr.ndim != 1:
        raise ValueError(
            f"{name} tek boyutlu sayısal dizi olmalıdır, gelen boyut: {arr.ndim}."
        )
    if arr.size == 0:
        raise ValueError(f"{name} boş — analiz için veri gerekir.")
    if not np.all(np.isfinite(arr)):
        raise ValueError(
            f"{name} NaN/Inf içeriyor — önce eksik veya bozuk değerleri temizleyin."
        )
    return arr


# --------------------------------------------------------------- #
# 1. Pareto Analizi — pareto-run-chart.md §1
# --------------------------------------------------------------- #


def pareto_analysis(
    data: Union[Dict[str, float], Sequence[Dict], Sequence[Tuple[str, float]]],
    combine_others_threshold: float = COMBINE_OTHERS_THRESHOLD_DEFAULT,
    value_field: str = "count",
    pareto_threshold: float = PARETO_THRESHOLD_DEFAULT,
) -> Dict:
    """Pareto analizi — pareto-run-chart.md §1.3 algoritması birebir.

    Adımlar:
    1. Kategorileri değere göre azalan sırala (eşitlikte alfabetik
       tie-break — §1.6).
    2. Toplam, yüzde ve kümülatif yüzde hesapla.
    3. %80 eşiğini geçen ilk kategori → vital few sayısı.
    4. ``count < total·eşik/100`` olan küçük kategoriler "Diğer"e
       birleştirilir (V1 stratejisi — §1.3).

    Parameters
    ----------
    data:
        Kategori → değer eşlemesi ya da ``{"category", "count"[, "cost"]}``
        sözlük listesi ya da ``(kategori, değer)`` demet listesi.
    combine_others_threshold:
        "Diğer" birleştirme eşiği (%) — varsayılan 5.
    value_field:
        "count" | "cost" — maliyet bazlı Pareto (§1.6).

    Returns
    -------
    dict
        AnalysisResult uyumlu + ``pareto`` (ParetoOutput yapısı).
    """

    # Girdi ayrıştırma.
    items: List[Tuple[str, float]] = []
    if isinstance(data, dict):
        items = [(str(k), float(v)) for k, v in data.items()]
    else:
        for row in data:
            if isinstance(row, dict):
                if "category" not in row:
                    raise ValueError(
                        "Her kayıtta 'category' alanı bulunmalıdır "
                        "(örn. {'category': 'Çizik', 'count': 12})."
                    )
                if value_field not in row:
                    raise ValueError(
                        f"Her kayıtta '{value_field}' alanı bulunmalıdır."
                    )
                items.append((str(row["category"]), float(row[value_field])))
            elif isinstance(row, (list, tuple)) and len(row) == 2:
                items.append((str(row[0]), float(row[1])))
            else:
                raise ValueError(
                    "Pareto girdisi dict, {'category','count'} sözlük listesi "
                    "veya (kategori, değer) demet listesi olmalıdır."
                )

    if len(items) < 2:
        # §1.6: tek kategori → Pareto anlamsız.
        if len(items) == 1:
            result = _pareto_result(
                categories=[],
                total=items[0][1],
                pareto_threshold=pareto_threshold,
                combine_threshold=combine_others_threshold,
                value_type=value_field,
                vital_few_categories=[],
            )
            result["warnings"].append(
                "Tek kategori — Pareto analizi yapılamaz."
            )
            return result
        raise ValueError("Pareto için en az bir kategori gerekir.")

    # 1. Azalan sıralama; eşitlikte alfabetik tie-break (§1.6).
    sorted_items = sorted(items, key=lambda kv: (-kv[1], kv[0]))

    # 2. Toplam ve kümülatif.
    total = float(sum(v for _, v in sorted_items))
    if total <= 0:
        raise ValueError(
            "Kusur sayısı sıfır — analiz yapılamaz (toplam count > 0 olmalı)."
        )

    result_rows: List[Dict] = []
    cum_count = 0
    for i, (cat, val) in enumerate(sorted_items):
        cum_count += val
        result_rows.append({
            "rank": i + 1,
            "category": cat,
            "count": val,
            "percent": val / total * 100.0,
            "cum_count": cum_count,
            "cum_percent": cum_count / total * 100.0,
        })

    # 3. %80 eşiğini geçen ilk kategori indeksi (§1.3 adım 4).
    idx_80 = next(
        (i for i, r in enumerate(result_rows) if r["cum_percent"] >= pareto_threshold),
        len(result_rows) - 1,
    )

    # 4. "Diğer" birleştirme — V1 stratejisi (§1.3 adım 5):
    #    count < total * eşik/100 olanlar birleştirilir.
    threshold_count = total * combine_others_threshold / 100.0
    main_categories = [r for r in result_rows if r["count"] >= threshold_count]
    others = [r for r in result_rows if r["count"] < threshold_count]

    if others:
        others_combined = {
            "rank": len(main_categories) + 1,
            "category": "Diğer",
            "count": sum(r["count"] for r in others),
            "percent": sum(r["percent"] for r in others),
            "cum_count": total,
            "cum_percent": 100.0,
            "is_combined": True,
            "combined_categories": [r["category"] for r in others],
        }
        main_categories.append(others_combined)
        for i, r in enumerate(main_categories):
            r["rank"] = i + 1

    final_result = main_categories
    vital_few_categories = [
        r["category"] for r in final_result[: idx_80 + 1]
        if not r.get("is_combined")
    ]

    return _pareto_result(
        final_result, total, pareto_threshold,
        combine_others_threshold, value_field,
        vital_few_categories, idx_80,
        original_rows=result_rows,
    )


def _pareto_result(
    categories: List[Dict],
    total: float,
    pareto_threshold: float,
    combine_threshold: float,
    value_type: str,
    vital_few_categories: List[str],
    idx_80: int = 0,
    original_rows: Optional[List[Dict]] = None,
) -> Dict:
    """AnalysisResult uyumlu Pareto çıktısı kurar."""

    total_count = float(sum(r["count"] for r in categories)) if categories else total
    warnings: List[str] = []
    scalars: Dict[str, Dict] = {}
    if categories:
        scalars["total_count"] = {
            "value": total_count, "label_tr": "Toplam kusur sayısı", "format": "%.0f"}
        scalars["n_categories"] = {
            "value": float(len(categories)), "label_tr": "Kategori sayısı", "format": "%d"}
        scalars["vital_few_count"] = {
            "value": float(idx_80 + 1), "label_tr": "Vital few kategori sayısı", "format": "%d"}
        scalars["top_percent"] = {
            "value": categories[0]["percent"],
            "label_tr": "En sık kategorinin yüzdesi", "format": "%.1f"}

    tables = [{
        "id": "pareto_categories",
        "title_tr": "Pareto kategorileri (azalan sırada)",
        "columns": [
            {"key": "rank", "label_tr": "Sıra", "type": "integer"},
            {"key": "category", "label_tr": "Kategori", "type": "string"},
            {"key": "count", "label_tr": "Adet", "type": "number"},
            {"key": "percent", "label_tr": "%", "type": "number"},
            {"key": "cum_count", "label_tr": "Kümülatif adet", "type": "number"},
            {"key": "cum_percent", "label_tr": "Kümülatif %", "type": "number"},
        ],
        "rows": categories,
    }]

    graphs = [{
        "id": "pareto_chart",
        "type": "pareto",
        "spec": {
            "bars": [
                {"category": r["category"], "count": r["count"],
                 "percent": r["percent"]} for r in categories
            ],
            "cumulative_line": [
                {"category": r["category"], "cum_percent": r["cum_percent"]}
                for r in categories
            ],
            "threshold_line": pareto_threshold,
        },
    }]

    pareto_payload = {
        "categories": categories,
        "total_count": total_count,
        "pareto_threshold": pareto_threshold,
        "combine_threshold": combine_threshold,
        "vital_few_count": idx_80 + 1,
        "vital_few_categories": vital_few_categories,
        "value_type": value_type,
        "all_categories_ranked": original_rows or categories,
    }

    top = categories[0] if categories else None
    narrative_tr = (
        f"Pareto: toplam {total_count:.0f} kusur, {len(categories)} kategori. "
        + (
            f"En sık: {top['category']} ({top['count']:.0f} adet, "
            f"%{top['percent']:.1f}). İlk {idx_80 + 1} kategori toplamın "
            f"%{pareto_threshold:.0f}'ini oluşturuyor."
            if top else "Kategori yok."
        )
    )

    return {
        "scalars": scalars,
        "tables": tables,
        "graphs": graphs,
        "warnings": warnings,
        "pareto": pareto_payload,
        "narrative": {"template_id": "pareto_result", "paragraphs_tr": [narrative_tr]},
    }


# --------------------------------------------------------------- #
# 2. Koşu Grafiği — pareto-run-chart.md §2
# --------------------------------------------------------------- #


def run_chart(
    data: Union[Sequence[float], Sequence[Dict]],
    timestamps: Optional[Sequence[str]] = None,
) -> Dict:
    """Koşu grafiği analizi — pareto-run-chart.md §2.3 algoritması.

    - Merkez çizgisi: medyan.
    - Koşu: medyanın aynı tarafındaki ardışık noktalar dizisi;
      medyan'a eşit nokta sayılmaz, koşuyu keser (§2.3).
    - Koşu testi: E(R) = 2·nₐ·n_b/(nₐ+n_b) + 1, normal yaklaştırma,
      n_efektif ≥ 10 gerekir (§2.2).
    - Trend testi: y = a + b·t lineer regresyon (linregress).

    Parameters
    ----------
    data:
        Değer dizisi veya ``{"timestamp", "value"}`` sözlük listesi.
    timestamps:
        Açık zaman damgası dizisi (verilmezse indeks sırası kullanılır,
        uyarı verilir — §2.7).

    Returns
    -------
    dict
        AnalysisResult uyumlu + ``run_chart`` (RunChartOutput yapısı).
    """

    warnings: List[str] = []
    if isinstance(data, (list, tuple)) and len(data) > 0 and all(
        isinstance(r, dict) for r in data
    ):
        rows = list(data)
        for i, row in enumerate(rows):
            if "value" not in row:
                raise ValueError(
                    f"Kayıt {i}: 'value' alanı eksik — koşu grafiği için "
                    "her kayıtta sayısal 'value' gereklidir."
                )
        values = _as_float_1d([float(r["value"]) for r in rows])
        if timestamps is None:
            timestamps = [str(r.get("timestamp", i + 1)) for r in rows]
            if all(str(r.get("timestamp", "")) == "" for r in rows):
                warnings.append(
                    "Zaman damgası yok — indeks sırası kullanıldı."
                )
    else:
        values = _as_float_1d(data)
        if timestamps is None:
            timestamps = [str(i + 1) for i in range(values.shape[0])]
            warnings.append(
                "Zaman damgası yok — indeks sırası kullanıldı."
            )
    timestamps = [str(t) for t in timestamps]
    if len(timestamps) != values.shape[0]:
        raise ValueError(
            f"timestamps uzunluğu ({len(timestamps)}) veri sayısına "
            f"({values.shape[0]}) eşit olmalıdır."
        )

    n = values.shape[0]
    median = float(np.median(values))

    # Sabit veri (§2.7): tüm değerler eşit.
    if float(np.std(values)) == 0.0:
        warnings.append(
            "Sabit veri — analiz anlamsız (tüm değerler medyana eşit)."
        )

    # Koşu sayımı — §2.3: medyan'a eşit nokta koşuyu keser, sayılmaz.
    runs = 0
    current_side: Optional[str] = None
    run_lengths: List[int] = []
    current_length = 0
    n_above = int(np.sum(values > median))
    n_below = int(np.sum(values < median))
    n_equal = n - n_above - n_below

    for v in values:
        if v == median:
            if current_length > 0:
                run_lengths.append(current_length)
                current_length = 0
            current_side = None
            continue
        side = "above" if v > median else "below"
        if current_side is None or side != current_side:
            runs += 1
            if current_length > 0:
                run_lengths.append(current_length)
            current_length = 1
            current_side = side
        else:
            current_length += 1
    if current_length > 0:
        run_lengths.append(current_length)
    longest_run = max(run_lengths) if run_lengths else 0

    if n_equal > max(2, n // 5):
        warnings.append(
            f"Çok fazla medyan'e eşit değer ({n_equal}/{n}) — koşu testi "
            "güvenilir değil."
        )

    # Koşu testi (normal yaklaştırma) — n_efektif ≥ 10 (§2.3).
    n_effective = n_above + n_below
    expected_runs = None
    std_runs = None
    z_score = None
    p_value_runs = None
    runs_test_interp = "insufficient_data"
    if n_effective >= RUNS_TEST_MIN_N:
        expected_runs = (2.0 * n_above * n_below) / n_effective + 1.0
        var_runs = ((expected_runs - 1.0) * (expected_runs - 2.0)) / (n_effective - 1.0)
        if var_runs > 0:
            std_runs = float(np.sqrt(var_runs))
            z_score = (runs - expected_runs) / std_runs
            p_value_runs = float(2.0 * (1.0 - sps.norm.cdf(abs(z_score))))
            if p_value_runs < 0.05:
                runs_test_interp = "trend" if runs < expected_runs else "cycle"
            else:
                runs_test_interp = "random"
        else:
            expected_runs = None
    elif n < RUNS_TEST_MIN_N:
        warnings.append(
            f"Koşu testi için yetersiz veri (n={n} < {RUNS_TEST_MIN_N})."
        )

    # Trend testi — lineer regresyon (§2.3 adım 4).
    t_axis = np.arange(1, n + 1)
    if n >= 3 and float(np.std(values)) > 0:
        lr = sps.linregress(t_axis, values)
        slope, intercept = float(lr.slope), float(lr.intercept)
        p_trend, r_squared = float(lr.pvalue), float(lr.rvalue ** 2)
        if p_trend < 0.05:
            trend_interp = "increasing" if slope > 0 else "decreasing"
        else:
            trend_interp = "stable"
    else:
        slope, intercept = 0.0, float(np.mean(values))
        p_trend, r_squared = None, 0.0
        trend_interp = "insufficient_data"

    # Yorum — §2.5 kuralları.
    message_tr = (
        f"Koşu grafiği: n={n}, medyan={median:.3f}, koşu sayısı={runs}"
        + (f" (beklenen {expected_runs:.1f})" if expected_runs is not None else "")
        + f", en uzun koşu={longest_run}. "
        + (
            f"Koşu testi: {runs_test_interp}"
            + (f" (p={p_value_runs:.4f})" if p_value_runs is not None else "")
            + f". Trend: {trend_interp}"
            + (f" (eğim={slope:.6f}, p={p_trend:.4f})" if p_trend is not None else "")
            + "."
        )
    )

    run_chart_payload = {
        "n": n,
        "median": median,
        "runs": runs,
        "n_above": n_above,
        "n_below": n_below,
        "expected_runs": expected_runs,
        "std_runs": std_runs,
        "z_score": z_score,
        "p_value_runs": p_value_runs,
        "trend_slope": slope,
        "trend_intercept": intercept,
        "trend_r_squared": r_squared,
        "trend_p_value": p_trend,
        "run_lengths": run_lengths,
        "longest_run": longest_run,
        "values": values.tolist(),
        "timestamps": timestamps,
        "interpretation": {
            "runs_test": runs_test_interp,
            "trend_test": trend_interp,
            "message_tr": message_tr,
        },
    }

    scalars: Dict[str, Dict] = {
        "n": {"value": float(n), "label_tr": "Gözlem sayısı", "format": "%d"},
        "median": {"value": median, "label_tr": "Medyan (merkez çizgisi)"},
        "runs": {"value": float(runs), "label_tr": "Koşu sayısı", "format": "%d"},
        "n_above": {"value": float(n_above), "label_tr": "Medyan üstü nokta", "format": "%d"},
        "n_below": {"value": float(n_below), "label_tr": "Medyan altı nokta", "format": "%d"},
        "longest_run": {"value": float(longest_run), "label_tr": "En uzun koşu", "format": "%d"},
    }
    if expected_runs is not None:
        scalars["expected_runs"] = {
            "value": expected_runs, "label_tr": "Beklenen koşu sayısı", "format": "%.1f"}
    if z_score is not None:
        scalars["z_score"] = {"value": z_score, "label_tr": "Koşu testi z-skoru"}
    if p_value_runs is not None:
        scalars["p_value_runs"] = {
            "value": p_value_runs, "label_tr": "Koşu testi p-değeri", "format": "%.4f"}
    scalars["trend_slope"] = {"value": slope, "label_tr": "Trend eğimi", "format": "%.6f"}
    if p_trend is not None:
        scalars["trend_p_value"] = {
            "value": p_trend, "label_tr": "Trend p-değeri", "format": "%.4f"}

    tables = [{
        "id": "run_chart_points",
        "title_tr": "Koşu grafiği noktaları",
        "columns": [
            {"key": "index", "label_tr": "İndeks", "type": "integer"},
            {"key": "timestamp", "label_tr": "Zaman", "type": "string"},
            {"key": "value", "label_tr": "Değer", "type": "number"},
            {"key": "side", "label_tr": "Median tarafı", "type": "string"},
        ],
        "rows": [
            {
                "index": i,
                "timestamp": timestamps[i],
                "value": float(values[i]),
                "side": (
                    "üst" if values[i] > median
                    else ("alt" if values[i] < median else "eşit")
                ),
            }
            for i in range(n)
        ],
    }]

    graphs = [{
        "id": "run_chart",
        "type": "run_chart",
        "spec": {
            "values": values.tolist(),
            "timestamps": timestamps,
            "median": median,
            "trend_line": {"slope": slope, "intercept": intercept},
        },
    }]

    return {
        "scalars": scalars,
        "tables": tables,
        "graphs": graphs,
        "warnings": warnings,
        "run_chart": run_chart_payload,
        "narrative": {"template_id": "run_chart_result", "paragraphs_tr": [message_tr]},
    }

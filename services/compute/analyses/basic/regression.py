"""Çoklu doğrusal regresyon (OLS) ve artık varsayım tanıları.

Saf NumPy/SciPy hesabıdır; tarayıcı/Pyodide ortamında çalışır. Katsayılar QR
ayrışımıyla, öngörü R²'si PRESS ve çoklu bağlantı VIF ile değerlendirilir.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from scipy import stats as sps

from rules.check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_PASS, CHECK_STATUS_WARN

from .._fallbacks import normal_ad
from ._common import col, finalize, p_display, simple_narrative, table


def _put(scalars: Dict[str, Dict], key: str, value: Any, label: str, fmt: str = "%.6f") -> None:
    """Hassasiyeti koruyarak JSON-güvenli skaler ekle."""
    if value is None:
        return
    number = float(value)
    if np.isfinite(number):
        scalars[key] = {"value": number, "label_tr": label, "format": fmt}


def _clean_data(response: Any, predictors: Any, predictor_names: Optional[Sequence[str]]):
    y = np.asarray(response, dtype=np.float64).ravel()
    x = np.asarray(predictors, dtype=np.float64)
    if x.ndim == 1:
        x = x.reshape(-1, 1)
    if x.ndim != 2:
        raise ValueError("Predikörler tek veya iki boyutlu sayısal bir dizi olmalıdır.")
    if y.size != x.shape[0]:
        raise ValueError("Yanıt ve predikör satır sayıları eşit olmalıdır.")
    if x.shape[1] < 1:
        raise ValueError("En az bir predikör gereklidir.")

    p = x.shape[1]
    if predictor_names is None:
        names = [f"x{i + 1}" for i in range(p)]
    elif isinstance(predictor_names, str):
        names = [predictor_names]
    else:
        names = [str(name).strip() for name in predictor_names]
    if len(names) != p or any(not name for name in names):
        raise ValueError("Predikör adı sayısı, predikör sütunu sayısıyla eşit olmalıdır.")
    if len(set(names)) != p:
        raise ValueError("Predikör adları birbirinden farklı olmalıdır.")

    n_raw = y.size
    keep = np.isfinite(y) & np.all(np.isfinite(x), axis=1)
    y, x = y[keep], x[keep]
    n_dropped = n_raw - y.size
    n, p = y.size, x.shape[1]
    minimum_n = 2 * (p + 1)
    if n < minimum_n:
        raise ValueError(
            f"Regresyon için yeterli gözlem yok: {p} predikör (sabit terimle "
            f"{p + 1} katsayı) için en az {minimum_n} geçerli satır, yani "
            "katsayı başına en az 2 gözlem gerekir."
        )
    for j, name in enumerate(names):
        if np.ptp(x[:, j]) == 0.0:
            raise ValueError(f"'{name}' predikörü sabit; regresyon katsayısı hesaplanamaz.")
    if np.ptp(y) == 0.0:
        raise ValueError("Yanıt değişkeni sabit; regresyon modeli kurulamaz.")
    return y, x, names, n_raw, n_dropped


def _vif_values(x: np.ndarray) -> List[float]:
    """Her predikörü diğerlerine regrese ederek VIF hesapla."""
    n, p = x.shape
    if p == 1:
        return [1.0]
    values: List[float] = []
    for j in range(p):
        target = x[:, j]
        others = np.delete(x, j, axis=1)
        design = np.column_stack([np.ones(n), others])
        fitted = np.linalg.lstsq(design, target, rcond=None)[0] @ design.T
        residual = target - fitted
        sst = float(np.sum((target - target.mean()) ** 2))
        r2 = 1.0 - float(residual @ residual) / sst
        values.append(float("inf") if r2 >= 1.0 - 1e-14 else 1.0 / (1.0 - r2))
    return values


def _build_checks(
    n: int,
    n_raw: int,
    n_dropped: int,
    p: int,
    ad_stat: Optional[float],
    ad_p: Optional[float],
    dw: Optional[float],
    bp_stat: float,
    bp_p: float,
    f_stat: Optional[float],
    f_p: float,
    vifs: List[float],
) -> List[Check]:
    normality_ok = ad_p is not None and np.isfinite(ad_p) and ad_p > 0.05
    independence_ok = dw is not None and np.isfinite(dw) and 1.5 <= dw <= 2.5
    equal_variance_ok = np.isfinite(bp_p) and bp_p >= 0.05
    model_ok = np.isfinite(f_p) and f_p < 0.05
    max_vif = max(vifs)
    vif_status = CHECK_STATUS_FAIL if max_vif > 20 else (
        CHECK_STATUS_WARN if max_vif > 10 else CHECK_STATUS_PASS
    )
    minimum_n = 10 * (p + 1)
    volume_status = CHECK_STATUS_WARN if n_dropped or n < minimum_n else CHECK_STATUS_PASS
    volume_messages = []
    if n_dropped:
        volume_messages.append(f"{n_dropped} eksik/geçersiz satır analiz dışında bırakıldı")
    if n < minimum_n:
        volume_messages.append(f"n={n}, önerilen en az {minimum_n} gözlemin altında")
    if not volume_messages:
        volume_messages.append(f"Eksik satır yok; n={n}, önerilen {minimum_n} gözlemi karşılıyor")

    return [
        Check(
            check="reg_normallik",
            status=CHECK_STATUS_PASS if normality_ok else CHECK_STATUS_WARN,
            evidence={"test": "Anderson-Darling", "statistic": ad_stat, "p": ad_p},
            message_tr=(
                f"Artık normalliği destekleniyor (Anderson-Darling p={p_display(ad_p)})."
                if normality_ok else
                f"Artık normalliği için uyarı var (Anderson-Darling p={p_display(ad_p)})."
            ),
            remedy_tr="Artık grafiklerini inceleyin; gerekirse dönüşüm veya aykırı değer analizi yapın.",
            weight=1,
        ),
        Check(
            check="reg_baguszluk",
            status=CHECK_STATUS_PASS if independence_ok else CHECK_STATUS_WARN,
            evidence={"test": "Durbin-Watson", "statistic": dw, "accepted_range": [1.5, 2.5]},
            message_tr=(
                f"Artık bağımsızlığı destekleniyor (Durbin-Watson={dw:.4f})."
                if independence_ok else
                "Artık bağımsızlığı için uyarı var; sıralı gözlemlerde bağıntı olabilir."
            ),
            remedy_tr="Gözlem sırasını ve zaman bağlılığını inceleyin.",
            weight=1,
        ),
        Check(
            check="reg_esit_varyans",
            status=CHECK_STATUS_PASS if equal_variance_ok else CHECK_STATUS_WARN,
            evidence={"test": "Breusch-Pagan", "statistic": bp_stat, "p": bp_p, "df": p},
            message_tr=(
                f"Eşit varyans varsayımı destekleniyor (Breusch-Pagan p={p_display(bp_p)})."
                if equal_variance_ok else
                f"Eşit varyanstan sapma olabilir (Breusch-Pagan p={p_display(bp_p)})."
            ),
            remedy_tr="Artık-uygun değer grafiğini inceleyin; gerekirse dönüşüm uygulayın.",
            weight=1,
        ),
        Check(
            check="reg_model_anlami",
            status=CHECK_STATUS_PASS if model_ok else CHECK_STATUS_FAIL,
            evidence={"f": f_stat, "p": f_p, "df_model": p, "df_error": n - p - 1},
            message_tr=(
                f"Regresyon modeli istatistiksel olarak anlamlı (p={p_display(f_p)})."
                if model_ok else
                f"Regresyon modeli istatistiksel olarak anlamlı değil (p={p_display(f_p)})."
            ),
            remedy_tr="Gerek yok." if model_ok else "Predikörleri ve model kurgusunu yeniden değerlendirin.",
            weight=3,
        ),
        Check(
            check="reg_coklu_baginti",
            status=vif_status,
            evidence={"vif": [None if not np.isfinite(v) else v for v in vifs], "max_vif": (
                None if not np.isfinite(max_vif) else max_vif
            )},
            message_tr=(
                f"Çoklu bağlantı kabul edilebilir düzeyde (en yüksek VIF={max_vif:.4f})."
                if vif_status == CHECK_STATUS_PASS else
                f"Çoklu bağlantı {'kritik' if vif_status == CHECK_STATUS_FAIL else 'yüksek'}; katsayılar kararsız olabilir."
            ),
            remedy_tr="Gerek yok." if vif_status == CHECK_STATUS_PASS else "Birbiriyle yüksek ilişkili predikörleri azaltın veya birleştirin.",
            weight={CHECK_STATUS_PASS: 1, CHECK_STATUS_WARN: 2, CHECK_STATUS_FAIL: 3}[vif_status],
        ),
        Check(
            check="reg_veri_hacmi",
            status=volume_status,
            evidence={"n": n, "n_raw": n_raw, "n_dropped": n_dropped, "recommended_n": minimum_n},
            message_tr="; ".join(volume_messages) + ".",
            remedy_tr="Gerek yok." if volume_status == CHECK_STATUS_PASS else "Eksikleri gözden geçirin ve mümkünse daha fazla gözlem toplayın.",
            weight=1,
        ),
    ]


def regression_analysis(
    response: Any,
    predictors: Any,
    predictor_names: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Sabit terimli tek/çoklu OLS regresyonu çalıştır.

    NaN/Inf içeren satırlar bütün değişkenlerde birlikte silinir. Tam sıralı
    tasarım gerekir; sabit veya doğrusal bağımlı predikörler reddedilir.
    """
    y, x, names, n_raw, n_dropped = _clean_data(response, predictors, predictor_names)
    n, p = x.shape
    design = np.column_stack([np.ones(n), x])
    if np.linalg.matrix_rank(design) < p + 1:
        raise ValueError("Predikörler doğrusal bağımlı; tasarım matrisi tam rank değil.")

    q, r = np.linalg.qr(design, mode="reduced")
    beta = np.linalg.solve(r, q.T @ y)
    fitted = design @ beta
    residuals = y - fitted
    sse = float(residuals @ residuals)
    sst = float(np.sum((y - y.mean()) ** 2))
    ssr = sst - sse
    df_error = n - p - 1
    mse = sse / df_error
    msr = ssr / p
    r2 = 1.0 - sse / sst
    r2_adj = 1.0 - (1.0 - r2) * (n - 1) / df_error

    # (XᵀX)⁻¹ — pinv ile yakında-tekil tasarımlara toleranslı; hem katsayı
    # standart hatalarında (SE=√diag(MSE·(XᵀX)⁻¹)) hem şapka diyagonalinde
    # (H=X(XᵀX)⁻¹Xᵀ) kullanılır.
    xtx_inv = np.linalg.pinv(design.T @ design)
    leverage = np.sum((design @ xtx_inv) * design, axis=1)
    press_residuals = residuals / (1.0 - leverage)
    press = float(press_residuals @ press_residuals)
    r2_pred = 1.0 - press / sst
    s = math.sqrt(mse)

    covariance = mse * xtx_inv
    standard_errors = np.sqrt(np.maximum(np.diag(covariance), 0.0))
    t_critical = float(sps.t.isf(0.025, df_error))
    coefficient_rows = []
    term_names = ["Sabit"] + list(names)
    for i, term in enumerate(term_names):
        se = float(standard_errors[i])
        if se > 0.0:
            t_value = float(beta[i] / se)
            p_value = float(2.0 * sps.t.sf(abs(t_value), df_error))
        else:
            t_value = None
            p_value = 1.0 if abs(beta[i]) <= 1e-15 else 0.0
        coefficient_rows.append({
            "terim": term,
            "beta": float(beta[i]),
            "se": se,
            "t": t_value,
            "p": p_value,
            "ga_alt": float(beta[i] - t_critical * se),
            "ga_ust": float(beta[i] + t_critical * se),
            "vif": None,  # predikörler için aşağıda doldurulur
        })

    vifs = _vif_values(x)
    for i, vif in enumerate(vifs, start=1):
        coefficient_rows[i]["vif"] = vif if np.isfinite(vif) else None

    if mse > 0.0:
        f_stat = float(msr / mse)
        f_p = float(sps.f.sf(f_stat, p, df_error))
    else:
        f_stat = None
        f_p = 0.0 if msr > 0.0 else 1.0

    ad_stat, ad_p = normal_ad(residuals)
    if not np.isfinite(ad_stat):
        ad_stat = None
    if not np.isfinite(ad_p):
        ad_p = None
    dw = float(np.sum(np.diff(residuals) ** 2) / sse) if sse > 0.0 else None

    # Breusch-Pagan LM: artık karelerinin predikörlere yardımcı regresyonu, n·R².
    squared = residuals ** 2
    squared_fitted = q @ (q.T @ squared)
    squared_sst = float(np.sum((squared - squared.mean()) ** 2))
    squared_sse = float(np.sum((squared - squared_fitted) ** 2))
    bp_r2 = 0.0 if squared_sst <= 0.0 else max(0.0, min(1.0, 1.0 - squared_sse / squared_sst))
    bp_stat = float(n * bp_r2)
    bp_p = float(sps.chi2.sf(bp_stat, p))

    scalars: Dict[str, Dict] = {}
    for key, value, label, fmt in (
        ("n_raw", n_raw, "Ham gözlem sayısı", "%d"),
        ("n", n, "Kullanılan gözlem sayısı", "%d"),
        ("n_dropped", n_dropped, "Çıkarılan satır sayısı", "%d"),
        ("p", p, "Predikör sayısı", "%d"),
        ("df_model", p, "Model serbestlik derecesi", "%d"),
        ("df_error", df_error, "Hata serbestlik derecesi", "%d"),
        ("sse", sse, "Hata kareler toplamı", "%.6f"),
        ("ssr", ssr, "Regresyon kareler toplamı", "%.6f"),
        ("sst", sst, "Düzeltilmiş toplam kareler toplamı", "%.6f"),
        ("mse", mse, "Hata ortalama karesi", "%.6f"),
        ("msr", msr, "Regresyon ortalama karesi", "%.6f"),
        ("r2", r2, "R²", "%.6f"),
        ("r2_adj", r2_adj, "Düzeltilmiş R²", "%.6f"),
        ("r2_pred", r2_pred, "Öngörü R²", "%.6f"),
        ("press", press, "PRESS", "%.6f"),
        ("s", s, "Artık standart sapması (S)", "%.6f"),
        ("f_statistic", f_stat, "Model F istatistiği", "%.6f"),
        ("f_p_value", f_p, "Model p-değeri", "%.6f"),
        ("ad_statistic", ad_stat, "Artık Anderson-Darling istatistiği", "%.6f"),
        ("ad_p_value", ad_p, "Artık Anderson-Darling p-değeri", "%.6f"),
        ("durbin_watson", dw, "Durbin-Watson istatistiği", "%.6f"),
        ("bp_statistic", bp_stat, "Breusch-Pagan istatistiği", "%.6f"),
        ("bp_p_value", bp_p, "Breusch-Pagan p-değeri", "%.6f"),
        ("max_vif", max(vifs), "En yüksek VIF", "%.6f"),
    ):
        _put(scalars, key, value, label, fmt)

    tables = [
        table(
            "model_ozeti", "Model Özeti",
            [col("n", "n", "integer"), col("s", "S", "number", "%.6f"),
             col("r2", "R²", "number", "%.6f"), col("r2_adj", "R²_adj", "number", "%.6f"),
             col("r2_pred", "R²_pred", "number", "%.6f")],
            [{"n": n, "s": s, "r2": r2, "r2_adj": r2_adj, "r2_pred": r2_pred}],
        ),
        table(
            "katsayilar", "Katsayılar",
            [col("terim", "Terim", "text"), col("beta", "β", "number", "%.6f"),
             col("se", "SE", "number", "%.6f"), col("t", "t", "number", "%.6f"),
             col("p", "p", "number", "%.6f"), col("ga_alt", "%95 GA Alt", "number", "%.6f"),
             col("ga_ust", "%95 GA Üst", "number", "%.6f"), col("vif", "VIF", "number", "%.6f")],
            coefficient_rows,
        ),
        table(
            "anova", "Varyans Analizi",
            [col("kaynak", "Kaynak", "text"), col("df", "df", "integer"),
             col("ss", "SS", "number", "%.6f"), col("ms", "MS", "number", "%.6f"),
             col("f", "F", "number", "%.6f"), col("p", "p", "number", "%.6f")],
            [
                {"kaynak": "Regresyon", "df": p, "ss": ssr, "ms": msr, "f": f_stat, "p": f_p},
                {"kaynak": "Hata", "df": df_error, "ss": sse, "ms": mse, "f": None, "p": None},
                {"kaynak": "Toplam", "df": n - 1, "ss": sst, "ms": None, "f": None, "p": None},
            ],
        ),
    ]

    n_bins = int(np.ceil(1.0 + np.log2(max(n, 2))))
    counts, edges = np.histogram(residuals, bins=n_bins)
    sorted_residuals = np.sort(residuals)
    theoretical = sps.norm.ppf((np.arange(1, n + 1) - 0.5) / n)

    def _graph(graph_id: str, graph_type: str, title_tr: str, spec: Dict) -> Dict:
        return {"id": graph_id, "type": graph_type, "title_tr": title_tr, "spec": spec}

    graphs = [
        _graph("residual_fitted", "residual_fitted", "Artık vs Uygun Değer", {
            "fitted": [{"x": float(f), "y": float(e)} for f, e in zip(fitted, residuals)],
            "ref_line": 0,
        }),
        _graph("residual_order", "residual_order", "Artıkların Sıra Diyagramı", {
            "points": [{"x": i + 1, "y": float(e)} for i, e in enumerate(residuals)],
            "ref_line": 0,
        }),
        # Artık histogramı ve artık Q-Q'su mevcut sözleşme tiplerini birebir
        # taklit eder: histogram {bins:[{start,end,count}]}, qq_plot
        # {points:[{theoretical,observed}]} (api/graphs.py to_ui_graph).
        _graph("residual_histogram", "histogram", "Artık Histogramı", {
            "bins": [{"start": float(edges[i]), "end": float(edges[i + 1]), "count": int(counts[i])}
                     for i in range(n_bins)],
            "n_bins": n_bins,
        }),
        _graph("residual_qq", "qq_plot", "Artık Normal Olasılık Grafiği", {
            "points": [{"theoretical": float(t), "observed": float(e)}
                       for t, e in zip(theoretical, sorted_residuals)],
        }),
    ]

    checks = _build_checks(
        n, n_raw, n_dropped, p, ad_stat, ad_p, dw, bp_stat, bp_p,
        f_stat, f_p, vifs,
    )
    significant = [row["terim"] for row in coefficient_rows[1:] if row["p"] < 0.05]
    model_sentence = "anlamlıdır" if f_p < 0.05 else "anlamlı değildir"
    f_text = "-" if f_stat is None else f"{f_stat:.4f}"
    paragraphs = [
        f"En küçük kareler regresyonu {n} gözlem ve {p} predikörle kuruldu. "
        f"Model F({p}, {df_error})={f_text} ve p={p_display(f_p)} ile istatistiksel olarak {model_sentence}. "
        f"R²={r2:.4f}: yanıt değişkenindeki toplam değişkenliğin %{100 * r2:.1f}'i model tarafından açıklanıyor. "
        f"Düzeltilmiş R²={r2_adj:.4f}, öngörü R²={r2_pred:.4f} ve artık standart sapması S={s:.4f}.",
        (
            "Yüzde 5 anlamlılık düzeyinde anlamlı predikörler: "
            + ", ".join(
                f"{row['terim']} (β={row['beta']:.4f}, p={p_display(row['p'])})"
                for row in coefficient_rows[1:] if row["p"] < 0.05
            )
            if significant else
            "Yüzde 5 anlamlılık düzeyinde anlamlı predikör bulunmadı; katsayılar pratikte yalnızca referans değerindedir."
        ),
    ]
    assumption_names = {
        "reg_normallik": "artık normalliği",
        "reg_baguszluk": "artık bağımsızlığı",
        "reg_esit_varyans": "eşit varyans",
        "reg_model_anlami": "model anlamlılığı",
        "reg_coklu_baginti": "çoklu bağlantı",
        "reg_veri_hacmi": "veri hacmi",
    }
    issues = [assumption_names[c.check] for c in checks if c.status != CHECK_STATUS_PASS]
    paragraphs.append(
        "Varsayım kontrollerinde belirgin sorun görülmedi; artık grafikleriyle birlikte yorumlanabilir."
        if not issues else
        "Dikkat edilmesi gereken noktalar: " + ", ".join(issues) + ". Sonuçlar artık grafikleri ve kontrol önerileriyle birlikte değerlendirilmelidir."
    )
    narrative = simple_narrative("REG-OLS", paragraphs, {
        "n": n, "p": p, "r2": r2, "r2_adj": r2_adj, "r2_pred": r2_pred,
        "s": s, "f": f_stat, "p_display": p_display(f_p), "significant": significant,
    })

    warnings: List[str] = []
    if n_dropped:
        warnings.append(f"{n_dropped} eksik/geçersiz satır regresyon öncesinde çıkarıldı.")
    if p < 2:
        warnings.append("Tek predikör kullanıldı; sonuç basit doğrusal regresyondur.")
    if n < 10 * (p + 1):
        warnings.append(f"Gözlem sayısı n={n}, önerilen {10 * (p + 1)} değerinin altında.")

    result = {
        "scalars": scalars,
        "tables": tables,
        "graphs": graphs,
        "warnings": warnings,
        "decision": None,
    }
    return finalize(result, "regression", y, checks, narrative)

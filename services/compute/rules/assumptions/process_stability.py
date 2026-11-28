"""Süreç kararlılığı (process_stability) kontrolü — Nelson ihlali.

SPC serisi üzerinde Nelson / Western Electric kural ihlali var mı diye bakar.
Analiz modülüne bağımlı olmaz, sadece düz bir seri alır (CL, UCL, LCL parametreleriyle).

Kaynak: docs/spec/spc/run-rules.md (Nelson/WE 8 kuralı).
"""

from __future__ import annotations

from typing import Optional

import numpy as np

from ..check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

NELSON_RULES_DEFAULT = [1, 2, 3, 4, 5, 6, 7, 8]


def _nelson_violations(
    points: np.ndarray,
    cl: float,
    ucl: float,
    lcl: float,
    sigma_within: float,
    rules: list[int],
) -> list[dict]:
    """Nelson kural ihlalleri (basit, determinant versiyon)."""

    n = len(points)
    violations: list[dict] = []

    sigma_1_upper = cl + sigma_within
    sigma_1_lower = cl - sigma_within
    sigma_2_upper = cl + 2.0 * sigma_within
    sigma_2_lower = cl - 2.0 * sigma_within

    centerline_rules = {2, 3, 4, 5, 6, 7, 8}

    for i in range(n):
        x = float(points[i])

        # Kural 1
        if 1 in rules and (x > ucl or x < lcl):
            violations.append({
                "rule": 1,
                "index": i,
                "severity": "critical",
                "message": (
                    f"Nokta {i + 1}: Tek nokta kontrol limitleri dışında "
                    f"({'üst' if x > ucl else 'alt'} taraf)."
                ),
            })
            continue  # K1 diğerleriyle birlikte değerlendirilir ama basitlik için devam et

        if not centerline_rules.intersection(rules):
            continue

        if 2 in rules and i >= 8:
            w = points[i - 8 : i + 1]
            if np.all(w > cl) or np.all(w < cl):
                violations.append({
                    "rule": 2,
                    "index": i,
                    "severity": "critical",
                    "message": (
                        f"Nokta {i + 1}: Son 9 nokta merkez çizgisinin aynı tarafında — "
                        "süreç merkezi kayması."
                    ),
                })

        if 3 in rules and i >= 5:
            w = points[i - 5 : i + 1]
            inc = bool(np.all(np.diff(w) > 0))
            dec = bool(np.all(np.diff(w) < 0))
            if inc or dec:
                violations.append({
                    "rule": 3,
                    "index": i,
                    "severity": "critical",
                    "message": (
                        f"Nokta {i + 1}: Son 6 nokta sürekli "
                        f"{'artan' if inc else 'azalan'} — sistematik trend."
                    ),
                })

        if 4 in rules and i >= 13:
            w = points[i - 13 : i + 1]
            signs = np.where(w > cl, 1, np.where(w < cl, -1, 0))
            if bool(np.all(signs != 0)) and bool(np.all(signs[:-1] != signs[1:])):
                violations.append({
                    "rule": 4,
                    "index": i,
                    "severity": "critical",
                    "message": (
                        "Nokta {i + 1}: Son 14 nokta merkez çizgisi etrafında alternatif — "
                        "aşırı kontrol / karışık süreçler."
                    ).format(i=i),
                })

        if 5 in rules and i >= 2:
            w = points[i - 2 : i + 1]
            if int(np.sum(w > sigma_2_upper)) >= 2:
                violations.append({
                    "rule": 5,
                    "index": i,
                    "severity": "warning",
                    "message": (
                        f"Nokta {i + 1}: Son 3 noktadan 2'si 2-sigma sınırı dışında (üst) — "
                        "erken kayma sinyali."
                    ),
                })
            elif int(np.sum(w < sigma_2_lower)) >= 2:
                violations.append({
                    "rule": 5,
                    "index": i,
                    "severity": "warning",
                    "message": (
                        f"Nokta {i + 1}: Son 3 noktadan 2'si 2-sigma sınırı dışında (alt) — "
                        "erken kayma sinyali."
                    ),
                })

        if 6 in rules and i >= 4:
            w = points[i - 4 : i + 1]
            if int(np.sum(w > sigma_1_upper)) >= 4:
                violations.append({
                    "rule": 6,
                    "index": i,
                    "severity": "warning",
                    "message": (
                        f"Nokta {i + 1}: Son 5 noktadan 4'ü 1-sigma sınırı dışında (üst) — "
                        "hafif kayma trendi."
                    ),
                })
            elif int(np.sum(w < sigma_1_lower)) >= 4:
                violations.append({
                    "rule": 6,
                    "index": i,
                    "severity": "warning",
                    "message": (
                        f"Nokta {i + 1}: Son 5 noktadan 4'ü 1-sigma sınırı dışında (alt) — "
                        "hafif kayma trendi."
                    ),
                })

        if 7 in rules and i >= 14:
            w = points[i - 14 : i + 1]
            if bool(np.all(np.abs(w - cl) <= sigma_within)):
                violations.append({
                    "rule": 7,
                    "index": i,
                    "severity": "warning",
                    "message": (
                        f"Nokta {i + 1}: Son 15 nokta 1-sigma bandı içinde — stratifikasyon / "
                        "aşırı kontrol."
                    ),
                })

        if 8 in rules and i >= 7:
            w = points[i - 7 : i + 1]
            if bool(np.all(np.abs(w - cl) > sigma_within)):
                violations.append({
                    "rule": 8,
                    "index": i,
                    "severity": "warning",
                    "message": (
                        f"Nokta {i + 1}: Son 8 nokta 1-sigma bandı dışında — bimodal dağılım / "
                        "iki süreç karışımı."
                    ),
                })

    return violations


def check_process_stability(
    values,
    cl: Optional[float] = None,
    ucl: Optional[float] = None,
    lcl: Optional[float] = None,
    sigma_within: Optional[float] = None,
    rules: Optional[list[int]] = None,
    *,
    violations_override: list[dict] | None = None,
) -> Check:
    """SPC serisinde Nelson kural ihlali var mı diye kontrol eder.

    Parameters
    ----------
    values:
        Zaman sıralı gözlem dizisi (NaN'ler çıkarıldıktan sonra).
    cl, ucl, lcl:
        Merkez ve kontrol sınırları. Verilmezse veriden (ortalama, ±3σ) hesaplanır.
    sigma_within:
        Alt-grubu içi sigma. Verilmezse örneklem std sapması kullanılır.
    rules:
        Aktif kural numaraları (1-8). Varsayılan tüm 8.

    Returns
    -------
    Check
        status: pass / warn / fail / na
    """

    try:
        arr = np.asarray(values, dtype=np.float64)
        arr = arr[np.isfinite(arr)]
        n = int(arr.shape[0])

        if n < 8:
            return Check(
                check="process_stability",
                status=CHECK_STATUS_NA,
                evidence={"test": "Nelson/WE run rules", "n": n},
                message_tr=f"Süreç kararlılığı testi için veri çok az (n={n}, en az 8).",
                remedy_tr="Daha fazla zaman sıralı gözlem toplayın.",
                weight=0,
            )

        if cl is None:
            cl = float(np.mean(arr))
        if sigma_within is None:
            sigma_within = float(np.std(arr, ddof=1)) if n > 1 else 0.0
        if ucl is None:
            ucl = cl + 3.0 * sigma_within
        if lcl is None:
            lcl = cl - 3.0 * sigma_within

        active_rules = rules if rules else list(NELSON_RULES_DEFAULT)

        if violations_override is not None:
            violations = violations_override
        else:
            violations = _nelson_violations(arr, cl, ucl, lcl, sigma_within, active_rules)

        critical = [v for v in violations if v["severity"] == "critical"]
        warnings = [v for v in violations if v["severity"] == "warning"]
        n_crit = len(critical)
        n_warn = len(warnings)

        if n_crit > 0:
            status = CHECK_STATUS_FAIL
            weight = 3
            rules_tr = ", ".join(f"K{v['rule']}" for v in critical[:5])
            msg = (
                f"Süreç KARARSIZ — {n_crit} kritik Nelson ihlali ({rules_tr})."
            )
            remedy = (
                "Süreç kararsız. Özel nedenleri araştırın, düzeltici eylem uygulayın ve "
                "kontrol kartını yeniden hesaplayın."
            )
        elif n_warn > 0:
            status = CHECK_STATUS_WARN
            weight = 2
            rules_tr = ", ".join(f"K{v['rule']}" for v in warnings[:5])
            msg = (
                f"Süreç kararlı ama {n_warn} uyarı seviyesinde Nelson sinyali ({rules_tr})."
            )
            remedy = "Uyarı sinyallerini izleyin; artarsa süreç durdurulup incelemeli."
        else:
            status = CHECK_STATUS_PASS
            weight = 1
            msg = f"Süreç kararlı — Nelson/WE kural ihlali yok (n={n})."
            remedy = "Süreç kararlı; analiz ve yeterlilik hesaplamalarına devam edilebilir."

        source = "dashboard" if violations_override is not None else "check"

        return Check(
            check="process_stability",
            status=status,
            evidence={
                "test": "Nelson/Western Electric run rules",
                "n": n,
                "cl": round(cl, 4),
                "ucl": round(ucl, 4),
                "lcl": round(lcl, 4),
                "sigma_within": round(sigma_within, 4),
                "rules_checked": active_rules,
                "violations": [
                    {
                        "rule": v["rule"],
                        "index": v["index"],
                        "severity": v["severity"],
                        "message_tr": v["message"],
                    }
                    for v in violations
                ],
                "critical_count": n_crit,
                "warning_count": n_warn,
                "process_stable": n_crit == 0,
                "source": source,
            },
            message_tr=msg,
            remedy_tr=remedy,
            weight=weight,
        )

    except Exception as exc:  # noqa: BLE001
        return Check(
            check="process_stability",
            status=CHECK_STATUS_NA,
            evidence={"error": type(exc).__name__, "message": str(exc)},
            message_tr="Süreç kararlılık kontrolü çalıştırılamadı.",
            remedy_tr="Girdi verisini kontrol edin.",
            weight=0,
        )

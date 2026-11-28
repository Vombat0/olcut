"""Ölçüt — Güven Kartı (report_card).

Ağırlıklı skor 0-100. Fail warn'dan daha ağır.
Durum eşikleri: 85+ → ok, 60-84 → caution, <60 → risk.
Tek bir fail varsa doğrudan risk (ağırlıktan bağımsız).

Önemli kural: ``na`` (uygulanamaz) kontroller **paydaya girmez**.
Hiçbir kontrol uygulanamazsa → score = None, status = "na".

summary_tr: tek paragraf, sade dil, en önemli 2-3 bulgu.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from rules.check import Check, CHECK_STATUS_FAIL, CHECK_STATUS_NA, CHECK_STATUS_PASS, CHECK_STATUS_WARN

# Skor eşikleri
SCORE_OK = 85.0
SCORE_CAUTION = 60.0

# Ağırlık bazlı maks puan (her kontrol weight×10)
MAX_POINTS_PER_WEIGHT = 10.0

# Geçerli durum değerleri (şema uyumluluğu için not: AnalysisResult.json
# report_card.status şu anda ["ok","caution","risk"]; "na" eklenmesi
# gereken bir şema değişikliğidir — bkz. teslim notu).
STATUS_OK = "ok"
STATUS_CAUTION = "caution"
STATUS_RISK = "risk"
STATUS_NA = "na"


@dataclass
class ReportCard:
    status: str  # "ok" | "caution" | "risk" | "na"
    score: float | None  # 0-100, None olduğunda uygulanabilir kontrol yok
    summary_tr: str
    details: dict = field(default_factory=dict)
    counts: dict = field(default_factory=dict)  # {"pass": int, "warn": int, "fail": int, "na": int}
    applicable_checks: int = 0
    skipped_checks: int = 0


def compute_score(checks: list[Check]) -> tuple[float | None, dict]:
    """Ağırlıklı skoru hesapla.

    ``na`` kontroller hem ``total_possible`` hem ``earned`` dışında bırakılır;
    skoru etkilemez. Uygulanabilir kontrol yoksa score = None döner.

    Dönüş: (score_0_100 | None, detail_dict)
    """

    total_possible = 0.0
    earned = 0.0
    per_check: list[dict] = []
    n_applicable = 0
    n_skipped = 0

    for c in checks:
        w = max(0, min(3, int(c.weight)))
        max_pts = w * MAX_POINTS_PER_WEIGHT

        if c.status == CHECK_STATUS_NA:
            # Uygulanamaz → paydaya girmez, puan vermez.
            n_skipped += 1
            per_check.append(
                {
                    "check": c.check,
                    "status": c.status,
                    "weight": w,
                    "max_points": 0.0,
                    "earned_points": 0.0,
                    "applicable": False,
                    "message_tr": c.message_tr,
                }
            )
            continue

        n_applicable += 1
        total_possible += max_pts

        if c.status == CHECK_STATUS_PASS:
            pts = max_pts
        elif c.status == CHECK_STATUS_WARN:
            pts = max_pts * 0.5
        else:
            # fail → 0 puan
            pts = 0.0

        earned += pts
        per_check.append(
            {
                "check": c.check,
                "status": c.status,
                "weight": w,
                "max_points": max_pts,
                "earned_points": round(pts, 2),
                "applicable": True,
                "message_tr": c.message_tr,
            }
        )

    if total_possible == 0:
        # Hiç uygulanabilir kontrol yok.
        score: float | None = None
    else:
        score = round(earned / total_possible * 100.0, 2)

    detail = {
        "score": score,
        "total_possible_points": round(total_possible, 2),
        "earned_points": round(earned, 2),
        "applicable_checks": n_applicable,
        "skipped_checks": n_skipped,
        "per_check": per_check,
    }
    return score, detail


def determine_status(score: float | None, checks: list[Check]) -> str:
    """Durumu belirle. Tek bir fail → risk (ağırlıktan bağımsız).

    Uygulanabilir kontrol yoksa → "na".
    """

    has_fail = any(c.status == CHECK_STATUS_FAIL for c in checks)
    if has_fail:
        return STATUS_RISK
    if score is None:
        return STATUS_NA
    if score >= SCORE_OK:
        return STATUS_OK
    if score >= SCORE_CAUTION:
        return STATUS_CAUTION
    return STATUS_RISK


def _non_empty(parts: list[str]) -> list[str]:
    return [p for p in parts if p and p.strip()]


def _dedupe(messages: list[str]) -> list[str]:
    """Metin bazlı tekilleştir: aynı stripped metni ikinci kez eklemez."""
    seen, out = set(), []
    for m in messages:
        key = m.strip()
        if key and key not in seen:
            seen.add(key)
            out.append(m)
    return out


def build_summary(checks: list[Check], score: float | None, status: str) -> str:
    """Tek paragrafik, sade Türkçe özet. En önemli 2-3 bulgu."""

    fails = [c for c in checks if c.status == CHECK_STATUS_FAIL]
    warns = [c for c in checks if c.status == CHECK_STATUS_WARN]
    nas = [c for c in checks if c.status == CHECK_STATUS_NA]

    na_note = (
        f"{len(nas)} kontrol uygulanamadı (veri veya analiz tipi nedeniyle)."
        if nas
        else ""
    )

    # Uygulanamaz kontrol yoksa özel metin.
    if status == STATUS_NA:
        return " ".join(
            _non_empty(
                [
                    "Bu veri kümesiyle varsayım kontrolü yapılamadı. "
                    "Sonucu yorumlarken dikkatli olun ve veri setini gözden geçirin.",
                    na_note,
                ]
            )
        )

    # Önce fail'leri sırala (weight azalan).
    fails_sorted = sorted(fails, key=lambda c: c.weight, reverse=True)
    warns_sorted = sorted(warns, key=lambda c: c.weight, reverse=True)

    parts: list[str] = []

    if status == STATUS_RISK:
        intro = "Sonuç güvenli DEĞİL."
        parts.append(intro)
        top = []
        for c in fails_sorted[:2]:
            top.append(c.message_tr)
        for c in warns_sorted[: max(0, 2 - len(top))]:
            top.append(c.message_tr)
        top = _dedupe(top)
        if top:
            parts.append(" ".join(top))
        parts.append("Kritik bulgular giderilmeden sonuca güvenmeyin.")
        # Uyarının zaten top içinde olduğundan (max 2 mesajlı toplamda),
        # tekrar eklemeyi engelle.
        if warns_sorted:
            warn0_tr = warns_sorted[0].message_tr
            if not any(w == warn0_tr for w in top):
                parts.append(warn0_tr.lower())
        parts.append(na_note)
        return " ".join(_non_empty(parts))

    if status == STATUS_CAUTION:
        parts.append("Sonuç genellikle güvenli ama dikkat gerektiren bulgular var.")
        top = []
        for c in warns_sorted[:2]:
            top.append(c.message_tr)
        if top:
            parts.append(" ".join(top))
        parts.append("İşleme devam edilebilir, ancak yukarıdaki uyarıları gözden geçirin.")
        parts.append(na_note)
        return " ".join(_non_empty(parts))

    # status == STATUS_OK
    if warns:
        parts.append("Sonuç genel olarak güvenilir.")
        parts.append(warns[0].message_tr)
        parts.append("Bu uyarıyı gözden geçirmeniz önerilir.")
    elif not fails and not warns:
        parts.append("Sonuç güvenilir. Tüm varsayım kontrolleri geçti; herhangi bir uyarı yok.")
    else:
        parts.append("Sonuç güvenilir.")

    # Şeffaflık: uygulanamayan kontrolden bahset.
    parts.append(na_note)

    return " ".join(_non_empty(parts))


def build_report_card(checks: list[Check]) -> ReportCard:
    """Kontrol listesinden Güven Kartı oluşturur."""

    score, detail = compute_score(checks)
    status = determine_status(score, checks)
    summary_tr = build_summary(checks, score, status)

    counts = {
        "pass": sum(1 for c in checks if c.status == CHECK_STATUS_PASS),
        "warn": sum(1 for c in checks if c.status == CHECK_STATUS_WARN),
        "fail": sum(1 for c in checks if c.status == CHECK_STATUS_FAIL),
        "na": sum(1 for c in checks if c.status == CHECK_STATUS_NA),
    }
    applicable_checks = detail["applicable_checks"]
    skipped_checks = detail["skipped_checks"]

    return ReportCard(
        status=status,
        score=score,
        summary_tr=summary_tr,
        details={
            "score": score,
            "status": status,
            "thresholds": {
                "ok": SCORE_OK,
                "caution": SCORE_CAUTION,
                "risk": "< " + str(SCORE_CAUTION),
                "na": "uygulanabilir kontrol yok",
            },
            "single_fail_means_risk": True,
            "counts": counts,
            "applicable_checks": applicable_checks,
            "skipped_checks": skipped_checks,
            "per_check": detail["per_check"],
        },
        counts=counts,
        applicable_checks=applicable_checks,
        skipped_checks=skipped_checks,
    )

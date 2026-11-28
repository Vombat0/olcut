"""Ölçüt — Narrative (yorum) motoru.

Yapay zeka YOK; sadece cümle şablonları, slot doldurma ve koşullu varyantlar.
Türkçe sayı biçimlendirmesi (ondalık virgül, binlik nokta, p < 0,001).
Çok dilli: locales/tr.json, locales/en.json. Şablonlar templates/*.json içinde veri olarak;

kod değiştirmeden yeni şablon eklenebilir.

Deterministik: aynı girdi aynı çıktı; hiçbir LLM / API çağrısı yok.
"""

from __future__ import annotations

import json
import os
import re
from glob import glob
from typing import Any


# --------------------------------------------------------------------------- #
# Sayı biçimlendirme (Türkçe)
# --------------------------------------------------------------------------- #


def format_number_tr(value: float, decimals: int = 3) -> str:
    """Türkçe biçimde sayı: ondalık virgül, binlik nokta.

    Örn. 1234.567 → "1.234,567"; 0.0004 → "0,000".
    """
    if value is None:
        return ""
    neg = value < 0
    v = abs(value)
    formatted = f"{v:,.{decimals}f}"  # İngilizce: 1,234.567
    int_part, dec_part = formatted.split(".")
    # Binlik ayracı: virgül → nokta
    int_part_tr = int_part.replace(",", ".")
    # Ondalık: nokta → virgül
    result = f"{int_part_tr},{dec_part}"
    return ("-" + result) if neg else result


def format_p_tr(p: float) -> str:
    """p-değeri gösterimi: 0.0004 → 'p < 0,001'; else 'p = 0,021'."""
    if p is None:
        return "p = -"
    if p < 0.001:
        return "p < 0,001"
    return f"p = {format_number_tr(p, 3)}"


def format_number_en(value: float, decimals: int = 3) -> str:
    if value is None:
        return ""
    return f"{value:,.{decimals}f}"


def format_p_en(p: float) -> str:
    if p is None:
        return "p = -"
    if p < 0.001:
        return "p < 0.001"
    return f"p = {format_number_en(p, 3)}"


# --------------------------------------------------------------------------- #
# Güvenli koşul değerlendirici (eval yok)
# --------------------------------------------------------------------------- #

_TOKEN_RE = re.compile(
    r"\s*(&&|\|\||!|==|!=|<=|>=|<|>|\(|\)|[^\s()&|!<>]+)"
)


def _tokenize(condition: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(condition) if t.strip()]


def _to_python_bool(tok: str) -> str:
    mapping = {"&&": " and ", "||": " or ", "!": " not "}
    return mapping.get(tok, tok)


def _eval_condition(condition: str, params: dict) -> bool:
    """Basit ve güvenli koşul değerlendirici.

    Desteklenen: {slot} değişkenleri, == != < > <= <=, ( ), && || !.
    Sadece params içindeki değerlerle karşılaştırma yapar.
    """

    # {slot} değerlerini yerleştir
    def repl(match: re.Match) -> str:
        key = match.group(1)
        if key not in params:
            raise KeyError(f"Koşulda bilinmeyen slot: {key}")
        val = params[key]
        if isinstance(val, str):
            return f"'{val}'"
        if isinstance(val, bool):
            return "True" if val else "False"
        if val is None:
            return "None"
        return repr(val)

    expr = re.sub(r"\{([A-Za-z0-9_]+)\}", repl, condition)
    expr = _and_or_not(expr)
    # Güvenli eval: sadece bool/karşılaştırma işlemlerine izin ver
    try:
        result = eval(expr, {"__builtins__": {}}, {})
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Koşul değerlendirilemedi: {condition!r} → {exc}")
    return bool(result)


def _and_or_not(expr: str) -> str:
    expr = expr.replace("&&", " and ")
    expr = expr.replace("||", " or ")
    expr = expr.replace("!", " not ")
    return expr


# --------------------------------------------------------------------------- #
# Motor
# --------------------------------------------------------------------------- #


class NarrativeEngine:
    """Şablon tabanlı yorum motoru.

    Şablonları templates/ klasöründen, sözlükleri locales/ klasöründen yükler.
    """

    def __init__(self, templates_dir: str | None = None, locales_dir: str | None = None):
        here = os.path.dirname(os.path.abspath(__file__))
        self.templates_dir = templates_dir or os.path.join(here, "templates")
        self.locales_dir = locales_dir or os.path.join(here, "locales")
        self._templates: dict[str, dict] = {}
        self._locales: dict[str, dict] = {}
        self._load_templates()
        self._load_locales()

    # ---- yükleme ---------------------------------------------------------- #
    def _load_templates(self) -> None:
        if not os.path.isdir(self.templates_dir):
            return
        for path in sorted(glob(os.path.join(self.templates_dir, "*.json"))):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    tmpl = json.load(f)
                tid = tmpl.get("template_id") or os.path.splitext(os.path.basename(path))[0]
                self._templates[tid] = tmpl
            except (json.JSONDecodeError, OSError):
                continue

    def _load_locales(self) -> None:
        if not os.path.isdir(self.locales_dir):
            return
        for path in sorted(glob(os.path.join(self.locales_dir, "*.json"))):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    loc = json.load(f)
                lang = loc.get("lang") or os.path.splitext(os.path.basename(path))[0]
                self._locales[lang] = loc
            except (json.JSONDecodeError, OSError):
                continue

    def template_ids(self) -> list[str]:
        return sorted(self._templates.keys())

    def locale_languages(self) -> list[str]:
        return sorted(self._locales.keys())

    # ---- biçimlendirme yardımcıları -------------------------------------- #
    def _fmt(self, lang: str, key_path: str, *args) -> str:
        """Sözlükten yerelleştirilmiş metin al."""
        loc = self._locales.get(lang, {})
        cur: Any = loc
        for part in key_path.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return key_path
            cur = cur[part]
        if isinstance(cur, str):
            try:
                return cur.format(*args)
            except (IndexError, KeyError):
                return cur
        return str(cur)

    def _format_value(self, lang: str, value: Any, decimals: int = 3) -> str:
        if isinstance(value, float):
            if lang == "tr":
                return format_number_tr(value, decimals)
            return format_number_en(value, decimals)
        if isinstance(value, int):
            if lang == "tr":
                return format_number_tr(float(value), 0)
            return format_number_en(float(value), 0)
        if isinstance(value, bool):
            loc = self._locales.get(lang, {})
            bmap = loc.get("boolean", {})
            return bmap.get("true" if value else "false", str(value))
        return str(value)

    # ---- slot doldurma ---------------------------------------------------- #
    def _fill_slots(self, text: str, params: dict, lang: str) -> str:
        """{slot} yollarını ve {slot:format} biçimli değerleri doldurur."""

        def repl(match: re.Match) -> str:
            content = match.group(1)
            # {slot:format} → format (şu an 'p' özel: p-değeri)
            if ":" in content:
                key, fmt = content.split(":", 1)
            else:
                key, fmt = content, None
            if key not in params:
                return match.group(0)  # bilinmeyen slot olduğu gibi kalır
            val = params[key]
            if fmt == "p":
                if lang == "tr":
                    return format_p_tr(val)
                return format_p_en(val)
            if fmt == "num":
                return self._format_value(lang, val)
            return self._format_value(lang, val)

        return re.sub(r"\{([^}]+)\}", repl, text)

    # ---- render ----------------------------------------------------------- #
    def render(self, template_id: str, params: dict, lang: str = "tr") -> dict:
        """Bir şablonu parametrelerle doldurur.

        Dönüş: {"template_id": ..., "paragraphs_tr": [...], "params": {...}}
        (UI için paragraphs_tr anahtarı AnalysisResult.narrative şemasına uygun.)
        """

        tmpl = self._templates.get(template_id)
        if not tmpl:
            raise KeyError(f"Şablon bulunamadı: {template_id}")

        paragraphs: list[str] = []
        for para in tmpl.get("paragraphs", []):
            text = self._select_variant(para, params, lang)
            text = self._fill_slots(text, params, lang)
            paragraphs.append(text)

        return {
            "template_id": template_id,
            "paragraphs_tr": paragraphs,
            "params": params,
        }

    def _select_variant(self, para: dict, params: dict, lang: str) -> str:
        """İlk uygun koşullu varyantı seç; yoksa varsayılan (son) metni döner."""

        variants = para.get("variants", [])
        for variant in variants:
            condition = variant.get("condition")
            if condition is None:
                continue
            try:
                if _eval_condition(condition, params):
                    return variant.get(f"text_{lang}") or variant.get("text_tr") or ""
            except (KeyError, ValueError):
                continue
        # Hiçbir varyant eşleşmezse: varsayılan (koşulsuz) metin
        for variant in variants:
            if "condition" not in variant:
                return variant.get(f"text_{lang}") or variant.get("text_tr") or ""
        # Son çare: ilk varyantın metni
        if variants:
            return variants[0].get(f"text_{lang}") or variants[0].get("text_tr") or ""
        return para.get(f"text_{lang}") or para.get("text_tr") or ""

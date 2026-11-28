"""Ölçüt — Veri Katmanı: Dosya Okuma Modülü

CSV, XLSX ve TSV dosyaları için otomatik karakter kodlama ve ayırıcı algılama.
Türkçe Excel formatları (noktalı virgül ayırıcı, virgül ondalık, cp1254) desteklenir.
Dosya boyutu ve bütüncülği kontrolleri yapılır.

Tip çıkarımı için types.modülden clean_turkish_number kullanır.
"""

import os
import logging
from typing import Optional, Tuple, List, Dict, Any

import pandas as pd
import numpy as np

from .types import clean_turkish_number

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB


def detect_encoding(file_path: str) -> str:
    """Dosya kodunu otomatically algıla.

    Sıra: utf-8 → utf-8-sig → cp1254 → latin-1
    UTF-8 dene önce, BOM varsa utf-8-sig algılama.
    """
    # 1) utf-8 dene (plain, BOM olmadan)
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            f.read(1024)
        # BOM kontrolü: sıfır byte'lar varsa utf-8-sig döndür
        with open(file_path, "rb") as f:
            start = f.read(3)
        if start[:3] == b"\xef\xbb\xbf":
            return "utf-8-sig"
        return "utf-8"
    except (UnicodeDecodeError, UnicodeError):
        pass

    # 2) utf-8-sig dene (BOM varsa)
    try:
        with open(file_path, "r", encoding="utf-8-sig") as f:
            f.read(1024)
        return "utf-8-sig"
    except (UnicodeDecodeError, UnicodeError):
        pass

    # 3) cp1254 (Turkish Windows) dene
    try:
        with open(file_path, "r", encoding="cp1254") as f:
            f.read(1024)
        return "cp1254"
    except (UnicodeDecodeError, UnicodeError):
        pass

    # 4) latin-1 dene (her şeyi kabul eder, son çare)
    try:
        with open(file_path, "r", encoding="latin-1") as f:
            f.read(1024)
        return "latin-1"
    except (UnicodeDecodeError, UnicodeError):
        pass

    raise UnicodeDecodeError("Dosya kodlaması algılanamadı")


def detect_delimiter(file_path: str, encoding: str) -> str:
    """Dosya ayırıcıyı (delimiter) otomatik algıla.

    CSV için: çizgi, noktalı virgül, tab
    Önceki satırdaki en yaygın ayırıcıyı seçer.
    """
    with open(file_path, "r", encoding=encoding) as f:
        first_line = f.readline()

    # Önceki satırdaki karakter frekanslarını say
    comma_count = first_line.count(",")
    semicolon_count = first_line.count(";")
    tab_count = first_line.count("\t")

    counts: Dict[str, int] = {
        ",": comma_count,
        ";": semicolon_count,
        "\t": tab_count,
    }

    # Tablolar genellikle tab ile ayırılır
    if "\t" in first_line and tab_count > 0:
        return "\t"

    # Noktalı virgül CSV'lerde sık kullanılır, özellikle Türkçe Excel'de
    if ";" in first_line and semicolon_count > comma_count:
        return ";"

    # Varsayılan Virgül
    return ","


def detect_decimal_separator(values: List[str], encoding: str) -> str:
    """Bir kolonda ondalık ayırıcısını algıla.

    Türkçe: "1.234,56" → virgül ondalık
    İngilizce: "1,234.56" → nokta ondalık
    Belirsizlik varsa çoğunluk kuralı.
    """
    if not values:
        return ","

    dot_count = 0
    comma_count = 0

    for v in values:
        v = v.strip()
        if not v:
            continue
        if "," in v and "." in v:
            # Hem nokta hem virgül var - hangisi more freq?
            if v.count(",") > v.count("."):
                comma_count += 1
            else:
                dot_count += 1
        elif "," in v:
            comma_count += 1
        elif "." in v:
            dot_count += 1

    if comma_count > dot_count:
        return ","
    return "."


def read_csv_file(file_path: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """CSV dosyasını oku, kodlama ve ayırıcıyı otomatik algıla.

    Returns:
        (DataFrame, bilgi sözlüğü)
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Dosya bulunamadı: {file_path}")

    dosya_boyutu = os.path.getsize(file_path)
    if dosya_boyutu > MAX_FILE_SIZE:
        raise ValueError(f"Dosya çok büyük (>{MAX_FILE_SIZE // (1024*1024)} MB): {file_path}")

    encoding = detect_encoding(file_path)
    delimiter = detect_delimiter(file_path, encoding)

    # Pandas ile oku
    df = pd.read_csv(
        file_path,
        encoding=encoding,
        sep=delimiter,
        dtype=str,  # Tümünü string olarak oku, tipleri types.py belirleyecek
        on_bad_lines="warn",
        engine="python",
    )

    info = {
        "encoding": encoding,
        "delimiter": delimiter,
        "file_size": dosya_boyutu,
        "rows": len(df),
        "columns": len(df.columns),
    }

    return df, info


def read_xlsx_file(
    file_path: str, sheet_name: Optional[str] = None
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """XLSX dosyasını oku, sayfa seçimi desteklenir.

    Returns:
        (DataFrame, bilgi sözlüğü)
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Dosya bulunamadı: {file_path}")

    dosya_boyutu = os.path.getsize(file_path)
    if dosya_boyutu > MAX_FILE_SIZE:
        raise ValueError(f"Dosya çok büyük (>{MAX_FILE_SIZE // (1024*1024)} MB): {file_path}")

    # Sayfa belirtilmemişsa tüm sayfaları tara
    if sheet_name is None:
        # openpyxl ile sayfaları listele
        import openpyxl

        wb = openpyxl.load_workbook(file_path, read_only=True)
        sheet_names = wb.sheetnames

        if len(sheet_names) == 1:
            sheet_name = sheet_names[0]
            logger.info(f"Tek sayfa bulundu: {sheet_name}")
        else:
            # Varsayılan olarak ilk sayfayı kullan
            sheet_name = sheet_names[0]
            logger.info(f"Varsayılan sayfa seçildi: {sheet_name}")

        wb.close()

    # Pandas ile oku
    df = pd.read_excel(
        file_path,
        sheet_name=sheet_name,
        dtype=str,  # Tümünü string olarak oku
    )

    info = {
        "encoding": "utf-8-sig",
        "delimiter": ",",
        "file_size": dosya_boyutu,
        "rows": len(df),
        "columns": len(df.columns),
        "sheet_name": sheet_name,
    }

    return df, info


def read_tsv_file(file_path: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """TSV dosyasını oku (tablod ayırıcı ile).

    Returns:
        (DataFrame, bilgi sözlüğü)
    """
    return read_csv_file(file_path)


def detect_file_type(file_path: str) -> str:
    """Dosya türünü uzantıyla belirle."""
    lower = file_path.lower()
    if lower.endswith(".csv"):
        return "csv"
    elif lower.endswith(".xlsx") or lower.endswith(".xls"):
        return "xlsx"
    elif lower.endswith(".tsv"):
        return "tsv"
    else:
        # Uzantı kontrolü olmadan içeriği dene
        return "csv"


def read_file(file_path: str, sheet_name: Optional[str] = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Dosyayı otomatically algılama ve oku.

    Args:
        file_path: Dosya yolu
        sheet_name: XLSX için sayfa ismi (opsiyonel)

    Returns:
        (DataFrame, bilgi sözlüğü)
    """
    file_type = detect_file_type(file_path)

    if file_type == "csv":
        return read_csv_file(file_path)
    elif file_type == "xlsx":
        return read_xlsx_file(file_path, sheet_name)
    elif file_type == "tsv":
        return read_tsv_file(file_path)
    else:
        raise ValueError(f"Bilinmeyen dosya türü: {file_path}. Desteklenen: .csv, .xlsx, .tsv")


# Test için basit main
if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Kullanım: python ingest.py <dosya_yolu> [sheet_name]")
        sys.exit(1)

    dosya_yolu = sys.argv[1]
    sheet = sys.argv[2] if len(sys.argv) > 2 else None

    try:
        df, info = read_file(dosya_yolu, sheet)
        print(f"✓ Dosya başarıyla okundu")
        print(f"  Satırlar: {info['rows']}")
        print(f"  Sütunlar: {info['columns']}")
        print(f"  Kodlama: {info['encoding']}")
        print(f"  Ayırıcı: {repr(info['delimiter'])}")
        print("\nİlk 5 satır:")
        print(df.head())
    except Exception as e:
        print(f"✗ Hata: {e}")
        sys.exit(1)
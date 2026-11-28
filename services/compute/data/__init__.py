"""Ölçüt — Veri Katmanı: Modül Paketi

Temiz veri işleme, tip çıkarımı ve dosya okuma fonksiyonları.
"""

from data.ingest import (
    read_file,
    read_csv_file,
    read_xlsx_file,
    read_tsv_file,
    detect_encoding,
    detect_delimiter,
    detect_file_type,
    detect_decimal_separator,
)

from data.types import (
    infer_type_from_values,
    Column,
    clean_turkish_number,
)

from data.dataset import (
    Dataset,
    Column as Col,
    from_pandas_df,
)

__all__ = [
    "read_file",
    "read_csv_file",
    "read_xlsx_file",
    "read_tsv_file",
    "detect_encoding",
    "detect_delimiter",
    "detect_file_type",
    "detect_decimal_separator",
    "infer_type_from_values",
    "Column",
    "clean_turkish_number",
    "Dataset",
    "from_pandas_df",
]
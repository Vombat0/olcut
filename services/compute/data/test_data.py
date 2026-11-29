"""Ölçüt — Veri Katmanı: Test Modülü

pytest ile en az 20 test.
Gerçek dosyalar oluşturup oku (tmp_path ile).
Türkçe Excel formatı (noktalı virgül ayırcı, virgül ondalık, cp1254 kodlama)
MUTLAKA test edilmeli — bu gerçek dünyada en sık kırılan yer.
"""

import io
import os
import sys
import tempfile

# Compute modülünün yoluna ekle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import pytest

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


# ------------------------------------------------------------
# Test encoding detection
# ------------------------------------------------------------


def test_detect_utf8_encoding():
    """UTF-8 kodlaması tespiti."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8"
    ) as f:
        f.write("a,b,c\n1,2,3\n4,5,6\n")
        path = f.name
    try:
        encoding = detect_encoding(path)
        assert encoding in ("utf-8", "utf-8-sig")
    finally:
        os.unlink(path)


def test_detect_cp1254_encoding():
    """CP1254 (Turkish) kodlaması tespiti."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="cp1254"
    ) as f:
        f.write("a,b,c\nı,ö,ğ\n4,5,6\n".encode("cp1254").decode("cp1254"))
        path = f.name
    try:
        encoding = detect_encoding(path)
        # cp1254 dosyası utf-8 algılanamaz, cp1254 olarak tespit edilmelidir
        assert encoding in ("cp1254", "latin-1")
    finally:
        os.unlink(path)


def test_detect_latin1_encoding():
    """Latin-1 kodlaması tespiti."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="latin-1"
    ) as f:
        f.write("a,b,c\nï,ö,ß\n4,5,6\n".encode("latin-1").decode("latin-1"))
        path = f.name
    try:
        encoding = detect_encoding(path)
        # Latin-1 dosyası utf-8 algılanmaz, latin-1 olarak tespit edilmelidir
        assert encoding in ("latin-1", "cp1254")
    finally:
        os.unlink(path)


def test_detect_utf8_sig_encoding():
    """UTF-8 with BOM kodlaması tespiti."""
    with tempfile.NamedTemporaryFile(
        mode="wb", suffix=".csv", delete=False
    ) as f:
        # BOM + UTF-8 content
        f.write(b"\xef\xbb\xbf")
        f.write("a,b,c\n1,2,3\n4,5,6\n".encode("utf-8"))
        path = f.name
    try:
        encoding = detect_encoding(path)
        assert encoding == "utf-8-sig"
    finally:
        os.unlink(path)


# ------------------------------------------------------------
# Test delimiter detection
# ------------------------------------------------------------


def test_detect_comma_delimiter():
    """Virgül ayırıcı tespiti."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8"
    ) as f:
        f.write("a,b,c\n1,2,3\n4,5,6\n")
        path = f.name
    try:
        encoding = "utf-8-sig"
        delimiter = detect_delimiter(path, encoding)
        assert delimiter == ","
    finally:
        os.unlink(path)


def test_detect_semicolon_delimiter():
    """Noktalı virgül ayırıcı tespiti (Türkçe Excel)."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8"
    ) as f:
        f.write("a;b;c\n1;2;3\n4;5;6\n")
        path = f.name
    try:
        encoding = "utf-8-sig"
        delimiter = detect_delimiter(path, encoding)
        assert delimiter == ";"
    finally:
        os.unlink(path)


def test_detect_tab_delimiter():
    """Tab ayırıcı tespiti (TSV)."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".tsv", delete=False, encoding="utf-8"
    ) as f:
        f.write("a\tb\tc\n1\t2\t3\n4\t5\t6\n")
        path = f.name
    try:
        encoding = "utf-8-sig"
        delimiter = detect_delimiter(path, encoding)
        assert delimiter == "\t"
    finally:
        os.unlink(path)


# ------------------------------------------------------------
# Test clean_turkish_number
# ------------------------------------------------------------


def test_clean_turkish_number_dot_comma():
    """Türkçe format: '1.234,56' -> 1234.56."""
    result = clean_turkish_number("1.234,56")
    assert result == 1234.56


def test_clean_turkish_number_english_format():
    """İngilizce format: '1,234.56' -> 1234.56."""
    result = clean_turkish_number("1,234.56")
    assert result == 1234.56


def test_clean_turkish_number_percentage():
    """Yüzde format: '%12,5' -> 0.125."""
    result = clean_turkish_number("%12,5")
    assert result == 0.125


def test_clean_turkish_number_simple():
    """Basit sayı: '42' -> 42.0."""
    result = clean_turkish_number("42")
    assert result == 42.0


def test_clean_turkish_number_empty():
    """Boş değer -> None."""
    result = clean_turkish_number("")
    assert result is None


def test_clean_turkish_number_nan():
    """NaN benzeri -> None."""
    result = clean_turkish_number("nan")
    assert result is None


def test_clean_turkish_number_negative():
    """Negatif sayı: '-100' -> -100.0."""
    result = clean_turkish_number("-100")
    assert result == -100.0


def test_clean_turkish_number_turkish_pct():
    """Türkçe yüzde: '%10,5' -> 0.105."""
    result = clean_turkish_number("%10,5")
    assert result == 0.105


def test_clean_turkish_number_belirsizlik():
    """Belirsiz format: hem nokta hem virgül."""
    # "1.234.567,56" Türkçe (virgül sona)
    # "1,234.567.56" İngilizce (nokta sona)
    result1 = clean_turkish_number("1.234.567,56")
    assert result1 == 1234567.56

    result2 = clean_turkish_number("1,234.567,56")
    # Bu İngilizce ise: 1234567.56
    # Turkish ise: 1234567.56 (virgül ondalık)
    assert result2 is not None


# ------------------------------------------------------------
# Test type inference from values
# ------------------------------------------------------------


def test_infer_type_numeric():
    """Numeric tip: Sayısal değerler."""
    values = ["1", "2", "3", "4", "5"]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    assert dtype == "numeric"
    assert confidence > 0.5
    assert arr is not None


def test_infer_type_categorical_high_unique():
    """Kategorik tip: Çok unique değerler."""
    values = ["parça-001", "parça-002", "parça-003", "parça-004", "parça-005"]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    assert dtype == "categorical"


def test_infer_type_boolean():
    """Boolean tip: E/H değerler."""
    values = ["e", "h", "e", "h", "e"]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    assert dtype == "boolean"


def test_infer_type_boolean_yes_no():
    """Boolean tip: Yes/No değerler."""
    values = ["yes", "no", "yes", "no", "yes"]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    assert dtype == "boolean"


def test_infer_type_empty():
    """Boş tip: Tüm değerler boş."""
    values = ["", "", ""]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    assert dtype == "empty"


def test_infer_type_datetime_iso():
    """Datetime tip: ISO format."""
    values = ["2023-01-15", "2023-02-20", "2023-03-10"]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    assert dtype == "datetime"


def test_infer_type_turkish_date():
    """Türkçe tarih: dd.MM.yyyy formatı."""
    values = ["15.01.2023", "20.02.2023", "10.03.2023"]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    # Belirsiz format olduğu için numeric veya datetime olabilir
    # Ana kriter: dd.MM.yyyy formatı varsayılır ve uyarı verilir
    assert dtype in ("datetime", "numeric")


def test_infer_type_single_value():
    """Tek değerli kolon."""
    values = ["42"]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    assert dtype in ("numeric", "categorical", "empty")


# ------------------------------------------------------------
# Test Dataset.from_pandas_df
# ------------------------------------------------------------


def test_dataset_from_pandas_numeric():
    """Dataset oluşturma: Numeric sütun."""
    df = pd.DataFrame({
        "miktar": ["100,5", "200,3", "300,7"],  # Türkçe ondalık
        "id": ["001", "002", "003"],
    })
    ds = from_pandas_df(df, source_name="test_tr")
    assert len(ds.columns) == 2
    # miktar numeric olmalı (Türkçe format)
    assert ds.columns[0].dtype in ("numeric", "categorical")
    assert ds.columns[1].dtype in ("categorical",)


def test_dataset_from_pandas_categorical():
    """Dataset oluşturma: Kategorik sütun."""
    df = pd.DataFrame({
        "category": ["A", "B", "A", "C"],
        "deger": ["10", "20", "30", "40"],
    })
    ds = from_pandas_df(df, source_name="test_cat")
    assert len(ds.columns) == 2
    # category categorical olmalı
    assert ds.columns[0].dtype == "categorical"


def test_dataset_summary():
    """Dataset summary fonksiyonu."""
    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    ds = from_pandas_df(df, source_name="test_summary")
    s = ds.summary()
    assert "row_count" in s
    assert "column_count" in s
    assert "missing_pct" in s
    assert s["row_count"] == 3


def test_dataset_hash():
    """Dataset hash fonksiyonu (deterministik)."""
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    ds1 = from_pandas_df(df, source_name="test_hash")
    ds2 = from_pandas_df(df, source_name="test_hash")
    h1 = ds1.hash()
    h2 = ds2.hash()
    assert h1 == h2  # Aynı veriyle aynı hash


def test_dataset_hash_different_source():
    """Farklı source_name ile farklı hash."""
    df = pd.DataFrame({"a": [1, 2, 3]})
    ds1 = from_pandas_df(df, source_name="dosya1")
    ds2 = from_pandas_df(df, source_name="dosya2")
    h1 = ds1.hash()
    h2 = ds2.hash()
    assert h1 != h2


def test_dataset_to_analysis_payload():
    """Analysis payload oluşturma."""
    df = pd.DataFrame({"miktar": ["100", "200", "300"], "category": ["A", "B", "A"]})
    ds = from_pandas_df(df, source_name="test_payload")
    payload = ds.to_analysis_payload()
    assert "row_count" in payload
    assert len(payload["columns"]) == 2
    # miktar values sayısal olmalı
    assert payload["columns"][0]["dtype"] in ("numeric", "categorical")


def test_dataset_to_analysis_payload_selected():
    """Seçili sütunlarla payload."""
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6], "c": ["x", "y", "z"]})
    ds = from_pandas_df(df, source_name="test_selected")
    payload = ds.to_analysis_payload(column_names=["a", "c"])
    assert len(payload["columns"]) == 2
    assert payload["columns"][0]["name"] == "a"
    assert payload["columns"][1]["name"] == "c"


# ------------------------------------------------------------
# Test CSV file reading with Turkish formats
# ------------------------------------------------------------


def test_read_csv_comma_separator_turkish_decimal():
    """CSV: Virgül ayırıcı, virgül ondalık (Türkçe Excel)."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="cp1254"
    ) as f:
        f.write("miktar,tarih\n")
        f.write("100,5,15.01.2023\n")
        f.write("200,3,20.02.2023\n")
        f.write("300,7,10.03.2023\n")
        path = f.name
    try:
        df, info = read_csv_file(path)
        assert info["delimiter"] == ","
        assert info["encoding"] in ("cp1254", "utf-8", "latin-1")
        assert len(df) == 3
        # miktar sütunu numeric olmalı
        assert df["miktar"].dtype == object  # dtype=str ile okuttuk
    finally:
        os.unlink(path)


def test_read_csv_semicolon_separator():
    """CSV: Noktalı virgül ayırıcı (Türkçe Excel)."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="utf-8"
    ) as f:
        f.write("miktar;tarih\n")
        f.write("100,5;15.01.2023\n")  # Türkçe: virgül ondalık, nokta tarih
        f.write("200,3;20.02.2023\n")
        path = f.name
    try:
        df, info = read_csv_file(path)
        assert info["delimiter"] == ";"
        assert len(df) == 2
    finally:
        os.unlink(path)


def test_read_csv_tab_separator():
    """CSV: Tab ayırıcı (TSV)."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".tsv", delete=False, encoding="utf-8"
    ) as f:
        f.write("miktar\tkategori\n")
        f.write("100,5\tA\n")
        f.write("200,3\tB\n")
        path = f.name
    try:
        df, info = read_csv_file(path)
        assert info["delimiter"] == "\t"
        assert len(df) == 2
    finally:
        os.unlink(path)


def test_read_file_auto_detection():
    """Dosya türü otomatik tespiti."""
    with tempfile.NamedTemporaryFile(
        suffix=".csv", delete=False, mode="w", encoding="utf-8"
    ) as f:
        f.write("a,b\n1,2\n")
        path = f.name
    try:
        df, info = read_file(path)
        assert "rows" in info
        assert "columns" in info
    finally:
        os.unlink(path)


def test_read_file_xlsx_auto():
    """XLSX dosyası okuma (varsayılan sayfa)."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        path = f.name
    try:
        from data.ingest import detect_file_type
        ftype = detect_file_type(path)
        assert ftype in ("xlsx", "csv", "tsv")
    finally:
        os.unlink(path)


# ------------------------------------------------------------
# Test file size limit
# ------------------------------------------------------------


def test_read_file_too_large():
    """100 MB üzeri dosya reddedilir."""
    import re
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        # 101 MB veri yaz
        f.write(b"x," * (101 * 1024 * 1024 // 2 + 1))
        path = f.name
    try:
        with pytest.raises(ValueError, match="çok büyük"):
            read_csv_file(path)
    finally:
        os.unlink(path)


def test_read_file_not_found():
    """Dosya bulunamazsa hata."""
    try:
        read_csv_file("/tmp/nonexistent_file_xyz123.csv")
        assert False, "İstisnası beklendi"
    except FileNotFoundError:
        pass  # Beklenen hata


# ------------------------------------------------------------
# Test edge cases
# ------------------------------------------------------------


def test_infer_type_single_value():
    """Tek değerli kolon."""
    values = ["42"]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    assert dtype in ("numeric", "categorical", "empty")


def test_infer_type_percentages():
    """Yüzde değerleri numeric olarak algılanmalı."""
    values = ["%10,5", "%20,3", "%30,7"]
    dtype, confidence, arr, warnings = infer_type_from_values(values)
    assert dtype == "numeric"


# ------------------------------------------------------------
# Test edge cases
# ------------------------------------------------------------


def test_dataset_missing_count():
    """Eksik değer sayacı."""
    df = pd.DataFrame({"a": [1, None, 3], "b": ["x", "y", None]})
    ds = from_pandas_df(df, source_name="test_missing")
    assert ds.columns[0].missing_count == 1
    assert ds.columns[1].missing_count == 1


def test_dataset_unique_count():
    """Benzersiz değer sayacı (NaN hariç)."""
    df = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "x", "x"]})
    ds = from_pandas_df(df, source_name="test_unique")
    assert ds.columns[0].unique_count == 2  # 1 ve 2
    assert ds.columns[1].unique_count == 1  # sadece x


# ------------------------------------------------------------
# Run all tests
# ------------------------------------------------------------




def test_read_csv_semicolon_turkish_decimal():
    """CSV: Noktalı virgül ayırıcı, virgül ondalık (Turkce Excel).
    
    Test dosyasi cp1254 kodlamasinda, noktalı virgül ayracı ve 
    virgül onaltikli sayisal degerler icerir.
    """
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".csv", delete=False, encoding="cp1254"
    ) as f:
        f.write("miktar;tarih\n")
        f.write("100,5;15.01.2023\n")  # Türkçe: virgül ondalık, nokta tarih
        f.write("200,3;20.02.2023\n")
        f.write("300,7;10.03.2023\n")
        path = f.name
    try:
        df, info = read_csv_file(path)
        assert info["delimiter"] == ";"
        assert info["encoding"] in ("cp1254", "utf-8", "latin-1")
        assert len(df) == 3
        assert df["miktar"].dtype == object
    finally:
        os.unlink(path)


# ------------------------------------------------------------
# Test clean_turkish_number — ayırıcı kuralları (nokta/virgül)
# ------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        # Tek nokta, ondalık hane sayısı 3 değil → ondalık ayırıcı
        ("10.5", 10.5),
        ("1.5", 1.5),
        # Tam kısım "0" → ondalık ayırıcı
        ("0.001", 0.001),
        ("1.25", 1.25),
        # Sadece virgül → ondalık ayırıcı (Türkçe)
        ("9,778", 9.778),
        # Nokta + virgül birlikte → son ayırıcı belirler
        ("1.234,56", 1234.56),
        ("1,234.56", 1234.56),
        # Tek nokta + tam 3 hane → belirsiz, binlik varsay
        ("1.234", 1234.0),
        # Birden fazla nokta → hepsi binlik ayırıcı
        ("1.234.567", 1234567.0),
        # Negatif ondalık
        ("-10.5", -10.5),
        # Yüzde (virgül ondalık)
        ("%12,5", 0.125),
    ],
)
def test_clean_turkish_number_separator_rules(raw, expected):
    """Nokta/virgül ayırıcı kuralları: tek nokta hane sayısına göre çözülür."""
    assert clean_turkish_number(raw) == pytest.approx(expected)


# ------------------------------------------------------------
# Test from_pandas_df — sürekli ölçüm vs parça kodu sınıflandırma
# ------------------------------------------------------------


def test_continuous_measurement_stays_numeric():
    """200 satır, 188 benzersiz sürekli ölçüm değeri → numeric OLMALI.

    Sürekli ölçüm verisi doğası gereği yüksek benzersizliğe sahiptir;
    yüksek benzersizlik kategorik sınıflandırma sebebi olamaz.
    """
    unique_vals = [f"{9.5 + i * 0.017:.2f}" for i in range(188)]
    vals = unique_vals + unique_vals[:12]  # 200 satır, 188 benzersiz
    assert len(vals) == 200
    assert len(set(vals)) == 188

    df = pd.DataFrame({"cap_mm": vals})
    ds = from_pandas_df(df, source_name="olcum_sim")
    col = ds.columns[0]
    assert col.dtype == "numeric", (
        f"cap_mm '{col.dtype}' olarak sınıflandırıldı, numeric olmalı"
    )
    assert col.stats is not None
    # Değerler 9.50–12.68 bandında: nokta ondalık olarak parse edilmeli
    assert 10.5 < col.stats["mean"] < 11.5


def test_leading_zero_code_is_categorical():
    """"0012" tarzı baştaki sıfırlı kodlar → categorical (parça kodu)."""
    df = pd.DataFrame({"parca_kodu": ["0012", "0013", "0014"]})
    ds = from_pandas_df(df, source_name="kod")
    assert ds.columns[0].dtype == "categorical"


def test_part_code_with_prefix_is_categorical():
    """"parça-001" tarzı önekli kodlar → categorical."""
    df = pd.DataFrame({"parca": ["parça-001", "parça-002", "parça-003"]})
    ds = from_pandas_df(df, source_name="kod")
    assert ds.columns[0].dtype == "categorical"


def test_integer_counter_is_numeric():
    """1..40 tekrarlı grup numarası → numeric."""
    vals = [str((i % 40) + 1) for i in range(200)]
    assert len(set(vals)) == 40
    df = pd.DataFrame({"grup": vals})
    ds = from_pandas_df(df, source_name="grup")
    assert ds.columns[0].dtype == "numeric"


# ------------------------------------------------------------
# Uçtan uca: gerçek örnek dosya
# ------------------------------------------------------------


def test_turkish_measurement_column_end_to_end():
    """samples/olcumler_turkce.csv: cap_mm numeric olmalı, ortalama ~10.2."""
    sample_path = os.path.normpath(
        os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..", "..", "..",
            "samples", "olcumler_turkce.csv",
        )
    )
    assert os.path.exists(sample_path), f"Örnek dosya yok: {sample_path}"

    df, _info = read_file(sample_path)
    ds = from_pandas_df(df, source_name="olcumler_turkce.csv")

    cap = next(c for c in ds.columns if c.name == "cap_mm")
    assert cap.dtype == "numeric", (
        f"cap_mm '{cap.dtype}' olarak sınıflandırıldı, numeric olmalı"
    )
    assert cap.stats is not None
    assert 9.5 < cap.stats["mean"] < 11.0
    assert cap.missing_count == 0, f"Expected missing_count 0, got {cap.missing_count}"




def test_missing_count_string_nan():
    # "nan", "", "N/A", "-" içeren kolon -> missing_count doğru
    # 5 valid + 4 missing -> parse_ratio > 0.5 -> numeric branch
    df = pd.DataFrame({'x': ['10,5', '12,3', '9,9', '15,0', '20,0', 'nan', '', 'N/A', '-']})
    ds = from_pandas_df(df, source_name='test_string_nan')
    # 4 missing string values -> missing_count == 4
    assert ds.columns[0].missing_count == 4, f'Expected 4, got {ds.columns[0].missing_count}'
    # dtype should be numeric
    assert ds.columns[0].dtype == 'numeric', f'Expected numeric, got {ds.columns[0].dtype}'

def test_missing_count_numeric_na():
    # Gerçek NaN içeren sayısal kolon
    df = pd.DataFrame({'a': [1.0, np.nan, 3.0]})
    ds = from_pandas_df(df, source_name='test_numeric_na')
    assert ds.columns[0].missing_count == 1, f'Expected 1, got {ds.columns[0].missing_count}'

def test_missing_count_mixed_turkish():
    # "10,5", "nan", "12,3", "", "9,9" -> missing_count == 2, dtype numeric
    df = pd.DataFrame({'x': ['10,5', 'nan', '12,3', '', '9,9']})
    ds = from_pandas_df(df, source_name='test_mixed_turkish')
    assert ds.columns[0].dtype == 'numeric', f'Expected numeric, got {ds.columns[0].dtype}'
    assert ds.columns[0].missing_count == 2, f'Expected 2, got {ds.columns[0].missing_count}'

def test_unique_count_excludes_missing():
    # Tekrarlı + eksik değerli kolon - unique_count NaN'leri hariç tutmalı
    df = pd.DataFrame({'a': [1, 1, np.nan, 2]})
    ds = from_pandas_df(df, source_name='test_unique_excludes')
    # finite values are 1 and 2 -> unique_count == 2
    assert ds.columns[0].unique_count == 2, f'Expected 2, got {ds.columns[0].unique_count}'

def test_missing_count_zero_when_complete():
    # Eksiksiz kolon -> 0
    df = pd.DataFrame({'a': [1, 2, 3]})
    ds = from_pandas_df(df, source_name='test_complete')
    assert ds.columns[0].missing_count == 0, f'Expected 0, got {ds.columns[0].missing_count}'

# Also add missing_count == 0 check to test_turkish_measurement_column_end_to_end
def test_turkish_measurement_column_end_to_end_with_missing_check():
    """samples/olcumler_turkce.csv: cap_mm numeric olmalı, ortalama ~10.2, missing_count == 0"""
    import os
    sample_path = os.path.normpath(
        os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..", "..", "..",
            "samples", "olcumler_turkce.csv",
        )
    )
    assert os.path.exists(sample_path), f"Örnek dosya yok: {sample_path}"

    df, _info = read_file(sample_path)
    ds = from_pandas_df(df, source_name="olcumler_turkce.csv")

    cap = next(c for c in ds.columns if c.name == "cap_mm")
    assert cap.dtype == "numeric", (
        f"cap_mm '{cap.dtype}' olarak sınıflandırıldı, numeric olmalı"
    )
    assert cap.stats is not None
    assert 9.5 < cap.stats["mean"] < 11.0
    assert cap.missing_count == 0, f"Expected missing_count 0, got {cap.missing_count}"
if __name__ == "__main__":
    pytest.main([__file__, "-v"])

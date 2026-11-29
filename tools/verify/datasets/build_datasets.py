"""Build deterministic golden CSV datasets and their Turkish documentation."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class DatasetSpec:
    analysis: str
    name: str
    title: str
    purpose: str
    edge_case: str
    columns: str


SPECS = [
    DatasetSpec("descriptive", "small_n5", "Küçük örneklem", "Tanımlayıcı istatistiklerin beş gözlemle doğrulanması.", "n=5; örneklem standart sapmasında ddof=1 hassasiyeti.", "observation_id, value"),
    DatasetSpec("descriptive", "zero_variance", "Sıfır varyans", "Sabit seride varyans, standart sapma ve ortalama güven aralığının doğrulanması.", "Tüm değerler aynı; sıfır standart hata.", "observation_id, value"),
    DatasetSpec("descriptive", "nonnormal_outlier_missing", "Normal olmayan, aykırı ve eksik", "Eksik değer eleme ve aykırı değerin tanımlayıcı özetlere etkisinin doğrulanması.", "Lognormal dağılım, büyük aykırı değer ve bir eksik ölçüm.", "observation_id, value"),
    DatasetSpec("t-tests", "paired_small_n5", "Eşleştirilmiş küçük örneklem", "Eşleştirilmiş t testinin farklar üzerinden doğrulanması.", "n=5 çift; küçük serbestlik derecesi.", "subject, before, after"),
    DatasetSpec("t-tests", "two_sample_unbalanced", "Dengesiz bağımsız gruplar", "Welch iki örneklem t testinin doğrulanması.", "8 ve 5 gözlümlü dengesiz gruplar; eşit varyans varsayılmaz.", "group, value"),
    DatasetSpec("anova", "balanced", "Dengeli tek yönlü ANOVA", "Üç grubun eşit örneklem büyüklüğünde varyans analizi.", "Dengeli 3 x 6 tasarım.", "group, value"),
    DatasetSpec("anova", "unbalanced", "Dengesiz tek yönlü ANOVA", "Farklı grup büyüklüklerinde varyans analizi.", "5, 8 ve 4 gözlümlü gruplar.", "group, value"),
    DatasetSpec("regression", "linear_outlier", "Doğrusal model ve aykırı değer", "Basit doğrusal regresyon katsayıları ve çıkarım istatistiklerinin doğrulanması.", "Bir yüksek etkili aykırı gözlem.", "x, y"),
    DatasetSpec("regression", "curved_heteroscedastic", "Eğrisel ve değişen varyanslı ilişki", "Yanlış doğrusal model altında regresyon hesaplarının sınanması.", "Eğrisellik ve artan artık varyansı; model uyumu kenar durumu.", "x, y"),
    DatasetSpec("correlation", "pearson_outlier", "Pearson korelasyonu ve aykırı değer", "Pearson katsayısı, p-değeri ve Fisher güven aralığının doğrulanması.", "Korelasyonu güçlü biçimde etkileyen bir aykırı değer.", "x, y"),
    DatasetSpec("correlation", "spearman_nonnormal_missing", "Spearman korelasyonu ve eksik değer", "Çiftler halinde tam gözlem eleme ile sıra korelasyonunun doğrulanması.", "Normal olmayan monoton ilişki ve iki farklı eksik hücre.", "x, y"),
    DatasetSpec("chi-square", "independence_balanced", "Dengeli bağımsızlık testi", "2 x 3 koşullu olasılık tablosunda ki-kare bağımsızlık testi.", "İki hatta eşit gözlem sayısı; Yates düzeltmesi uygulanmaz.", "line, result"),
    DatasetSpec("chi-square", "gof_small_expected", "Küçük beklenen frekanslı uyum iyiliği", "Verilen beklenen oranlarla ki-kare uyum iyiliği testi.", "20 gözlem; bazı beklenen hücre frekansları 5'ten küçük.", "category"),
    DatasetSpec("nonparam", "mann_whitney_unbalanced", "Dengesiz Mann-Whitney U", "Bağımsız gruplarda exact Mann-Whitney U testinin doğrulanması.", "6 ve 8 gözlümlü dengesiz gruplar; bağ (tie) yok.", "group, value"),
    DatasetSpec("nonparam", "wilcoxon_paired_small", "Küçük Wilcoxon işaretli sıra", "Eşleştirilmiş farklarda exact Wilcoxon testinin doğrulanması.", "n=5; sıfır olmayan ve bağsız farklar.", "subject, before, after"),
    DatasetSpec("spc", "stable", "Kararlı X-bar ve R süreci", "25 alt grupluk kararlı üretim sürecinde kontrol limitlerinin doğrulanması.", "25 alt grup x 5 ölçüm; ortalama kayması yok.", "subgroup, measurement_1 ... measurement_5"),
    DatasetSpec("spc", "shifted", "Kaymış X-bar ve R süreci", "Süreç kaymasının X-bar kartında yakalanması ve limitlerin doğrulanması.", "25 alt grup x 5 ölçüm; 18. alt gruptan itibaren ortalama kayması.", "subgroup, measurement_1 ... measurement_5"),
    DatasetSpec("capability", "normal_stable", "Normal ve kararlı yeterlilik verisi", "Genel performans indeksleri Pp ve Ppk'nın doğrulanması.", "Normal dağılımlı bireysel ölçümler; belirtilen LSL/USL.", "measurement"),
    DatasetSpec("capability", "nonnormal_outlier", "Normal olmayan yeterlilik verisi", "Normal varsayımı bozulduğunda indeks hesabının ve uyarının sınanması.", "Lognormal dağılım ve bir aykırı değer; normal varsayımlı indeksler yorumlanmamalı.", "measurement"),
]


def dataset_frame(spec: DatasetSpec, seed: int) -> pd.DataFrame:
    """Create one realistic dataset from a fixed random seed."""
    rng = np.random.default_rng(seed)
    key = (spec.analysis, spec.name)
    if key == ("descriptive", "small_n5"):
        return pd.DataFrame({"observation_id": range(1, 6), "value": rng.normal(50, 2, 5)})
    if key == ("descriptive", "zero_variance"):
        return pd.DataFrame({"observation_id": range(1, 9), "value": np.full(8, 25.0)})
    if key == ("descriptive", "nonnormal_outlier_missing"):
        values = rng.lognormal(mean=3.0, sigma=0.45, size=18)
        values[-1] *= 4.0
        values[3] = np.nan
        return pd.DataFrame({"observation_id": range(1, 19), "value": values})
    if key == ("t-tests", "paired_small_n5"):
        before = rng.normal(70, 4, 5)
        after = before + rng.normal(2.5, 1, 5)
        return pd.DataFrame({"subject": [f"S{i:02d}" for i in range(1, 6)], "before": before, "after": after})
    if key == ("t-tests", "two_sample_unbalanced"):
        return pd.DataFrame({"group": ["A"] * 8 + ["B"] * 5, "value": np.concatenate([rng.normal(30, 3, 8), rng.normal(34, 4, 5)])})
    if key == ("anova", "balanced"):
        groups = ["A", "B", "C"]
        return pd.DataFrame({"group": np.repeat(groups, 6), "value": np.concatenate([rng.normal(loc, 2.0, 6) for loc in (40.0, 43.0, 46.0)])})
    if key == ("anova", "unbalanced"):
        pieces = [rng.normal(loc, scale, n) for loc, scale, n in ((40.0, 2.0, 5), (43.0, 2.5, 8), (46.0, 3.0, 4))]
        return pd.DataFrame({"group": ["A"] * 5 + ["B"] * 8 + ["C"] * 4, "value": np.concatenate(pieces)})
    if key == ("regression", "linear_outlier"):
        x = np.linspace(2, 24, 12)
        y = 4 + 1.8 * x + rng.normal(0, 2.0, 12)
        y[-1] += 12.0
        return pd.DataFrame({"x": x, "y": y})
    if key == ("regression", "curved_heteroscedastic"):
        x = np.linspace(1, 20, 15)
        noise = rng.normal(0, 1, 15) * np.linspace(0.3, 3.0, 15)
        return pd.DataFrame({"x": x, "y": 2 + 0.7 * x + 0.08 * x**2 + noise})
    if key == ("correlation", "pearson_outlier"):
        x = np.arange(1.0, 11.0)
        y = 3 + 2 * x + rng.normal(0, 1.0, 10)
        y[-1] += 15.0
        return pd.DataFrame({"x": x, "y": y})
    if key == ("correlation", "spearman_nonnormal_missing"):
        x = np.arange(1.0, 13.0)
        y = 2 * np.log(x) + rng.lognormal(0, 0.12, 12)
        x[9] = np.nan
        y[4] = np.nan
        return pd.DataFrame({"x": x, "y": y})
    if key == ("chi-square", "independence_balanced"):
        rows: list[dict[str, str]] = []
        for line, probabilities in (("A", (0.70, 0.20, 0.10)), ("B", (0.50, 0.30, 0.20))):
            results = np.repeat(["pass", "rework", "scrap"], rng.multinomial(30, probabilities))
            rng.shuffle(results)
            rows.extend({"line": line, "result": result} for result in results)
        return pd.DataFrame(rows)
    if key == ("chi-square", "gof_small_expected"):
        counts = rng.multinomial(20, (0.50, 0.30, 0.15, 0.05))
        categories = np.repeat(["A", "B", "C", "D"], counts)
        rng.shuffle(categories)
        return pd.DataFrame({"category": categories})
    if key == ("nonparam", "mann_whitney_unbalanced"):
        return pd.DataFrame({"group": ["A"] * 6 + ["B"] * 8, "value": np.concatenate([rng.lognormal(2.0, 0.25, 6), rng.lognormal(2.3, 0.30, 8)])})
    if key == ("nonparam", "wilcoxon_paired_small"):
        before = rng.normal(100, 5, 5)
        after = before + rng.normal(3, 2, 5)
        return pd.DataFrame({"subject": [f"S{i:02d}" for i in range(1, 6)], "before": before, "after": after})
    if spec.analysis == "spc":
        values = rng.normal(20.0, 0.8, (25, 5))
        if spec.name == "shifted":
            values[17:, :] += 2.0
        frame = pd.DataFrame(values, columns=[f"measurement_{i}" for i in range(1, 6)])
        frame.insert(0, "subgroup", range(1, 26))
        return frame
    if key == ("capability", "normal_stable"):
        return pd.DataFrame({"measurement": rng.normal(10.0, 0.4, 30)})
    if key == ("capability", "nonnormal_outlier"):
        values = 9.0 + rng.lognormal(0.0, 0.25, 24)
        values[-1] += 3.0
        return pd.DataFrame({"measurement": values})
    raise ValueError(f"Unknown dataset: {key}")


def documentation(spec: DatasetSpec, frame: pd.DataFrame) -> str:
    valid_counts = frame.notna().sum()
    missing = int(frame.isna().sum().sum())
    details = [f"- **Satır sayısı:** {len(frame)}", f"- **Eksik hücre sayısı:** {missing}"]
    if spec.analysis == "spc":
        details.append(f"- **Ölçüm sayısı:** {len(frame)} alt grup x {len(frame.columns) - 1} = {frame.notna().sum().sum()} ölçüm")
    elif "group" in frame:
        sizes = frame.groupby("group", sort=True).size()
        details.append("- **Grup büyüklükleri:** " + ", ".join(f"{key}={value}" for key, value in sizes.items()))
    elif "value" in frame:
        details.append(f"- **Geçerli value gözlemi:** {int(valid_counts['value'])}")
    elif "measurement" in frame:
        details.append(f"- **Geçerli ölçüm:** {int(valid_counts['measurement'])}")
    if spec.name == "gof_small_expected":
        details.append("- **Beklenen oranlar:** A=0.50, B=0.30, C=0.15, D=0.05")
    if spec.analysis == "capability":
        limits = (8.5, 11.5) if spec.name == "normal_stable" else (8.5, 13.0)
        details.append(f"- **Spesifikasyon:** LSL={limits[0]}, USL={limits[1]}")
    return "\n".join([
        f"# {spec.title}", "", f"`datasets/{spec.analysis}/{spec.name}/data.csv`", "",
        "## Amaç", spec.purpose, "", "## Kapsam", *details,
        f"- **Sütunlar:** `{spec.columns}`", "", "## Kenar durumu", spec.edge_case, "",
        "## Üretim", "Veri, sabit tohumlu NumPy üreteciyle `datasets/build_datasets.py` tarafından oluşturulur. "
        "Beklenen analiz sonuçları bu CSV'den `reference/generate.py` ile hesaplanır; sonuçlar elle yazılmaz.", "",
    ])


def main() -> None:
    index_rows = []
    for seed, spec in enumerate(SPECS, start=20261101):
        folder = ROOT / spec.analysis / spec.name
        folder.mkdir(parents=True, exist_ok=True)
        frame = dataset_frame(spec, seed)
        numeric_columns = frame.select_dtypes(include=[np.number]).columns
        frame.to_csv(folder / "data.csv", index=False, float_format="%.12g")
        (folder / "README.md").write_text(documentation(spec, frame), encoding="utf-8")
        index_rows.append(f"| {spec.analysis} | {spec.name} | {len(frame)} | {', '.join(numeric_columns)} | {spec.edge_case} |")
    index = "\n".join([
        "# Golden veri setleri", "",
        f"Toplam **{len(SPECS)}** veri seti vardır. Her klasörde bir `data.csv` ve veri setine özel `README.md` bulunur.", "",
        "Yeniden üretmek için proje kökünden (`tools/verify/`) `python datasets/build_datasets.py` komutunu çalıştırın.", "",
        "| Analiz | Veri seti | Satır | Sayısal sütunlar | Kenar durumu |", "|---|---|---:|---|---|", *index_rows, "",
    ])
    (ROOT / "README.md").write_text(index, encoding="utf-8")
    print(f"Created {len(SPECS)} datasets under {ROOT}")


if __name__ == "__main__":
    main()

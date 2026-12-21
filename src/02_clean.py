"""
Step 2 - Clean and standardise the MOJ sales files, keep the Eastern Province.

The 25 quarterly files do not share one schema:
  * 2023-Q1 uses different column names (e.g. "السعر بالريال السعودي", "التاريخ",
    a separate "الحي" column with a "حي/" prefix) and an m/d/yyyy date format.
  * 2023-Q2 and 2023-Q3 add a "نوع العقار" (property type) column.
  * Prices and areas are sometimes text with thousands separators ("1,479,938").
  * The region is spelled two ways ("منطقة الشرقية" / "المنطقة الشرقية").
  * District names carry stray spaces, "حي"/"حى" prefixes and spelling
    variants (المنتزه / المنتزة), which are merged.

Output: data/processed/eastern_province_sales.csv  (one row per transaction)

Usage:
    python src/02_clean.py
"""
from pathlib import Path
import re

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "eastern_province_sales.csv"

# Arabic city name -> English label used in charts and tables
CITY_EN = {
    "الدمام": "Dammam",
    "الخبر": "Khobar",
    "الظهران": "Dhahran",
    "الهفوف": "Hofuf",
    "الاحساء": "Al-Ahsa",
    "حفر الباطن": "Hafr Al-Batin",
    "الجبيل": "Jubail",
    "القطيف": "Qatif",
    "الجفر": "Al-Jafr",
    "الخفجي": "Khafji",
    "النعيريه": "Nairyah",
    "ابقيق": "Abqaiq",
    "العيون": "Al-Uyun",
    "قرية العليا": "Qaryat Al-Ulya",
    "رأس تنوره": "Ras Tanura",
    "حرض": "Haradh",
}

CLASS_EN = {"سكني": "Residential", "تجاري": "Commercial", "زراعي": "Agricultural", "صناعي": "Industrial"}

# Map every known column spelling onto one schema
COLUMN_MAP = {
    "المنطقة": "region",
    "المدينة": "city_ar",
    "المدينة / الحي": "city_district",
    "الحي": "district_raw",
    "الرقم المرجعي للصفقة": "ref_no",
    "رقم مرجعي": "ref_no",
    "تاريخ الصفقة ميلادي": "date_raw",
    "التاريخ": "date_raw",
    "تصنيف العقار": "class_ar",
    "نوع العقار": "property_type_ar",
    "عدد العقارات": "n_properties",
    "السعر": "price",
    "السعر بالريال السعودي": "price",
    "المساحة": "area",
}


def to_number(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")


def clean_district(value) -> str | float:
    if pd.isna(value):
        return np.nan
    text = str(value)
    if "/" in text:                       # "الخبر/ الثقبة" or "حي/الثقبة"
        text = text.split("/", 1)[1]
    text = re.sub(r"^\s*(حي|حى)\s+", "", text.strip())
    text = re.sub(r"\s+", " ", text).strip()
    return text or np.nan


def normalise_key(name) -> str | float:
    """Spelling-insensitive key: the same district is written e.g. المنتزه / المنتزة."""
    if pd.isna(name):
        return np.nan
    key = re.sub("[أإآ]", "ا", name)
    key = key.replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"^ال", "", key.replace(" ", ""))


def load_quarter(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str)
    df.columns = [c.strip().lstrip("\ufeff") for c in df.columns]
    df = df.rename(columns={c: COLUMN_MAP[c] for c in df.columns if c in COLUMN_MAP})
    df["source_file"] = path.name
    # 2023-Q1 writes dates as m/d/yyyy (US order), all other files as yyyy/mm/dd
    # (some files end with blank footer rows, so look at the non-empty values only)
    if df["date_raw"].dropna().str.match(r"^\d{4}/").all():
        df["date"] = pd.to_datetime(df["date_raw"], format="%Y/%m/%d", errors="coerce")
    else:
        df["date"] = pd.to_datetime(df["date_raw"], format="%m/%d/%Y", errors="coerce")
    return df


def main():
    files = sorted(RAW_DIR.glob("MOJ-Sales-*.csv*"))
    if not files:
        raise SystemExit("No raw files found. Run: python src/01_download.py")

    df = pd.concat([load_quarter(f) for f in files], ignore_index=True)
    n_all = len(df)

    # Keep the Eastern Province (two spellings in the source)
    df = df[df["region"].str.contains("الشرقية", na=False)].copy()
    n_east = len(df)

    df["city_ar"] = df["city_ar"].str.strip()
    df["city"] = df["city_ar"].map(CITY_EN).fillna(df["city_ar"])
    district_source = df["city_district"].fillna(df.get("district_raw"))
    df["district"] = district_source.map(clean_district)
    df.loc[df["district"].isin(["أخرى", "اخرى"]), "district"] = "Other / unspecified"
    # Merge spelling variants: use the most common spelling of each district
    df["district_key"] = df["district"].map(normalise_key)
    canonical = (df.groupby(["city", "district_key"])["district"]
                   .agg(lambda s: s.value_counts().index[0]))
    df["district"] = [canonical.get((c, k), d) if isinstance(k, str) else d
                      for c, k, d in zip(df["city"], df["district_key"], df["district"])]

    df["class"] = df["class_ar"].str.strip().map(CLASS_EN)
    df["price"] = to_number(df["price"])
    df["area"] = to_number(df["area"])
    df["n_properties"] = to_number(df["n_properties"]).astype("Int64")

    # Duplicates. Known case: the published "2025-Q2" file actually repeats the
    # 2024-Q2 transactions (same dates and reference numbers), so 2025-Q2 is
    # missing from the source and those rows are dropped here as duplicates.
    before = len(df)
    df = df.drop_duplicates(subset=["ref_no", "price", "area", "date"])
    n_dupes = before - len(df)

    df = df.dropna(subset=["date", "price", "area"])
    df = df[(df["price"] > 0) & (df["area"] > 0)]

    df["year"] = df["date"].dt.year
    df["quarter"] = df["date"].dt.to_period("Q").astype(str)
    df["price_per_m2"] = df["price"] / df["area"]

    # Flag the rows used for price-per-m2 analysis: single-property deals only
    # (multi-property deals report one total price for several plots), plus a
    # sanity band that drops typos such as 1 m2 plots or 1 SAR prices.
    df["valid_for_price"] = (
        (df["n_properties"] == 1)
        & df["area"].between(50, 100_000)
        & df["price_per_m2"].between(20, 50_000)
    )

    cols = ["ref_no", "date", "year", "quarter", "city", "city_ar", "district", "class",
            "n_properties", "price", "area", "price_per_m2", "valid_for_price", "source_file"]
    df = df[cols].sort_values("date")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False, encoding="utf-8-sig")

    print(f"All Saudi transactions read      : {n_all:,}")
    print(f"Eastern Province transactions    : {n_east:,}")
    print(f"Duplicates removed               : {n_dupes:,}")
    print(f"Rows kept after cleaning         : {len(df):,}")
    print(f"Rows valid for price-per-m2 work : {int(df['valid_for_price'].sum()):,}")
    print(f"Saved -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

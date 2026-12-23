"""Build the data file for the interactive dashboard (docs/data.json).

Reads the cleaned dataset produced by 02_clean.py and writes small,
pre-aggregated tables that the static page in docs/ loads in the browser.

Run:  python src/04_build_dashboard.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed" / "eastern_province_sales.csv"
OUT = ROOT / "docs" / "data.json"

CITIES = ["Khobar", "Dammam", "Qatif", "Hofuf"]  # cities with stable yearly medians
MIN_DEALS_YEAR = 100      # min priced residential deals for a city-year median
MIN_DEALS_DISTRICT = {"recent": 100, "year": 30}  # min priced deals for a district median (same 100 as 03_analyze for 2024-2026)

DISTRICT_EN = {
    "الحزام الذهبي": "Golden Belt", "البحر": "Al-Bahar", "الخور": "Al-Khor",
    "المنتزه": "Al-Muntazah", "القصور": "Al-Qusur", "الشاطئ الشرقي": "East Corniche",
    "السيف": "Al-Saif", "الخزامى": "Al-Khuzama", "الراكة الشمالية": "North Al-Rakah",
    "الراكة الجنوبية": "South Al-Rakah", "اللؤلؤ": "Al-Lulu", "الجوهرة": "Al-Jawhara",
    "الحمراء": "Al-Hamra", "العقربية": "Al-Aqrabiyah", "الثقبة": "Al-Thuqbah",
    "الصواري": "Al-Sawari", "اليرموك": "Al-Yarmouk", "العليا": "Al-Olaya",
    "الروضة": "Al-Rawdah", "الشاطئ الغربي": "West Corniche", "الفيصلية": "Al-Faisaliyah",
    "النور": "Al-Noor", "الفرسان": "Al-Fursan", "الزهور": "Al-Zuhur",
    "الندى": "Al-Nada", "الشعلة": "Al-Shulah", "الضباب": "Al-Dabab",
    "طيبة": "Taibah", "النخيل": "Al-Nakheel", "الأمواج": "Al-Amwaj",
    "النهضة": "Al-Nahdah", "المزروعية": "Al-Mazruiyah", "البادية": "Al-Badiyah",
    "الجلوية": "Al-Jalawiyah", "الواحة": "Al-Wahah", "العزيزية": "Al-Aziziyah",
    "الحزم": "Al-Hazm", "الفيحاء": "Al-Fayha", "الريان": "Al-Rayyan",
    "الخليج": "Al-Khaleej", "الهدا": "Al-Hada", "الجسر": "Al-Jisr",
    "التحلية": "Al-Tahliyah", "قرطبة": "Qurtubah", "الكورنيش": "Corniche",
    "الشراع": "Al-Shira", "البستان": "Al-Bustan", "الحسام": "Al-Hussam",
    "المريكبات": "Al-Muraikabat", "الصفا": "Al-Safa", "النسيم": "Al-Naseem",
    "الشفاء": "Al-Shifa", "الاتصالات": "Al-Itisalat", "البديع": "Al-Badi",
    "النزهة": "Al-Nuzhah", "الريف": "Al-Reef", "الدانة": "Al-Danah",
    "الامير محمد بن سعود": "Prince Mohammed bin Saud", "مدينة العمال": "Madinat Al-Ummal",
    "الخبر الشمالية": "North Khobar", "الخبر الجنوبية": "South Khobar", "اشبيليا": "Ishbiliya", "البندرية": "Al-Bandariyah",
    "الفردوس": "Al-Firdaws", "الزهراء": "Al-Zahra", "الإسكان الجنوبي": "South Iskan",
}


def med(s):
    return None if s.empty else float(round(s.median()))


def main():
    df_all = pd.read_csv(SRC, parse_dates=["date"])
    priced_all = df_all[(df_all["valid_for_price"]) & (df_all["class"] == "Residential")]
    df = df_all[df_all["city"].isin(CITIES)]
    priced = priced_all[priced_all["city"].isin(CITIES)]
    years = sorted(int(y) for y in df["year"].unique())

    # 1) Median residential price per m2 by city and year
    trend = {}
    for city in CITIES:
        sub = priced[priced["city"] == city]
        row = {}
        for y in years:
            s = sub.loc[sub["year"] == y, "price_per_m2"]
            row[str(y)] = med(s) if len(s) >= MIN_DEALS_YEAR else None
        trend[city] = row

    # 2) Yearly KPIs by city (all classes): deals, total value, median ppm2
    kpi = {}
    for city in CITIES + ["All"]:
        sub = df_all if city == "All" else df[df["city"] == city]
        psub = priced_all if city == "All" else priced[priced["city"] == city]
        kpi[city] = {}
        for y in years + ["all"]:
            s = sub if y == "all" else sub[sub["year"] == y]
            p = psub if y == "all" else psub[psub["year"] == y]
            kpi[city][str(y)] = {
                "deals": int(len(s)),
                "value_bn": round(float(s["price"].sum()) / 1e9, 2),
                "median_ppm2": med(p["price_per_m2"]) if len(p) >= MIN_DEALS_YEAR else None,
                "residential_pct": round(100 * float((s["class"] == "Residential").mean()), 1) if len(s) else None,
            }

    # 3) Quarterly deal counts by city
    quarters = sorted(df_all["quarter"].unique())
    qvol = {"quarters": quarters}
    for city in CITIES + ["All"]:
        sub = df_all if city == "All" else df[df["city"] == city]
        counts = sub.groupby("quarter").size()
        qvol[city] = [int(counts.get(q, 0)) for q in quarters]

    # 4) District medians by city and year (residential, priced)
    dist = {}
    for city in CITIES:
        sub = priced[(priced["city"] == city) & (priced["district"] != "Other / unspecified")]
        dist[city] = {}
        for y in years + ["recent"]:
            s = sub[sub["year"] >= 2024] if y == "recent" else sub[sub["year"] == y]
            g = s.groupby("district")["price_per_m2"].agg(["median", "size"])
            g = g[g["size"] >= MIN_DEALS_DISTRICT["recent" if y == "recent" else "year"]].sort_values("median", ascending=False)
            dist[city][str(y)] = [
                {"ar": d, "en": DISTRICT_EN.get(d, ""), "median": float(round(r["median"])), "deals": int(r["size"])}
                for d, r in g.iterrows()
            ]

    out = {
        "generated_from": "Saudi Ministry of Justice sales transactions via civillizard/Saudi-Real-Estate-Data",
        "region_deals": int(len(df_all)),
        "period": f"{df['date'].min():%Y-%m-%d} to {df['date'].max():%Y-%m-%d}",
        "cities": CITIES,
        "years": years,
        "trend": trend,
        "kpi": kpi,
        "quarterly": qvol,
        "districts": dist,
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()

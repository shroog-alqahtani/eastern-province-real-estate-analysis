"""
Step 3 - Analysis: SQL aggregates, price-per-m2 medians, district rankings, charts.

Reads  data/processed/eastern_province_sales.csv
Writes outputs/tables/*.csv  and  outputs/charts/*.png

Usage:
    python src/03_analyze.py
"""
from pathlib import Path
import sqlite3

import arabic_reshaper
import matplotlib
import matplotlib.pyplot as plt
import pandas as pd
from bidi.algorithm import get_display

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "eastern_province_sales.csv"
SQL_FILE = ROOT / "sql" / "analysis.sql"
TABLES = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"

# Validated categorical palette (fixed order) + text inks
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
TEXT, TEXT_2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.edgecolor": GRID,
    "axes.labelcolor": TEXT_2,
    "xtick.color": TEXT_2,
    "ytick.color": TEXT_2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
})

MAIN_CITIES = ["Khobar", "Dammam", "Qatif", "Hofuf"]
MIN_DEALS = 100          # minimum deals for a city-year or district median
YEARS_FULL = range(2020, 2026)


# English names for the districts that appear in the charts
# (tables keep the original Arabic names from the source)
DISTRICT_EN = {
    "اشبيليا": "Ishbiliya", "البحر": "Al-Bahar", "الثقبة": "Al-Thuqbah",
    "الجامعيين": "Al-Jamiyin", "الجوهرة": "Al-Jawharah", "الحزام الذهبي": "Golden Belt",
    "الحمراء": "Al-Hamra", "الخبر الجنوبية": "South Khobar", "الخبر الشمالية": "North Khobar",
    "الخزامى": "Al-Khuzama", "الخليج": "Al-Khaleej", "الخور": "Al-Khor",
    "الراكة الشمالية": "North Rakah", "الروضة": "Al-Rawdah", "الزهور": "Al-Zuhur",
    "السيف": "Al-Saif", "الشاطئ الشرقي": "East Corniche (Al-Shati)", "الفردوس": "Al-Firdaws",
    "الفيحاء": "Al-Faihaa", "القصور": "Al-Qusur", "المنتزه": "Al-Muntazah",
    "جنوب غرب الانابيب": "SW of Pipelines", "هجر": "Hajar",
}


def en(name: str) -> str:
    return DISTRICT_EN.get(name, ar(name))


def ar(text: str) -> str:
    """Render Arabic text correctly in matplotlib."""
    return get_display(arabic_reshaper.reshape(str(text)))


def run_sql(df: pd.DataFrame):
    con = sqlite3.connect(":memory:")
    df.to_sql("sales", con, index=False)
    blocks = SQL_FILE.read_text(encoding="utf-8").split("-- name: ")[1:]
    for block in blocks:
        name, query = block.split("\n", 1)
        result = pd.read_sql_query(query, con)
        result.to_csv(TABLES / f"{name.strip()}.csv", index=False, encoding="utf-8-sig")
        print(f"  sql  -> {name.strip()}.csv ({len(result)} rows)")
    con.close()


def median_ppm_by_city_year(res: pd.DataFrame) -> pd.DataFrame:
    g = res.groupby(["city", "year"]).price_per_m2.agg(["median", "count"]).reset_index()
    g = g[g["count"] >= MIN_DEALS]
    wide = g.pivot(index="city", columns="year", values="median").round(0)
    counts = g.pivot(index="city", columns="year", values="count")
    wide = wide.loc[counts.sum(axis=1).sort_values(ascending=False).index]
    wide.to_csv(TABLES / "median_price_per_m2_residential_by_city_year.csv", encoding="utf-8-sig")
    return wide


def district_ranking(res: pd.DataFrame, city: str, years=(2024, 2025, 2026)) -> pd.DataFrame:
    d = res[(res.city == city) & res.year.isin(years) & (res.district != "Other / unspecified")]
    g = d.groupby("district").price_per_m2.agg(median_price_per_m2="median", deals="count")
    g = g[g.deals >= MIN_DEALS].sort_values("median_price_per_m2", ascending=False).round(0)
    g.insert(0, "district_en", [DISTRICT_EN.get(d, "") for d in g.index])
    g.to_csv(TABLES / f"district_ranking_{city.lower()}_2024_2026.csv", encoding="utf-8-sig")
    return g


def district_growth(res: pd.DataFrame, cities=("Khobar", "Dammam"), y0=2021, y1=2025, min_n=30):
    d = res[res.city.isin(cities) & res.year.isin([y0, y1]) & (res.district != "Other / unspecified")]
    g = d.groupby(["city", "district", "year"]).price_per_m2.agg(["median", "count"]).unstack("year")
    g = g[(g[("count", y0)] >= min_n) & (g[("count", y1)] >= min_n)]
    out = pd.DataFrame({
        f"median_{y0}": g[("median", y0)].round(0),
        f"median_{y1}": g[("median", y1)].round(0),
        f"deals_{y0}": g[("count", y0)],
        f"deals_{y1}": g[("count", y1)],
    })
    out.insert(0, "district_en", [DISTRICT_EN.get(d, "") for _, d in out.index])
    out["growth_pct"] = (100 * (out[f"median_{y1}"] / out[f"median_{y0}"] - 1)).round(0)
    out = out.sort_values("growth_pct", ascending=False)
    out.to_csv(TABLES / f"district_growth_{y0}_{y1}.csv", encoding="utf-8-sig")
    return out


# ---------------------------------------------------------------- charts
def chart_price_trend(wide: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=150)
    years = [y for y in YEARS_FULL if y in wide.columns]
    ends = []
    for color, city in zip(SERIES, MAIN_CITIES):
        vals = wide.loc[city, years]
        ax.plot(years, vals.values, color=color, linewidth=2, marker="o", markersize=5,
                markeredgecolor="white", markeredgewidth=1.5)
        ends.append([vals.values[-1], city, color])
    # direct labels at line ends, nudged apart if they collide
    ends.sort()
    for i in range(1, len(ends)):
        if ends[i][0] - ends[i - 1][0] < 120:
            ends[i][0] = ends[i - 1][0] + 120
    for y, city, color in ends:
        ax.annotate(f"{city}  {int(wide.loc[city, years[-1]]):,}", (years[-1], y),
                    xytext=(10, 0), textcoords="offset points", va="center", color=TEXT, fontsize=10)
    ax.set_xticks(years)
    ax.set_xlim(years[0] - 0.3, years[-1] + 1.2)
    ax.set_ylabel("Median price per m² (SAR)")
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_title("Residential price per m² by city, Eastern Province (median)",
                 loc="left", color=TEXT, fontsize=13, pad=14)
    fig.text(0.01, 0.01, "Source: Saudi Ministry of Justice open data. Single-property residential deals. "
             "2025 excludes Q2 (not published).", color=TEXT_2, fontsize=8)
    ax.grid(axis="x", visible=False)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(CHARTS / "01_price_per_m2_trend.png")
    plt.close(fig)


def chart_quarterly_volume():
    q = pd.read_csv(TABLES / "q4_quarterly_volume.csv")
    q = q[q.quarter >= "2020Q1"]
    all_q = pd.period_range("2020Q1", q.quarter.max(), freq="Q").astype(str)
    q = q.set_index("quarter").reindex(all_q).reset_index().rename(columns={"index": "quarter"})
    fig, ax = plt.subplots(figsize=(10, 4.6), dpi=150)
    x = range(len(q))
    ax.bar(x, q.transactions.fillna(0), color=SERIES[0], width=0.78)
    for i, (label, v) in enumerate(zip(q.quarter, q.transactions)):
        if pd.isna(v):
            ax.annotate("not published", (i, 400), ha="center", va="bottom", rotation=90,
                        fontsize=8, color=TEXT_2)
    ax.set_xticks(list(x))
    ax.set_xticklabels([s.replace("Q", "\nQ") for s in q.quarter], fontsize=7.5)
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_ylabel("Transactions")
    ax.grid(axis="x", visible=False)
    ax.set_title("Real estate transactions per quarter, Eastern Province",
                 loc="left", color=TEXT, fontsize=13, pad=12)
    fig.text(0.01, 0.01, "Source: Saudi Ministry of Justice open data.", color=TEXT_2, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(CHARTS / "02_quarterly_transactions.png")
    plt.close(fig)


def chart_districts(rank: pd.DataFrame, city: str, fname: str, top=10):
    r = rank.head(top).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8.5, 5), dpi=150)
    ax.barh([en(d) for d in r.index], r.median_price_per_m2, color=SERIES[0], height=0.7)
    for i, (v, n) in enumerate(zip(r.median_price_per_m2, r.deals)):
        ax.annotate(f"{int(v):,}  (n={int(n):,})", (v, i), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=TEXT_2)
    ax.set_xlim(0, r.median_price_per_m2.max() * 1.25)
    ax.xaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_xlabel("Median residential price per m² (SAR), 2024 – 2026 Q1")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", labelsize=10, labelcolor=TEXT)
    ax.set_title(f"Most expensive districts in {city}", loc="left", color=TEXT, fontsize=13, pad=12)
    fig.text(0.01, 0.01, f"Districts with at least {MIN_DEALS} single-property residential deals. "
             "Source: Saudi Ministry of Justice open data.", color=TEXT_2, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(CHARTS / fname)
    plt.close(fig)


def chart_growth(growth: pd.DataFrame, top=10):
    g = growth.head(top).iloc[::-1]
    labels = [f"{en(d)}  ·  {c}" for c, d in g.index]
    fig, ax = plt.subplots(figsize=(8.5, 5), dpi=150)
    ax.barh(labels, g.growth_pct, color=SERIES[0], height=0.7)
    for i, (p, a, b) in enumerate(zip(g.growth_pct, g.median_2021, g.median_2025)):
        ax.annotate(f"+{int(p)}%   {int(a):,} → {int(b):,}", (p, i), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=8.5, color=TEXT_2)
    ax.set_xlim(0, g.growth_pct.max() * 1.45)
    ax.set_xlabel("Change in median residential price per m², 2021 → 2025 (%)")
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", labelsize=9.5, labelcolor=TEXT)
    ax.set_title("Fastest-rising districts, Khobar and Dammam", loc="left", color=TEXT, fontsize=13, pad=12)
    fig.text(0.01, 0.01, "Districts with at least 30 single-property residential deals in both years. "
             "Source: Saudi Ministry of Justice open data.", color=TEXT_2, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(CHARTS / "05_fastest_rising_districts.png")
    plt.close(fig)


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    CHARTS.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA, parse_dates=["date"])
    print(f"Loaded {len(df):,} transactions")

    run_sql(df)

    res = df[df.valid_for_price & (df["class"] == "Residential")]
    wide = median_ppm_by_city_year(res)
    khobar = district_ranking(res, "Khobar")
    dammam = district_ranking(res, "Dammam")
    growth = district_growth(res)

    chart_price_trend(wide)
    chart_quarterly_volume()
    chart_districts(khobar, "Khobar", "03_top_districts_khobar.png")
    chart_districts(dammam, "Dammam", "04_top_districts_dammam.png")
    chart_growth(growth)

    print("\nMedian residential price per m2 (SAR):")
    print(wide.loc[MAIN_CITIES + ["Jubail", "Hafr Al-Batin"]].to_string())
    print("\nTop Khobar districts:\n", khobar.head(5).to_string())
    print("\nTop Dammam districts:\n", dammam.head(5).to_string())
    print("\nFastest-rising districts:\n", growth.head(8).to_string())


if __name__ == "__main__":
    main()

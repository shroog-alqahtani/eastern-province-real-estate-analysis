# Eastern Province Real Estate Analysis (2020 – 2026)

**What happened to property prices in Khobar, Dammam and the rest of Saudi Arabia's Eastern Province?**

This project cleans and analyses **193,387 real estate sale transactions** registered with the Saudi **Ministry of Justice (MOJ)** in the Eastern Province between January 2020 and March 2026. They are worth **SAR 181 billion**. The project builds a reproducible pipeline from raw government open data to findings: Python for cleaning, SQL for aggregation, and charts for communication.

**[▶ Open the interactive dashboard](https://shroog-alqahtani.github.io/eastern-province-real-estate-analysis/)**: filter by city and year, and see prices, deal volume and the most expensive districts.

![Residential price per m² by city](outputs/charts/01_price_per_m2_trend.png)

---

## Key findings

1. **Khobar's residential price per m² more than doubled (+132%)**, from a median of SAR 1,200 in 2020 to SAR 2,784 in 2025. It overtook Dammam in 2023 and has stayed the most expensive large city since. Q1 2026 shows SAR 3,328.
2. **Dammam rose far more slowly (+32%)**, from SAR 1,711 to SAR 2,250. It has the most deals in the region (19.6%) and the highest total value (SAR 69 bn).
3. **Qatif is the quiet riser (+181%)**, from SAR 762 to SAR 2,138. It is now close to Dammam.
4. **The premium is concentrated in a few coastal districts.** In Khobar, the top districts are Golden Belt (SAR 5,786/m²), Al-Bahar (SAR 5,132/m²) and Al-Khor (SAR 4,475/m²). In Dammam, Al-Muntazah leads (SAR 4,364/m²).
5. **Al-Bahar (Khobar) tripled in price (+202%)** between 2021 and 2025, from SAR 1,800 to SAR 5,441 per m². It is the fastest-rising district with enough data to measure. Al-Saif (Dammam, +119%) and Al-Khuzama (Khobar, +117%) follow.
6. **Deal volume dipped in 2022–2023, then recovered in 2024.** That year saw 36,033 deals, the highest total value in the period (SAR 36.9 bn).
7. **About 85% of deals are residential** in both Khobar and Dammam. Commercial deals make up most of the rest.

| Most expensive districts: Khobar | Most expensive districts: Dammam |
|---|---|
| ![Khobar](outputs/charts/03_top_districts_khobar.png) | ![Dammam](outputs/charts/04_top_districts_dammam.png) |

![Fastest-rising districts](outputs/charts/05_fastest_rising_districts.png)

![Quarterly transactions](outputs/charts/02_quarterly_transactions.png)

---

## Data

| | |
|---|---|
| **Source** | Saudi Ministry of Justice (وزارة العدل) real estate sales, published on the [Saudi National Open Data Portal](https://open.data.gov.sa) and consolidated in [civillizard/Saudi-Real-Estate-Data](https://github.com/civillizard/Saudi-Real-Estate-Data) |
| **Coverage** | 25 quarterly files, 1.44 million transactions across Saudi Arabia. This project uses the 200,732 in the Eastern Province. |
| **Fields** | Region, city, district, date, property class (residential, commercial, agricultural, industrial), number of properties, price (SAR), area (m²) |
| **License** | [KSA Open Data License](https://open.data.gov.sa/en/pages/policies/license). Source: Saudi Ministry of Justice. |

The raw files are **not stored in this repository**. The license asks that MOJ raw data be kept unmodified and cited, so the download script fetches them from the source.

## Data cleaning: what was wrong with the raw data

Government open data is rarely analysis-ready. `src/02_clean.py` handles these problems:

| Problem found | Fix |
|---|---|
| **The schema changes between files.** 2023-Q1 uses different column names, and 2023-Q2/Q3 add a property-type column. | Every known column spelling is mapped to one schema. |
| **2023-Q1 dates are month/day/year**, while every other file uses year/month/day. | Each file's date format is detected and parsed with it. |
| **The file published as "2025-Q2" actually contains the 2024-Q2 transactions** (same reference numbers and dates). | The repeated rows are removed as duplicates (7,345 rows), and 2025-Q2 is reported as missing. |
| **The region has two spellings** (منطقة الشرقية / المنطقة الشرقية). | Both are matched. |
| **Numbers are stored as text** with thousands separators ("1,479,938"). | They are converted to numbers. |
| **District names vary in spelling** (المنتزه / المنتزة) and carry prefixes and stray spaces. | Names are normalised to a key and merged to the most common spelling. |
| **Some files end in blank footer rows.** | Rows without a date, price or area are dropped. |
| **Multi-property deals report one total price** for several plots, and there are typos such as 1 m² plots. | Price-per-m² analysis uses single-property deals with 50–100,000 m² and SAR 20–50,000 per m² (187,010 rows). |

**Medians, not means.** Real estate prices are heavily skewed: a few towers sell for hundreds of millions. Every price figure here is therefore a median, and a city or district needs at least 100 deals (30 for the growth comparison) to be included.

## Project structure

```
eastern-province-real-estate-analysis/
├── src/
│   ├── 01_download.py        # fetch the 25 raw MOJ quarterly files
│   ├── 02_clean.py           # standardise, deduplicate, filter Eastern Province
│   ├── 03_analyze.py         # SQL aggregates, medians, rankings, charts
│   └── 04_build_dashboard.py # pre-aggregates data for the dashboard
├── docs/
│   ├── index.html            # interactive dashboard (GitHub Pages)
│   └── data.json             # small aggregated tables it loads
├── sql/
│   └── analysis.sql          # SQLite queries: volume, value, city share, class mix
├── outputs/
│   ├── charts/               # PNG charts used in this README
│   └── tables/               # every result as CSV
├── data/                     # created by the scripts (git-ignored)
└── requirements.txt
```

## Run it yourself

```bash
pip install -r requirements.txt
python src/01_download.py     # ~170 MB of raw CSVs into data/raw/
python src/02_clean.py        # -> data/processed/eastern_province_sales.csv
python src/03_analyze.py      # -> outputs/tables/*.csv and outputs/charts/*.png
python src/04_build_dashboard.py  # -> docs/data.json for the dashboard in docs/index.html
```

## Limitations

- **Land and buildings are mixed.** MOJ does not report the property type (land, villa, apartment) in most quarters. A residential price per m² therefore mixes plots and built homes, and a change in that mix can move a median.
- **2025 is missing Q2**, because that file was not published correctly at the source. 2026 covers Q1 only.
- **Dhahran has only a few hundred recorded deals**, too few for reliable yearly medians, so it is left out of the city comparison.
- These are registered sale prices, not asking prices or rents.

## Tools

Python (pandas, matplotlib) · SQL (SQLite) · Git and GitHub

---

### ملخص بالعربي

تحليل **193,387 صفقة عقارية** في المنطقة الشرقية من بيانات **وزارة العدل** المفتوحة (2020 – الربع الأول 2026). يشمل المشروع تنظيف البيانات الحكومية ومعالجة مشاكلها، وتحليلها بـ SQL و Python.

**[لوحة تفاعلية](https://shroog-alqahtani.github.io/eastern-province-real-estate-analysis/):** اختر المدينة والسنة وشوف الأسعار وعدد الصفقات وأغلى الأحياء.

**أبرز النتائج:**
- **الخبر:** سعر المتر السكني تضاعف أكثر من مرتين (+132%).
- **الدمام:** ارتفع 32% بس.
- **القطيف:** ارتفع 181%.
- **حي البحر في الخبر:** تضاعف ثلاث مرات بين 2021 و 2025.

---

*Author: Shroog Alqahtani, M.Sc. Information Systems & Data Analysis (IAU).*
*Data © Saudi Ministry of Justice, KSA Open Data License. Code: MIT License.*

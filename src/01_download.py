"""
Step 1 - Download the raw Ministry of Justice (MOJ) sales files.

Source: Saudi Ministry of Justice open data (via the Saudi National Open Data
Portal), as consolidated in github.com/civillizard/Saudi-Real-Estate-Data.
The raw files are NOT stored in this repo (KSA Open Data License: MOJ raw data
must be kept unmodified and cited). Run this script to fetch them locally.

Usage:
    python src/01_download.py
"""
from pathlib import Path
from urllib.request import urlretrieve

BASE = "https://raw.githubusercontent.com/civillizard/Saudi-Real-Estate-Data/main/moj/sales/"
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# A few quarters are published gzipped in the source repo.
GZIPPED = {"2020-Q4", "2021-Q1"}


def quarters():
    for year in range(2020, 2027):
        for q in range(1, 5):
            if year == 2026 and q > 1:  # latest published quarter: 2026-Q1
                return
            yield f"{year}-Q{q}"


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for quarter in quarters():
        ext = ".csv.gz" if quarter in GZIPPED else ".csv"
        name = f"MOJ-Sales-{quarter}{ext}"
        target = RAW_DIR / name
        if target.exists():
            print(f"skip  {name} (already downloaded)")
            continue
        print(f"fetch {name}")
        urlretrieve(BASE + name, target)
    print(f"\nDone. Files are in {RAW_DIR}")


if __name__ == "__main__":
    main()

"""Tidy World Bank API JSON (Findex, Enterprise Surveys, WDI) into one long CSV.
Null values from the API are kept as NaN; nothing is filled."""
import json
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.data.download_worldbank import INDICATORS, SOURCE_DIR

def main():
    rows = []
    for src, inds in INDICATORS.items():
        for code, label in inds.items():
            meta, data = json.loads((ROOT / "data/raw" / SOURCE_DIR[src] / f"{code}.json").read_text())
            assert meta["pages"] == 1, f"{code}: pagination not handled"
            for r in data or []:
                rows.append({"source": SOURCE_DIR[src], "indicator": code,
                             "indicator_name": r["indicator"]["value"].replace("  ", " ").strip(),
                             # Findex leaves countryiso3code blank and puts ISO3 in country.id;
                             # WDI/ES put ISO3 in countryiso3code and ISO2 in country.id.
                             "iso3": r["countryiso3code"] or r["country"]["id"],
                             "country": r["country"]["value"],
                             "year": int(r["date"]), "value": r["value"]})
    df = pd.DataFrame(rows)
    df.to_csv(ROOT / "data/processed/worldbank_africa_long.csv", index=False)
    print(len(df), "rows;", df.value.notna().sum(), "non-null")

if __name__ == "__main__":
    main()

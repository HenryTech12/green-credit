"""Tidy UN SDG 12.3.1 series. Food loss (AG_FLS_*) is published for regions only;
food waste (AG_FOOD_WST*) also for countries. Africa countries are mapped from
M49 numeric = ISO 3166-1 numeric via pycountry and checked against names."""
import json
import sys
from pathlib import Path
import pandas as pd
import pycountry

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.data.africa import AFRICA_ISO3
from src.data.download_un_sdg import SERIES

# M49 regional codes relevant to Africa (as named in the SDG GeoArea list)
AFRICA_REGIONS = {"1": "World", "2": "Africa", "202": "Sub-Saharan Africa", "15": "Northern Africa",
                  "11": "Western Africa", "14": "Eastern Africa", "17": "Middle Africa", "18": "Southern Africa",
                  "199": "Least Developed Countries (LDCs)"}
M49_TO_ISO3 = {str(int(pycountry.countries.get(alpha_3=i).numeric)): i for i in AFRICA_ISO3}

def main():
    rows = []
    for s in SERIES:
        for r in json.loads((ROOT / f"data/raw/un_sdg/{s}.json").read_text())["data"]:
            code = r["geoAreaCode"]
            if code not in AFRICA_REGIONS and code not in M49_TO_ISO3:
                continue
            rows.append({"series": s, "series_description": r["seriesDescription"],
                         "geo_code_m49": code, "geo_name": r["geoAreaName"],
                         "iso3": M49_TO_ISO3.get(code), "area_type": "country" if code in M49_TO_ISO3 else "region",
                         "year": int(r["timePeriodStart"]),
                         "value": pd.to_numeric(r["value"], errors="coerce"),
                         "product": r["dimensions"].get("Type of product"),
                         "units": r["attributes"].get("Units"), "obs_status": r["attributes"].get("Observation Status"),
                         "nature": r["attributes"].get("Nature"), "source": r.get("source"),
                         "footnotes": " | ".join(r.get("footnotes") or [])})
    df = pd.DataFrame(rows)
    # sanity: region names match expected
    for c, n in AFRICA_REGIONS.items():
        got = set(df.loc[df.geo_code_m49 == c, "geo_name"])
        assert not got or got == {n}, (c, got)
    df.to_csv(ROOT / "data/processed/un_sdg_12_3_1_africa.csv", index=False)
    print(df.groupby(["series", "area_type"]).agg(n=("value", "count"), areas=("geo_code_m49", "nunique"), y0=("year", "min"), y1=("year", "max")))
    print("country names:", sorted(df.loc[df.area_type == 'country', ['iso3', 'geo_name']].drop_duplicates().itertuples(index=False))[:60])

if __name__ == "__main__":
    main()

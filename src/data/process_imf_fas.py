"""Parse raw IMF FAS SDMX files into tidy CSVs.

Rules:
- OBS_VALUE is the only source of numbers. Observations with STATUS but no
  OBS_VALUE are kept as missing (value = NaN) with their status code.
- No filling, interpolation or imputation.
"""
import sys
from pathlib import Path

import pandas as pd
from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.data.africa import AFRICA_ISO3

RAW = ROOT / "data" / "raw" / "imf_fas"
OUT = ROOT / "data" / "processed"
KEY = ["INDICATOR", "SECTOR", "COUNTERPARTY_SECTOR", "SEX", "TYPE_OF_TRANSFORMATION"]
SELECTED = ["FA22", "FA18", "FA57", "FA5", "FA67", "FA63", "OUTL", "LOANACC", "FA21"]


def local(e):
    return etree.QName(e).localname


def parse_country(iso: str) -> list[dict]:
    tree = etree.parse(str(RAW / f"FAS_{iso}.xml"))
    groups = {}
    for g in tree.iter():
        if local(g) == "Group":
            groups[tuple(g.get(k) for k in KEY)] = dict(g.attrib)
    rows = []
    for s in tree.iter():
        if local(s) != "Series":
            continue
        sa = dict(s.attrib)
        ga = groups.get(tuple(sa.get(k) for k in KEY), {})
        for o in s:
            if local(o) != "Obs":
                continue
            v = o.get("OBS_VALUE")
            rows.append({
                "iso3": sa.get("COUNTRY"), **{k.lower(): sa.get(k) for k in KEY},
                "frequency": sa.get("FREQUENCY"), "scale": sa.get("SCALE"),
                "fa_indicators": ga.get("FA_INDICATORS"), "series_name": ga.get("SERIES_NAME"),
                "year": int(o.get("TIME_PERIOD")[:4]),
                "value": float(v) if v is not None else float("nan"),
                "status": o.get("STATUS"),
            })
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for iso in AFRICA_ISO3:
        rows += parse_country(iso)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "imf_fas_africa_long.csv", index=False)
    sel = df[df.indicator.isin(SELECTED)]
    sel.to_csv(OUT / "imf_fas_africa_selected.csv", index=False)
    print(f"all obs: {len(df)}, selected obs: {len(sel)}, countries with data: {df.iso3.nunique()}")


if __name__ == "__main__":
    main()

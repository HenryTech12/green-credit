"""Tidy IRENA Renewable Energy Statistics 2026 (Excel extract) for the 54 African countries.

Outputs data/processed/irena_africa_energy.csv (country x year):
- elec_prod_total_mwh, elec_prod_re_mwh, re_share_elec_prod_pct
  (pumped-hydro storage excluded from production totals: it re-uses energy)
- elec_prod_oil_mwh, oil_share_elec_prod_pct (oil = diesel/HFO-fired generation)
- offgrid_solar_pv_mw, offgrid_re_mw (off-grid capacity)
Only labels are stripped of whitespace (e.g. 'Fossil fuels ' -> 'Fossil fuels');
values are never changed. Years with no reported rows stay absent (missing).
"""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.data.africa import AFRICA_ISO3

RAW = ROOT / "data/raw/irena/IRENA_Statistics_Extract_2026.xlsx"


def main():
    d = pd.read_excel(RAW, "Country")
    for c in ["Flow", "RE or Non-RE", "Group Technology", "Technology", "Sub-Technology", "Producer Type"]:
        d[c] = d[c].astype(str).str.strip()
    d = d[d["ISO3 Code"].isin(AFRICA_ISO3)].rename(columns={"ISO3 Code": "iso3", "Year": "year"})
    prod = d[(d.Flow == "Electrical Production") & (d["Group Technology"] != "Energy storage")]
    cap = d[d.Flow == "Electrical Capacity"]
    key = ["iso3", "year"]
    out = pd.DataFrame({
        "elec_prod_total_mwh": prod.groupby(key).Value.sum(min_count=1),
        "elec_prod_re_mwh": prod[prod["RE or Non-RE"] == "Total Renewable"].groupby(key).Value.sum(min_count=1),
        "elec_prod_oil_mwh": prod[prod["Technology"] == "Oil"].groupby(key).Value.sum(min_count=1),
        "offgrid_solar_pv_mw": cap[cap.Technology == "Off-grid Solar photovoltaic"].groupby(key).Value.sum(min_count=1),
        "offgrid_re_mw": cap[(cap["Producer Type"] == "Off-grid electricity") & (cap["RE or Non-RE"] == "Total Renewable")].groupby(key).Value.sum(min_count=1),
    })
    # a country-year with production rows but no RE (or oil) rows has 0 of that type, not missing
    has_prod = out.elec_prod_total_mwh.notna()
    for c in ["elec_prod_re_mwh", "elec_prod_oil_mwh"]:
        out.loc[has_prod & out[c].isna(), c] = 0.0
    out["re_share_elec_prod_pct"] = 100 * out.elec_prod_re_mwh / out.elec_prod_total_mwh
    out["oil_share_elec_prod_pct"] = 100 * out.elec_prod_oil_mwh / out.elec_prod_total_mwh
    out = out.reset_index()
    out.to_csv(ROOT / "data/processed/irena_africa_energy.csv", index=False)
    last = out[out.year == out.year.max()]
    print(f"countries: {out.iso3.nunique()} of 54; years {out.year.min()}-{out.year.max()}; "
          f"{out.year.max()} rows: {len(last)}; missing: {sorted(set(AFRICA_ISO3) - set(out.iso3))}")
    print("Africa off-grid solar PV MW by year (sum of reporting countries):",
          out.groupby('year').offgrid_solar_pv_mw.sum().tail(6).round(0).to_dict())


if __name__ == "__main__":
    main()

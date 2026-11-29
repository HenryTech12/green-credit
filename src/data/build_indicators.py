"""Build a tidy key-indicator panel (country x year) and a coverage report.

Each key indicator has ONE fixed definition (series key) so charts never mix
definitions. Missing values stay missing.
"""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.data.africa import AFRICA_ISO3

P = ROOT / "data" / "processed"

# name: (indicator, sector, counterparty_sector, sex, type_of_transformation, label)
FAS_KEY = {
    "fas_branches_combank_per100k": ("FA22", "COMBANK", "_Z", "_T", "PHTADLT_NUM", "Commercial bank branches excl. HQ per 100,000 adults"),
    "fas_branches_combank_num": ("FA22", "COMBANK", "_Z", "_T", "NUM", "Commercial bank branches excl. HQ (number)"),
    "fas_atms_per100k": ("FA18", "_Z", "_Z", "_T", "PHTADLT_NUM", "ATMs per 100,000 adults"),
    "fas_mm_agents_registered_per100k": ("FA57", "_Z", "_Z", "_T", "PHTADLT_NUM", "Registered mobile money agent outlets per 100,000 adults"),
    "fas_mm_agents_registered_num": ("FA57", "_Z", "_Z", "_T", "NUM", "Registered mobile money agent outlets (number)"),
    "fas_mm_agents_active_per100k": ("FA5", "_Z", "_Z", "_T", "PHTADLT_NUM", "Active mobile money agent outlets per 100,000 adults"),
    "fas_mm_agents_active_num": ("FA5", "_Z", "_Z", "_T", "NUM", "Active mobile money agent outlets (number)"),
    "fas_mm_accounts_registered_per1k": ("FA67", "_Z", "_Z", "_T", "PTADLT_NUM", "Registered mobile money accounts per 1,000 adults"),
    "fas_mm_accounts_registered_num": ("FA67", "_Z", "_Z", "_T", "NUM", "Registered mobile money accounts (number)"),
    "fas_mm_accounts_active_per1k": ("FA63", "_Z", "_Z", "_T", "PTADLT_NUM", "Active mobile money accounts per 1,000 adults"),
    "fas_mm_accounts_active_num": ("FA63", "_Z", "_Z", "_T", "NUM", "Active mobile money accounts (number)"),
    "fas_sme_loans_combank_pct_gdp": ("OUTL", "COMBANK", "SMES", "_T", "POGDP", "Outstanding SME loans, commercial banks (% of GDP)"),
    "fas_sme_loans_combank_xdc_mn": ("OUTL", "COMBANK", "SMES", "_T", "XDC", "Outstanding SME loans, commercial banks (domestic currency, millions)"),
    "fas_sme_loanacc_combank_num": ("LOANACC", "COMBANK", "SMES", "_T", "NUM", "SME loan accounts, commercial banks (number)"),
    "fas_sme_loanacc_combank_pct_nfc": ("LOANACC", "COMBANK", "SMES", "_T", "PONFC", "SME loan accounts (% of non-financial corporation loan accounts), commercial banks"),
    "fas_sme_borrowers_combank_num": ("FA21", "COMBANK", "SMES", "_T", "NUM", "SME borrowers, commercial banks (number)"),
    "fas_sme_borrowers_combank_pct_nfc": ("FA21", "COMBANK", "SMES", "_T", "PONFC", "SME borrowers (% of non-financial corporation borrowers), commercial banks"),
}


def main():
    fas = pd.read_csv(P / "imf_fas_africa_selected.csv")
    parts, labels = [], {}
    for name, (ind, sec, cp, sex, tt, label) in FAS_KEY.items():
        m = ((fas.indicator == ind) & (fas.sector == sec) & (fas.counterparty_sector == cp)
             & (fas.sex == sex) & (fas.type_of_transformation == tt))
        x = fas.loc[m, ["iso3", "year", "value", "status", "scale"]].assign(indicator=name, source="IMF FAS")
        # guard: one observation per country-year
        assert not x.duplicated(["iso3", "year"]).any(), name
        parts.append(x); labels[name] = label
    wb = pd.read_csv(P / "worldbank_africa_long.csv")
    wb = wb[wb.iso3.isin(AFRICA_ISO3)]
    for (src, code), g in wb.groupby(["source", "indicator"]):
        parts.append(g[["iso3", "year", "value"]].assign(indicator=code, source=src))
        labels[code] = g.indicator_name.iloc[0]
    long = pd.concat(parts, ignore_index=True)
    long["label"] = long.indicator.map(labels)
    long.to_csv(P / "key_indicators_long.csv", index=False)

    # coverage report: one row per indicator
    rows = []
    for name, g in long.groupby("indicator", sort=False):
        v = g.dropna(subset=["value"])
        latest = v.sort_values("year").groupby("iso3").tail(1)
        have = set(v.iso3)
        rows.append({
            "indicator": name, "label": labels[name], "source": g.source.iloc[0],
            "countries_with_any_data": len(have),
            "countries_latest_2021_or_later": int((latest.year >= 2021).sum()),
            "first_year": int(v.year.min()) if len(v) else None,
            "last_year": int(v.year.max()) if len(v) else None,
            "n_obs": len(v),
            "n_flagged_missing": int(g.value.isna().sum()) if "status" in g else None,
            "countries_missing": " ".join(sorted(set(AFRICA_ISO3) - have)),
        })
    cov = pd.DataFrame(rows)
    cov.to_csv(P / "coverage_summary.csv", index=False)
    pd.set_option("display.width", 200)
    print(cov[["indicator", "countries_with_any_data", "countries_latest_2021_or_later", "first_year", "last_year"]].to_string(index=False))


if __name__ == "__main__":
    main()

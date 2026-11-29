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
    "fas_sme_loans_combank_xdc": ("OUTL", "COMBANK", "SMES", "_T", "XDC", "Outstanding SME loans, commercial banks (domestic currency, full units; see FAS_SCALE_ATTR)"),
    "fas_sme_loanacc_combank_num": ("LOANACC", "COMBANK", "SMES", "_T", "NUM", "SME loan accounts, commercial banks (number)"),
    "fas_sme_loanacc_combank_pct_nfc": ("LOANACC", "COMBANK", "SMES", "_T", "PONFC", "SME loan accounts (% of non-financial corporation loan accounts), commercial banks"),
    "fas_sme_borrowers_combank_num": ("FA21", "COMBANK", "SMES", "_T", "NUM", "SME borrowers, commercial banks (number)"),
    "fas_sme_borrowers_combank_pct_nfc": ("FA21", "COMBANK", "SMES", "_T", "PONFC", "SME borrowers (% of non-financial corporation borrowers), commercial banks"),
}


SME_STALE_BEFORE = 2020   # FAS SME series: latest value older than this is 'stale'
ES_STALE_BEFORE = 2015    # Enterprise Surveys: survey year older than this is 'stale'
BREAK_RATIO = 5.0         # year-on-year change beyond x5 or /5 is flagged for review

# Known issues (see data/assumptions/known_data_issues.csv): (iso3, indicator, first_year, flag)
KNOWN_FLAGS = [
    ("NGA", "fas_mm_agents_registered_num", 2021, "series_break"),
    ("NGA", "fas_mm_agents_registered_per100k", 2021, "series_break"),
    ("KEN", "fas_mm_agents_active_num", 2025, "suspect_value"),
    ("KEN", "fas_mm_agents_active_per100k", 2025, "suspect_value"),
    # NGA active agents are only reported from 2021, i.e. entirely under the new
    # definition behind the registered-agent break (17.8 M agents in 2023):
    # not comparable with other countries.
    *[("NGA", ind, y, "suspect_value") for y in (2021, 2022, 2023)
      for ind in ("fas_mm_agents_active_num", "fas_mm_agents_active_per100k")],
    # WDI: Chad rural electricity access 0.4% (2023) -> 100% (2024) while total
    # access is 13.4% (2024): source error.
    ("TCD", "EG.ELC.ACCS.RU.ZS", 2024, "suspect_value"),
]


def add_flags(long: pd.DataFrame) -> pd.DataFrame:
    """Add a 'flag' column. Values are never changed.

    - series_break / suspect_value: from the known-issues registry
      (series_break applies to the first year after the break only:
      it marks where trends must not be drawn through).
    - possible_break: automatic, FAS count/ratio series where the value
      changes more than BREAK_RATIO times between consecutive reported years,
      or is exactly 0 after a positive value (e.g. Zimbabwe active agents
      59,219 in 2019 -> 0 in 2020-2023). Every year of a zero run is flagged.
    """
    long = long.copy()
    long["flag"] = ""
    for iso, ind, yr, flag in KNOWN_FLAGS:
        m = (long.iso3 == iso) & (long.indicator == ind) & (long.year == yr)
        assert m.sum() == 1, (iso, ind, yr)
        long.loc[m, "flag"] = flag
    fas = long[(long.source == "IMF FAS") & long.value.notna() & (long.value >= 0)]
    fas = fas.sort_values(["indicator", "iso3", "year"])
    g = fas.groupby(["indicator", "iso3"]).value
    prev = g.shift()
    ratio = fas.value / prev.where(prev > 0)
    jump = ((ratio > BREAK_RATIO) | (ratio < 1 / BREAK_RATIO)) & (fas.value > 0)
    # zero after an earlier positive value: flag every year of the zero run
    ever_pos = g.transform(lambda s: (s > 0).cummax().shift(fill_value=False))
    zero_after_pos = (fas.value == 0) & ever_pos
    auto = fas.index[(jump | zero_after_pos) & (long.loc[fas.index, "flag"] == "")]
    long.loc[auto, "flag"] = "possible_break"
    return long


def check_xdc_scale(long: pd.DataFrame) -> None:
    """FAS XDC series carry SCALE=6, but OBS_VALUE is already in full units.

    Proof: value / WDI GDP (current LCU) * 100 reproduces FAS's own POGDP
    series with no 10^6 factor. Fails loudly if a future release changes this.
    """
    import numpy as np
    w = long.pivot_table(index=["iso3", "year"], columns="indicator", values="value")
    d = w[["fas_sme_loans_combank_xdc", "fas_sme_loans_combank_pct_gdp", "NY.GDP.MKTP.CN"]].dropna()
    k = np.log10(d["fas_sme_loans_combank_pct_gdp"] / 100 * d["NY.GDP.MKTP.CN"] / d["fas_sme_loans_combank_xdc"])
    share_unit = (k.abs() < 0.5).mean()
    print(f"XDC scale check: {len(d)} country-years, {share_unit:.1%} consistent with full units (10^0)")
    assert share_unit > 0.95, "FAS XDC scale assumption no longer holds - re-check SCALE handling"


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
    long = add_flags(long)
    check_xdc_scale(long)
    long.to_csv(P / "key_indicators_long.csv", index=False)

    # audit: FAS observations that have a STATUS but no value (kept missing)
    so = fas[fas.value.isna()][["iso3", "indicator", "sector", "counterparty_sector", "sex",
                                "type_of_transformation", "year", "status"]].copy()
    so["missing_type"] = so.status.notna().map({True: "status_only", False: "empty_obs"})
    so.to_csv(P / "imf_fas_missing_obs.csv", index=False)
    print("FAS missing observations (value NaN):", so.missing_type.value_counts().to_dict())

    # latest value per country and indicator, with freshness flags
    v = long.dropna(subset=["value"]).sort_values("year")
    latest = v.groupby(["indicator", "iso3"]).tail(1).copy()
    latest["stale"] = False
    sme = latest.indicator.str.startswith("fas_sme_")
    latest.loc[sme & (latest.year < SME_STALE_BEFORE), "stale"] = True
    es = latest.source == "worldbank_enterprise_surveys"
    latest.loc[es & (latest.year < ES_STALE_BEFORE), "stale"] = True
    latest.to_csv(P / "latest_values.csv", index=False)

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

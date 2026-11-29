"""Score candidate focus countries against the brief's criteria.

Criteria (each a percentile rank among countries with data; higher = better fit):
  reach        Findex mobile money account, % adults 15+ (2021 or 2024 wave)
  credit_gap   mean of available ranks of: low FAS SME loans % GDP (2020+),
               low Enterprise Surveys % firms with a bank loan (survey year shown)
  food_loss    SDG 12.3.1a food loss % of the country's M49 sub-region (REGIONAL proxy)
  energy_gap   low WDI rural electricity access (2020+, flagged values excluded)
score = reach + credit_gap + 0.5*food_loss + 0.5*energy_gap  (reach and credit
are the core of the idea; food loss is only regional, so it gets half weight).
Flagged observations (series_break, suspect_value, possible_break) are never used.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data" / "processed"
BAD = {"series_break", "suspect_value", "possible_break"}


def latest(kl, ind, minyear=None):
    x = kl[(kl.indicator == ind) & kl.value.notna() & ~kl.flag.isin(BAD)]
    if minyear:
        x = x[x.year >= minyear]
    return x.sort_values("year").groupby("iso3").tail(1).set_index("iso3")[["value", "year"]]


def build() -> pd.DataFrame:
    kl = pd.read_csv(P / "key_indicators_long.csv", keep_default_na=False, na_values=[""])
    kl["flag"] = kl.flag.fillna("")
    mm = latest(kl, "mobileaccount.t.d", 2021)
    sme = latest(kl, "fas_sme_loans_combank_pct_gdp", 2020)
    es = latest(kl, "IC.FRM.FIN.FIN14")
    el = latest(kl, "EG.ELC.ACCS.RU.ZS", 2020)
    ag = latest(kl, "fas_mm_agents_active_per100k", 2020)
    fl = pd.read_csv(P / "food_loss_regional_proxy.csv")
    fl = fl[(fl.proxy_level == "subregion") & (fl.year == fl.year.max())].set_index("iso3")
    names = pd.read_csv(P / "worldbank_africa_long.csv")[["iso3", "country"]].drop_duplicates("iso3").set_index("iso3").country
    d = pd.DataFrame({
        "country": names,
        "mm_account_pct": mm.value, "mm_year": mm.year,
        "sme_loans_pct_gdp": sme.value, "sme_year": sme.year,
        "firms_bank_loan_pct": es.value, "es_year": es.year,
        "active_agents_per100k": ag.value,
        "rural_elec_pct": el.value, "elec_year": el.year,
        "food_loss_pct_subregion": fl.food_loss_pct_regional, "subregion": fl.proxy_area,
    })
    d = d[d.mm_account_pct.notna() & (d.sme_loans_pct_gdp.notna() | d.firms_bank_loan_pct.notna())].copy()
    d["r_reach"] = d.mm_account_pct.rank(pct=True)
    d["r_sme"] = (-d.sme_loans_pct_gdp).rank(pct=True)
    d["r_es"] = (-d.firms_bank_loan_pct).rank(pct=True)
    d["r_credit_gap"] = d[["r_sme", "r_es"]].mean(axis=1)
    d["credit_measures"] = d[["r_sme", "r_es"]].notna().apply(
        lambda r: "+".join(n for n, ok in zip(["FAS", "ES"], r) if ok), axis=1)
    d["r_food_loss"] = d.food_loss_pct_subregion.rank(pct=True)
    d["r_energy_gap"] = (-d.rural_elec_pct).rank(pct=True)
    d["score"] = d.r_reach + d.r_credit_gap + 0.5 * d.r_food_loss.fillna(0.5) + 0.5 * d.r_energy_gap.fillna(0.5)
    return d.sort_values("score", ascending=False)


if __name__ == "__main__":
    d = build()
    d.to_csv(P / "focus_country_scores.csv")
    pd.set_option("display.width", 250)
    cols = ["country", "mm_account_pct", "mm_year", "sme_loans_pct_gdp", "firms_bank_loan_pct", "es_year",
            "credit_measures", "active_agents_per100k", "rural_elec_pct", "food_loss_pct_subregion", "score"]
    print(d[cols].round(1).head(20).to_string())
    print(f"\n{len(d)} countries scored")

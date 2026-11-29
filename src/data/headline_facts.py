"""Headline facts used in the README/deck, each with ONE fixed definition.

Agents vs branches: same country, same year (latest year where both exist),
one agent definition per fact (active OR registered, never mixed).
Flagged observations (series_break, suspect_value) are excluded.
"""
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data" / "processed"
BAD = {"series_break", "suspect_value", "possible_break"}  # same rule as charts (src/analysis/eda.py)


def paired_latest(long, a, b):
    x = long[long.indicator.isin([a, b]) & long.value.notna() & ~long.flag.isin(BAD)]
    w = x.pivot_table(index=["iso3", "year"], columns="indicator", values="value").dropna()
    return w.reset_index().sort_values("year").groupby("iso3").tail(1)


def main():
    long = pd.read_csv(P / "key_indicators_long.csv", keep_default_na=False, na_values=[""])
    long["flag"] = long.flag.fillna("")
    latest = pd.read_csv(P / "latest_values.csv")
    facts = []

    for agent, defn in [("fas_mm_agents_active_per100k", "active (FA5)"),
                        ("fas_mm_agents_registered_per100k", "registered (FA57)")]:
        j = paired_latest(long, agent, "fas_branches_combank_per100k")
        r = j[agent] / j["fas_branches_combank_per100k"]
        facts.append({"fact": f"agents_gt_branches_{defn.split()[0]}",
                      "statement": f"Mobile money agent outlets, {defn}, outnumber commercial bank branches (both per 100,000 adults, same year)",
                      "value": f"{int((r > 1).sum())} of {len(j)} countries; median ratio {r.median():.0f}x",
                      "years": f"{j.year.min()}-{j.year.max()} (latest common year per country)",
                      "source": "IMF FAS", "exclusions": "all flagged obs excluded: series_break, suspect_value, possible_break (e.g. NGA active 2021-2023, KEN active 2025, ZWE zero run 2020-2023)"})

    s = latest[latest.indicator == "fas_sme_loans_combank_pct_gdp"]
    cur = s[~s.stale]
    facts.append({"fact": "sme_loans_below_3pct_gdp_all",
                  "statement": "Countries whose latest outstanding SME loans from commercial banks are below 3% of GDP",
                  "value": f"{int((s.value < 3).sum())} of {len(s)} reporting countries",
                  "years": f"latest per country, {s.year.min()}-{s.year.max()}", "source": "IMF FAS",
                  "exclusions": "none"})
    facts.append({"fact": "sme_loans_below_3pct_gdp_current",
                  "statement": "Same, only countries whose latest value is 2020 or later",
                  "value": f"{int((cur.value < 3).sum())} of {len(cur)} countries; median {cur.value.median():.2f}% of GDP",
                  "years": f"{cur.year.min()}-{cur.year.max()}", "source": "IMF FAS",
                  "exclusions": "stale: " + ", ".join(f"{r.iso3} {r.year}" for r in s[s.stale].itertuples())})

    fl = pd.read_csv(P / "un_sdg_12_3_1_africa.csv")
    fl = fl[(fl.series == "AG_FLS_PCT") & (fl["product"] == "ALP") & (fl.year == fl.year.max())]
    v = fl.set_index("geo_name").value
    facts.append({"fact": "food_loss_ssa_vs_world",
                  "statement": "Food loss after harvest up to (not incl.) retail, all products: Sub-Saharan Africa vs World",
                  "value": f"SSA {v['Sub-Saharan Africa']:.1f}% vs World {v['World']:.1f}%",
                  "years": str(fl.year.max()), "source": "UN SDG AG_FLS_PCT (FAO)",
                  "exclusions": "regional only; no country values published"})

    out = pd.DataFrame(facts)
    out.to_csv(P / "headline_facts.csv", index=False)
    for f in facts:
        print(f"- {f['statement']}: {f['value']} [{f['years']}]")


if __name__ == "__main__":
    main()

"""Build notebooks/01_problem_eda.ipynb (run, then execute with nbconvert)."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[2]
nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 01 · The problem: reachable but unbanked small businesses

**Question.** Can mobile money reach the small businesses that banks don't lend to, in places where
food loss and energy poverty make resource-saving equipment worth financing?

**Data.** Official sources only (IMF FAS, World Bank Findex / Enterprise Surveys / WDI, UN SDG database,
IRENA). Provenance, licences and known issues: [`data/README.md`](../data/README.md) and
[`data/assumptions/known_data_issues.csv`](../data/assumptions/known_data_issues.csv).

**Rules used throughout.**
* One definition per chart, stated on the chart.
* Missing values stay missing; nothing is filled or interpolated.
* Every flagged observation (`series_break`, `suspect_value`, `possible_break`) is excluded from comparisons. The flags themselves are shown in §2.
* Rebuild the inputs with `python -m src.data.run_all`. Figures are written to `docs/figures/`.
""")
code("""
%matplotlib inline
%config InlineBackend.print_figure_kwargs = {"bbox_inches": "tight", "dpi": 90}
import sys
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))

import pandas as pd
from IPython.display import display
from src.analysis import eda
from src.analysis.focus_countries import build as build_scores

pd.set_option("display.width", 160, "display.max_columns", 20, "display.precision", 2)
kl, names = eda.load()
issues = pd.read_csv(ROOT / "data/assumptions/known_data_issues.csv")
print(f"{kl.iso3.nunique()} countries, {kl.indicator.nunique()} indicators, "
      f"{(kl.flag != '').sum()} flagged observations, {len(issues)} documented issues")
""")

md("## 1. Reach: mobile money agents vs bank branches")
code("""
fig, ab = eda.agents_vs_branches(kl, names)
display(fig)
display(ab[["year", "branches", "agents", "ratio"]].sort_values("ratio", ascending=False).round(1).head(10))
""")
md("""
**Definition:** FAS FA5 *active* mobile money agent outlets vs FA22 commercial-bank branches (excluding HQ),
both per 100,000 adults, in the same country and year. Active agents are used instead of registered ones
because registered counts include dormant outlets (decision D2 in `docs/decisions.md`).
""")
code("""
fig, act = eda.active_share(kl, names)
display(fig)
distinct = act[~act.identical]
print(f"Countries with both counts: {len(act)}; identical counts: {int(act.identical.sum())}; "
      f"median active share where distinct: {distinct.active_share.median():.0f}% "
      f"(IQR {distinct.active_share.quantile(.25):.0f}–{distinct.active_share.quantile(.75):.0f}%)")
""")

md("""
## 2. Data breaks, shown rather than hidden

Two documented breaks in the agent data, plus the full issue register.
""")
code("""
fig = eda.data_breaks(kl)
display(fig)
display(issues[["issue_id", "iso3", "years", "handling"]])
""")
md("""
**Caveats that affect conclusions:**
* **Nigeria:** registered agents jump from 129k (2020) to 10.3M (2021), a definition change. Active agents exist only under the new definition, so Nigeria is left out of every agent comparison. Its *Findex* account data are unaffected.
* **Kenya 2025:** active = registered = 473,536, so Kenya uses 2024.
* **Zimbabwe 2020–23:** exactly 0 agents reported after 59,219 in 2019. This is a reporting gap, so Zimbabwe uses 2019.
""")

md("## 3. The credit gap: SME lending")
code("""
fig, sme = eda.sme_lending(kl, names)
display(fig)
cur = sme[~sme.stale]
print(f"Report the series: {len(sme)} of 54. Current (2020+): {len(cur)}. "
      f"Below 3% of GDP: {(cur.value < 3).sum()} of {len(cur)}; median {cur.value.median():.2f}% of GDP.")
""")
md("""
**Definition:** FAS OUTL, commercial banks, counterparty sector `SMES`, % of GDP. Values before 2020 are greyed and not counted.
**Gap in the evidence:** 27 of 54 countries report this series, and Uganda (a focus country) is not one of them.
""")

md("## 4. Accounts are common; formal borrowing is rare (Global Findex 2024)")
code("""
fig, fx, _ = eda.findex_gap(kl, names)
display(fig)
fx = fx.assign(gap=fx["account.t.d"] - fx["fin22a"])
print(f"Countries: {len(fx)}. Account ownership median {fx['account.t.d'].median():.0f}%; "
      f"formal borrowing median {fx['fin22a'].median():.0f}% (max {fx['fin22a'].max():.0f}%).")
display(fx.loc[[c for c in eda.FOCUS if c in fx.index]].round(1))
""")
code("""
# Why firms don't borrow: collateral (Enterprise Surveys; survey years vary, all <= 2020)
es = eda.clean(kl, "IC.FRM.FIN.FIN10").sort_values("year").groupby("iso3").tail(1)
es11 = eda.clean(kl, "IC.FRM.FIN.FIN11").sort_values("year").groupby("iso3").tail(1)
print(f"Value of collateral needed for a loan (% of loan): median {es.value.median():.0f}% "
      f"across {len(es)} countries (survey years {es.year.min()}–{es.year.max()}).")
print(f"Share of loans requiring collateral: median {es11.value.median():.0f}% across {len(es11)} countries.")
""")

md("## 5. Why resource-saving equipment: food loss and energy access")
code("""
fig, fl = eda.food_loss_regions()
display(fig)
fig, el = eda.rural_electricity(kl, names)
display(fig)
ir = pd.read_csv(ROOT / "data/processed/irena_africa_energy.csv").query("year == 2024").set_index("iso3")
print(f"Rural electricity below 25%: {(el.value < 25).sum()} of {len(el)} countries.")
print(f"Oil-fired share of electricity above 50% (IRENA 2024): {(ir.oil_share_elec_prod_pct > 50).sum()} of {len(ir)} countries.")
display(pd.DataFrame({"rural_elec_pct": el.value, "oil_share_elec_2024": ir.oil_share_elec_prod_pct}).loc[eda.FOCUS].round(1))
""")
md("""
**Food loss is regional only.** SDG 12.3.1a has no African country values. Country rows elsewhere in the project carry
their M49 sub-region's value, labelled as regional (`data/processed/food_loss_regional_proxy.csv`).
""")

md("""
## 6. Focus countries

Scored in `src/analysis/focus_countries.py` (percentile ranks):
`reach + credit_gap + 0.5 × food_loss + 0.5 × energy_gap`. The credit gap averages FAS SME loans % of GDP (2020+) and the
Enterprise Surveys share of firms with a bank loan, whichever exist.
""")
code("""
sc = build_scores()
W = {"brief (1,1,.5,.5)": (1, 1, .5, .5), "equal": (1, 1, 1, 1), "reach+credit only": (1, 1, 0, 0),
     "credit-heavy": (1, 2, .5, .5), "impact-heavy": (1, 1, 1.5, 1.5)}
ranks = pd.DataFrame({k: (a*sc.r_reach + b*sc.r_credit_gap + c*sc.r_food_loss.fillna(.5)
                          + e*sc.r_energy_gap.fillna(.5)).rank(ascending=False).astype(int)
                      for k, (a, b, c, e) in W.items()})
ranks["median_rank"] = ranks.median(axis=1)
out = ranks.join(sc[["country", "mm_account_pct", "sme_loans_pct_gdp", "firms_bank_loan_pct", "es_year",
                     "rural_elec_pct", "food_loss_pct_subregion"]]).sort_values("median_rank")
display(out.head(12))
display(out.loc[eda.FOCUS])
""")
md("""
**Chosen: Nigeria, Senegal, Uganda, DR Congo** (decision D3; pilot country Nigeria, D4).
The ranking is **weight-sensitive** (Gabon goes from 1st to 20th, and rests on a 2009 survey), so the choice also required
current data and coverage of West, East and Central Africa:

| Country | Reach | Credit gap | Impact need |
|---|---|---|---|
| Nigeria | 63% have an account (Findex 2024) | SME loans **0.04% of GDP**, the lowest of all reporters | West Africa food loss 26.9%; rural electricity 24% |
| Senegal | 67% mobile money accounts; clean, current data | SME loans 3.5% of GDP | **70% of electricity oil-fired** |
| Uganda | 68% mobile money; 1,153× more active agents than branches | 9.7% of firms have a bank loan (2013, stale) | 45% rural electricity |
| DR Congo | 35% mobile money | SME loans 1.15% of GDP | **1% rural electricity** |
""")

md("""
## 7. Key insights

**1. The distribution channel already exists.** Active mobile money agents outnumber bank branches in **36 of 38**
countries, by a median of **226×** per adult.
*So what:* a lender does not need branches to reach small businesses; agents can handle onboarding, disbursement and repayment.
*Recommendation:* deliver loans through mobile money and agents, and underwrite on mobile money transaction history.

**2. Accounts are not turning into credit.** In 24 of 40 countries at least half of adults have an account, yet formal borrowing
is **under 20% everywhere** (Findex 2024). SME lending is below **3% of GDP in 10 of 23** countries with current data,
and **0.04%** in Nigeria. Enterprise Surveys show that **86%** of firm loans need collateral, worth a median **216%** of the loan (43 countries, surveys 2006–2020, so dated).
*So what:* the barrier is not access to an account but missing credit information and collateral.
*Recommendation:* score on cash-flow (transaction) data and let the financed asset serve as collateral (lease or rent-to-own).

**3. The same SMEs face high food loss and costly or no energy.** Africa's sub-regions lose **16–27%** of food after harvest
against **13%** worldwide. In 17 countries fewer than a quarter of rural people have electricity, and in 13 countries more
than half of electricity is oil-fired.
*So what:* solar cold storage, milk chilling and solar pumping pay back through avoided loss and fuel, and the same
cash flows repay the loan.
*Recommendation:* lend for these assets first, and report food loss avoided and CO₂ saved per loan.

**4. The evidence base is thin, so measurement has to be built in.** Only 27 of 54 countries report SME lending, food loss
exists only by region, and the agent data have breaks (Nigeria, Kenya, Zimbabwe).
*So what:* impact claims must show ranges and sources.
*Recommendation:* log impact data for every loan. For solar dryers, whose loss reduction no study quantifies (decision D1), the
portfolio itself produces the missing evidence.
""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = ROOT / "notebooks" / "01_problem_eda.ipynb"
out.parent.mkdir(exist_ok=True)
nbf.write(nb, out)
print("wrote", out)

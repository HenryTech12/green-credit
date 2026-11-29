"""Build notebooks/02_impact.ipynb (then execute with nbconvert)."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[2]
nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md("""
# 02 · Impact and business case: a 1,000-SME pilot in Nigeria

> **SYNTHETIC applicants – illustrative only.** The 1,000 applicants are drawn from the credit model's held-out synthetic test set.
> Impact figures come from cited public sources (`data/assumptions/impact_parameters.csv`).
> Every pilot assumption is listed in `data/assumptions/pilot_assumptions.csv` and shown below.

**Set-up** (decisions in `docs/decisions.md`):
* **Who lends (D5):** a licensed partner lender holds the loans; Green SME Credit is the platform.
* **Terms (D6):** asset-backed loans at 22%, cost of funds 11.27% (Nigeria deposit rate, WDI 2025), 15% down payment, 36 months (60 for cold rooms and 4 kWp pumps).
* **Assets (D1):** cold rooms, milk chillers, solar pumps (small and 4 kWp), plus solar dryers as a *measured* asset whose impact is not projected.

**Scenarios:** pessimistic / base / optimistic finance (default stress, loss given default, operating cost), paired with low / base / high impact.
Plus an upside *green credit line* scenario: base case with concessional funding at half the market cost of funds (an illustrative assumption).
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
from src.analysis import pilot, pilot_report as R
pd.set_option("display.width", 160, "display.max_columns", 20, "display.max_colwidth", 90)

res, detail, sample, cfg, assets = pilot.main()
fx = cfg["fx_ngn_per_usd"]["value"]
base = detail["base"]; ap = base[base.approved]
print(f"FX: NGN {fx:,.2f} per USD ({cfg['fx_ngn_per_usd']['source']} {cfg['fx_ngn_per_usd']['year']})")
""")

md("## 1. Assumptions")
code("""
A = pd.read_csv(ROOT / "data/assumptions/pilot_assumptions.csv")
display(A)
""")
code("""
# Impact parameters behind each asset (status: VERIFIED = read from source, DERIVED = arithmetic on sourced figures)
P = pd.read_csv(ROOT / "data/assumptions/impact_parameters.csv").set_index("param_id")
used = sorted({p for a in assets.values() for k, m in a.items() if isinstance(m, dict) for p in m.get("params", [])})
display(P.loc[[u for u in used if u in P.index], ["parameter", "base", "low", "high", "unit", "status", "page_or_table"]])
""")

md("## 2. The pilot sample and loans issued")
code("""
mix = sample.asset_id.value_counts().rename("applicants").to_frame()
mix["approved"] = ap.asset_id.value_counts()
mix["avg_loan_NGN"] = ap.groupby("asset_id").principal_ngn.mean().round(-3)
mix["term_months"] = ap.groupby("asset_id").months.first()
display(mix)
b = res.loc["base"]
print(f"Approved {int(b.approved)} of {int(b.applicants)} ({b.approval_rate:.1%}) at the {pilot.load()[3]['decision']['threshold_pd']:.1%} break-even cut-off.")
print(f"Loan book NGN {b.loan_book_ngn/1e9:.2f}bn (USD {b.loan_book_usd/1e6:.2f}m).")
print(f"Model check on synthetic outcomes: mean predicted 12-month PD of approved {ap.pd.mean():.2%} vs realised {ap.synthetic_default.mean():.2%}; "
      f"declined applicants realised {base[~base.approved].synthetic_default.mean():.1%}.")
""")

md("""
## 3. Lender economics (partner lender)

Expected cash flows over each loan's life: monthly annuity at 22%; each year's 12-month model PD (× the scenario multiplier) is applied to the surviving balance;
loss = LGD × balance at default; funding cost on the outstanding balance; operating cost; a 2% platform fee at origination.
""")
code("""
cols = ["approved", "loan_book_ngn", "expected_interest_ngn", "funding_cost_ngn", "opex_ngn", "expected_credit_loss_ngn",
        "platform_fees_ngn", "lender_net_ngn", "lender_return_on_book", "expected_loss_rate"]
t = res[cols].copy()
for c in cols[1:8]:
    t[c] = (t[c] / 1e6).round(0)
t = t.rename(columns={c: c.replace("_ngn", " (NGN m)") for c in cols})
display(t)
fig = R.lender_waterfall(res); display(fig)
""")
md("""
* **The lender makes money in every scenario:** a **9.8%** return on the book over the loans' lives in the base case, and **2.2%** in the pessimistic case (50% more defaults, LGD 40%, operating cost 4%).
* **Funding is the largest cost** (about half of interest income). That is why a green credit line matters: funded at half the market cost of funds, the same loans return **22.1%** of the book, or the lender could pass that saving to borrowers.
* **The platform's fees** (2% of principal at origination) come to about **NGN 77m** on this pilot.
""")
code("""
for sc in ["base", "pessimistic", "base_green_line"]:
    r = res.loc[sc]
    print(f"{sc:16s} lender net NGN {r.lender_net_ngn/1e6:8,.0f}m  return on book {r.lender_return_on_book:6.1%}  expected loss {r.expected_loss_rate:5.1%}")
print(f"Platform fees: NGN {res.loc['base'].platform_fees_ngn/1e6:,.0f}m")
""")

md("## 4. SME income gain")
code("""
for sc in ["pessimistic", "base", "optimistic"]:
    r = res.loc[sc]
    print(f"{sc:12s} benefit USD {r.sme_benefit_usd_per_year/1e6:.2f}m / year (NGN {r.sme_benefit_ngn_per_year/1e9:.2f}bn) "
          f"from {int(r.smes_with_quantified_benefit)} SMEs; median benefit / repayment {r.median_benefit_to_repayment:.2f}x")
q = ap[ap.sme_benefit_usd.notna()].assign(benefit_ngn=lambda d: d.sme_benefit_usd * fx,
                                          net_during_loan_ngn=lambda d: d.sme_benefit_usd * fx - d.repay_year_ngn)
display(q.groupby("asset_id")[["benefit_ngn", "repay_year_ngn", "net_during_loan_ngn"]].median().round(-3))
fig, cov = R.coverage_by_asset(detail); display(fig)
""")
md("""
**Reading this:** small solar pumps (2.05×), cold rooms (1.89×) and milk chillers (1.21×) earn more each year than their loan costs, so the equipment repays itself.
The **4 kWp shared pump does not** (0.71×). Its published 5-year payback (IDCOL) ignores interest, and at 22% over 60 months the loan costs more than the pump earns.
Options: a grant share like Bangladesh's programme (50% grant, 35% credit, 15% equity; IRENA 2016 p.20), a longer term, or concessional funding.
After the loan is repaid, the full benefit stays with the business.
""")

md("## 5. Environmental impact (per year, approved loans)")
code("""
env = res.loc[["pessimistic", "base", "optimistic"], ["food_loss_avoided_t_per_year", "co2_avoided_t_per_year", "diesel_avoided_l_per_year",
                                                    "measured_assets_financed"]]
env.index = ["low", "base", "high"]
display(env.round(0))
by_asset = ap.groupby("asset_id")[["food_loss_t", "co2_t", "diesel_l"]].sum(min_count=1).round(0)
display(by_asset)
fig = R.impact_ranges(res); display(fig)
""")
md("""
* **Food loss avoided:** 3,500–19,500 t a year (base about 9,500 t), all from the 50 cold rooms. Low uses FAO's storage-stage loss rate for fruit and vegetables in Sub-Saharan Africa (9%), base adds distribution (24.5% combined), and high is ColdHubs' company-reported 50%.
* **CO₂ avoided:** about 3,400–3,700 t a year, from milk chillers (1.68 t each, FAO) and pumps (4.1–5.2 t small, 20 t for 4 kWp).
* **Diesel avoided:** about 1.4 million litres a year. This is a single programme-based estimate, and smallholder pumps often run on petrol.
* **Solar dryers (284 loans):** no projection. Each loan records before-and-after losses (decision D1).
* All approved equipment is counted as installed for one year. Equipment recovered after a default is assumed to be redeployed.
""")

md("## 6. Scalability: the channel already exists")
code("""
fig, ch = R.scalability(); display(fig)
fas = pd.read_csv(ROOT / "data/processed/imf_fas_africa_long.csv")
sme = fas[(fas.iso3 == "NGA") & (fas.indicator == "OUTL") & (fas.sector == "COMBANK") & (fas.counterparty_sector == "SMES")
          & (fas.type_of_transformation == "XDC") & fas.value.notna()].sort_values("year").iloc[-1]
book = res.loc["base"].loan_book_ngn
print(f"Nigeria: outstanding SME loans of commercial banks NGN {sme.value/1e9:,.1f}bn ({int(sme.year)}, FAS; full units, see FAS_SCALE_ATTR).")
print(f"The 1,000-SME pilot book (NGN {book/1e9:.2f}bn) equals {book/sme.value:.1%} of that stock.")
acc = ch.loc["NGA", "active_mm_accounts"]
rows = []
for n in [1_000, 10_000, 50_000, 100_000]:
    k = n / 1000
    rows.append({"SMEs": n, "share of NGA active mm accounts": n / acc, "loan book NGN bn": book * k / 1e9,
                 "vs NGA bank SME loan stock": book * k / sme.value,
                 "food loss avoided kt/yr (base)": res.loc["base"].food_loss_avoided_t_per_year * k / 1e3,
                 "CO2 avoided kt/yr (base)": res.loc["base"].co2_avoided_t_per_year * k / 1e3})
display(pd.DataFrame(rows).set_index("SMEs").style.format({"share of NGA active mm accounts": "{:.3%}", "loan book NGN bn": "{:,.1f}",
        "vs NGA bank SME loan stock": "{:.0%}", "food loss avoided kt/yr (base)": "{:,.1f}", "CO2 avoided kt/yr (base)": "{:,.1f}"}))
""")
md("""
**Scaling is linear by assumption** (same asset mix, approval rate and impact per loan). It is an order-of-magnitude guide, not a forecast.

* **Reach:** Nigeria alone has about 38 million active mobile money accounts (2023). Uganda has 36 million and 687,000 active agents against 574 bank branches. Senegal has 17 million accounts and 212,000 agents.
* **Credit gap:** the pilot's book equals about **2%** of all SME loans held by Nigerian commercial banks. At 50,000 SMEs it would exceed the whole stock, which shows how small formal SME credit is.
* **Limits:**
  * Partner-lender funding capacity (a green credit line helps).
  * Equipment supply and servicing.
  * Validating the model on real repayment data before any scale-up.
  * Nigerian licensing rules (open item, decision D5).
""")

md("""
## 7. Key results

| | Low / pessimistic | **Base** | High / optimistic |
|---|---|---|---|
| Loans approved (of 1,000) | 939 | **939** | 939 |
| Loan book | NGN 3.85bn | **NGN 3.85bn (USD 2.5m)** | NGN 3.85bn |
| Lender net return on book (life of loans) | 2.2% | **9.8%** | 13.8% |
| SME benefit, USD per year | 0.96m | **1.19m** | 1.34m |
| Food loss avoided, t per year | 3,500 | **9,500** | 19,500 |
| CO₂ avoided, t per year | 3,400 | **3,500** | 3,700 |
| Diesel avoided, litres per year | 1.40m | **1.40m** | 1.40m |

Figures are rounded from the tables above (generated, not typed). The final cell checks that they match.
""")
code("""
chk = {
    "approved": (int(res.loc["base"].approved), 939),
    "book_bn": (round(res.loc["base"].loan_book_ngn / 1e9, 2), 3.85),
    "ret_pess": (round(100 * res.loc["pessimistic"].lender_return_on_book, 1), 2.2),
    "ret_base": (round(100 * res.loc["base"].lender_return_on_book, 1), 9.8),
    "ret_opt": (round(100 * res.loc["optimistic"].lender_return_on_book, 1), 13.8),
    "food_base_t": (round(res.loc["base"].food_loss_avoided_t_per_year, -2), 9500),
    "co2_base_t": (round(res.loc["base"].co2_avoided_t_per_year, -2), 3500),
    "ret_green": (round(100 * res.loc["base_green_line"].lender_return_on_book, 1), 22.1),
    "fees_m": (round(res.loc["base"].platform_fees_ngn / 1e6), 77),
}
bad = {k: v for k, v in chk.items() if v[0] != v[1]}
assert not bad, f"Key-results table out of date: {bad}"
print("Key-results table matches the computed values.")
""")

nb["cells"] = C
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = ROOT / "notebooks" / "02_impact.ipynb"
nbf.write(nb, out)
print("wrote", out)

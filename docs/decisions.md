# Decisions log

Decisions made by the team, with the evidence behind each.

## D1. Assets financed in the prototype (2026-11-29)

**Decision:** three assets with quantified impact, plus solar dryers as a "measured asset".

| Asset | Impact shown | Main sources (see `data/assumptions/impact_parameters.csv`) |
|---|---|---|
| Solar walk-in cold room | Food loss avoided, income | UNEP & FAO 2022 (Box 29, company-reported, used as the **high** case); FAO 2011 SSA loss shares (low case) |
| Milk chiller (solar or biogas) | Milk loss, income, CO₂ | FAO SOFA 2019, Box 30 |
| Solar water pump | Diesel/CO₂ avoided, income | IRENA 2016; IPCC 2006; FAO/GACSA 2017 |
| Solar dryer | **"Impact not yet quantified"** | Matavel et al. 2021: SSA evidence is too thin to quantify loss reduction or cost |

For solar dryers, every loan records before-and-after losses, so the portfolio generates the evidence that the literature lacks. No made-up impact number is shown for dryers.

## D2. Headline statistic (2026-11-29)

**Decision:** "Active mobile money agents outnumber commercial bank branches in **36 of 38** African countries, by a median of **226×**" (both per 100,000 adults, same country and year, flagged observations excluded; `data/processed/headline_facts.csv`).

*Update, same day:* this was first decided as "36 of 39, 230×". Nigeria's active-agent series was then found to start only after its 2021 definition change (17.8 million agents in 2023), so it is excluded as not comparable (→ 35 of 38). Then Zimbabwe's reported drop to exactly 0 active agents in 2020–2023 (after 59,219 in 2019) was flagged as a reporting gap, and the headline was aligned with the charts so both exclude every flagged observation. Zimbabwe now uses 2019 (→ **36 of 38, 226×**). The decision (use active agents) is unchanged; only the figure moved.

**Why active, not registered:** registered counts include dormant agents. Active agents are the ones generating the transaction history our credit score uses. The registered-agent version (39 of 42, 290×) is kept as a robustness check.

## D3. Focus countries (2026-11-29)

**Decision:** Nigeria (NGA), Senegal (SEN), Uganda (UGA), DR Congo (COD).

Scored in `src/analysis/focus_countries.py` (`data/processed/focus_country_scores.csv`) on mobile money reach, SME credit gap, regional food loss and rural electricity gap. The ranking is **sensitive to weights**: Gabon ranks 1st under the brief's weights but 20th when impact is weighted up, and its credit figure is a 2009 survey. So the choice combined three tests: consistently ranked high, current and unflagged data, and a coherent story across regions.

| Country | Why |
|---|---|
| Nigeria | Lowest SME credit of all reporters (0.04% of GDP, 2025); West Africa food loss 26.9% (highest sub-region). Caveat: agent data flagged (definition change). |
| Senegal | 67% of adults have mobile money (2024); clean, current data; 70% of electricity is oil-fired, so solar assets displace fossil fuel |
| Uganda | 68% mobile money ownership; 2,350 active agents per 100,000 adults; only 9.7% of firms have a bank loan (2013 survey, stale) |
| DR Congo | 1% rural electricity access; SME loans 1.15% of GDP (2025); no active-agent data |

## D4. Pilot country (2026-11-29)

**Decision:** Nigeria, for the 1,000-SME pilot in Phase 5. The ColdHubs cold-room evidence comes from Nigeria, current local-currency SME data exist, and it has the largest SME credit gap. Because Nigeria's agent counts are flagged, the distribution-channel size will use Findex and registered-account data, with a note.

## D5. Who lends: platform + licensed partner lender (2026-11-29)

**Decision:** Green SME Credit is a **fintech platform, not a lender**. Loans are made and held by a **licensed partner lender** (illustratively a microfinance bank or commercial bank). No real institution is named; every reference in the app says "illustrative".

| Role | Who | Responsibilities |
|---|---|---|
| Lender | Licensed partner lender (e.g. microfinance bank or commercial bank) | Provides the capital, holds the loan and the default risk, meets lending regulation, its officers make every credit decision |
| Platform | Green SME Credit | Credit scoring from mobile money data, officer workflow and audit log, impact measurement and reporting |
| Mobile money operator | The applicant's existing provider | Shares transaction history **with the customer's consent**; pays out and collects repayments through its agents |
| Equipment supplier | Solar / cold-chain vendors | Installs and services equipment; helps recover it on default (rent-to-own) |
| Funders (optional) | Development finance institutions, climate funds | Cheaper green credit lines or partial grants that lower the borrower's cost |

**Why:** the brief asks how *fintech providers* can expand access to finance, and partnering with a licensed lender is the usual route. It also mirrors our sources: IDCOL in Bangladesh lends through partner organisations and blends credit with grants (IRENA 2016, Box 5 and p.20), and SunFarmer's rent-to-own model uses cooperatives to collect payments (IRENA 2016, Box 6).

**Open item, to verify before the pitch:** which licence types may lend in Nigeria under current Central Bank of Nigeria rules (e.g. whether payment service banks may lend). This was not checked in this project.

## D6. Financing structure and loan terms (2026-11-29)

**Decision:** asset-backed loans at a **22% risk-based rate**, funded at market cost. A concessional green credit line is shown only as an upside scenario. **60-month terms** for solar cold rooms and 4 kWp shared pumps; **36 months** for the other assets.

**Evidence that prompted it:** sourcing the lender's cost of funds (Nigeria deposit rate **11.27%**, WDI FR.INR.DPST 2025) showed that the earlier 8% combined-cost assumption was too low. With an 18.45% rate (bank average, WDI 2025), 3% operating cost (assumption) and 50% loss on default, the lender breaks even on only **38%** of applicants:

| Structure | Profitable share of applicants (test set) |
|---|---|
| 18.45%, LGD 50% | 38% |
| 18.45%, LGD 30% (equipment recovered) | 72% |
| 22%, LGD 50% | 77% |
| **22%, LGD 30% (chosen)** | **94%** |

**Consequences:**
* The model cut-off becomes the break-even PD (22% − 11.27% − 3%) / (that + 30%) = **20.5%** (was 17.3%). Recommendations on the test set: approve 85%, manual review 13%, decline 2%.
* Loss given default of 30% and operating cost of 3% are **assumptions**. The 60-month term is an assumption, supported by the 5-year payback IRENA reports for 4 kWp pumps (IDCOL).
* The SME credit gap is mostly a pricing and collateral problem: at average bank terms most applicants are unprofitable to serve. Asset-backed lending and risk-based pricing close most of it.

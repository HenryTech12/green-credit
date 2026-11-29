# Pitch deck outline: Green SME Credit (12 slides)

**Team Phantom**: Fakorode Henry (Software engineer) · Isaiah Oluwadamilare (Project manager)
Rules: one PDF, **12 slides maximum**, team name and all members on the title slide. Every chart is in `docs/figures/`.
Put **"SYNTHETIC – illustrative only"** on every slide that shows the model, the app or the pilot (slides 6–9).

| # | Slide | Headline (say it in one breath) | Supporting visual |
|---|---|---|---|
| 1 | **Title and team** | **Green SME Credit:** mobile money history → loans for equipment that cuts food loss and energy use | Logo; **Team Phantom: Fakorode Henry (Software engineer), Isaiah Oluwadamilare (Project manager)**; live demo URL; "10Alytics Global Hackathon · Finance · SDG 12" |
| 2 | **Problem** | Small businesses are reachable through mobile money, but they can't borrow, even for equipment that would save food and fuel | `05_findex_account_vs_borrowing.png` (accounts are common; formal borrowing under 20% everywhere) |
| 3 | **Evidence** | Active mobile money agents outnumber bank branches in **36 of 38** African countries, by a median **226×**, while SME lending is **under 3% of GDP** in 10 of 23 | `01_agents_vs_branches.png` (main); inset `04_sme_lending_pct_gdp.png` |
| 4 | **Root cause** | Lenders lack credit data and demand collateral (86% of loans, a median 216% of the loan). At average bank terms, only **38%** of applicants are profitable to serve | Simple table: 38% → 72% → 77% → 94% profitable as asset-backing and risk-based pricing are added (`docs/decisions.md` D6) |
| 5 | **Solution** | Score on mobile money history; finance equipment that pays for itself; a human decides every loan | Four icons: score → equipment → human decision → measured impact; partner-lender model (platform, licensed lender, mobile money operator, supplier, green funder) |
| 6 | **How it works** | 12 months of transactions → 8 explainable features → default probability with a 90% range and plain-language reasons → officer decision with a reason code | `app_02_officer_review.png` (score, range, cut-off, reasons) |
| 7 | **Live demo screenshots** | Three views: business owner, loan officer, portfolio & impact; works on a phone | `app_01_owner.png`, `app_03_portfolio.png`, `app_05_owner_mobile.png` |
| 8 | **Model and governance** | Simple, calibrated and fair by design: AUC 0.66, calibrated in all deciles; gender and location aren't inputs; a human approves or overrides every loan with a logged reason | `10_model_roc_calibration.png` + `12_model_fairness.png`. Say plainly: synthetic data; rural repaid-borrower approval gap 3.7 pp, monitored |
| 9 | **Impact (financial and environmental)** | 1,000 SMEs in Nigeria: 939 loans, the lender earns 9.8%, SMEs gain USD 1.2m/yr, ~9,500 t food loss and ~3,500 t CO₂ avoided each year | `21_pilot_impact_ranges.png` (low/base/high) + `20_pilot_lender_economics.png` |
| 10 | **Scalability** | The channel already exists: 38m active mobile money accounts in Nigeria; 687k agents vs 574 bank branches in Uganda. The pilot's book alone equals 2.2% of Nigeria's bank SME lending | `23_scalability_channel.png`; scale table from `notebooks/02_impact.ipynb` §6 |
| 11 | **Roadmap and pilot** | 6-month pilot with one licensed lender and one mobile money operator in Nigeria, then Senegal, Uganda and DR Congo | Timeline: (1) partner MoU + Nigerian licence check, (2) consent-based data access, (3) retrain on real repayments, (4) 1,000-loan pilot with impact measurement (solar dryers measured), (5) green credit line for the 4 kWp pump gap |
| 12 | **Ask and close** | We're looking for a partner lender, a mobile money operator and a green credit line to put 1,000 green loans to work | Three asks as cards; one closing line: "The customers are already on mobile money. Let's lend to them for equipment that pays for itself." Demo URL + GitHub link |

## Speaker notes (key numbers and their sources)
* **Slides 2–3:** IMF FAS 9.0.0 (agents, branches, SME lending); Findex 2024; flagged data excluded (Nigeria agent definition change, Kenya 2025, Zimbabwe zero reports).
* **Slide 4:** Enterprise Surveys FIN10/FIN11 (2006–2020 surveys); WDI lending rate 18.45% and deposit rate 11.27% (Nigeria 2025); operating cost 3% and loss on default are assumptions.
* **Slide 8:** model card (`docs/model_card.md`); cut-off 20.5% = the partner lender's break-even.
* **Slide 9:** `notebooks/02_impact.ipynb`. Cold-room food loss: low FAO storage loss 9%, base 24.5% (storage + distribution), high ColdHubs 50% (company-reported). CO₂: FAO SOFA 2019 (milk chillers), IRENA 2016 / GACSA (pumps). Solar dryers are measured, not projected.
* **Honesty lines to keep:**
  * Borrowers are synthetic.
  * Food loss data exist only by region.
  * The 4 kWp shared pump needs a grant share or cheaper funding (0.71× coverage).

## Judging criteria → slides
| Criterion (weight) | Slides |
|---|---|
| Problem relevance & understanding (20%) | 2, 3, 4 |
| Innovation & creativity (20%) | 5, 6, 8 (measured assets, consent-based scoring, human-in-the-loop) |
| Technical implementation (20%) | 6, 7, 8 (+ live demo) |
| Impact & scalability (20%) | 9, 10, 11 |
| UX & product design (10%) | 7 |
| Presentation & pitch (10%) | whole deck, 12 |

# Green SME Credit

**Team Phantom** · 10Alytics Global Hackathon 2026, Finance track (SDG 12: responsible consumption and production)

| Member | Role |
|---|---|
| Fakorode Henry | Software engineer |
| Isaiah Oluwadamilare | Project manager |

> **Small businesses in Africa already transact through mobile money. We use that history to give them credit for equipment that cuts food waste and energy use.**

**Live demo:** https://henrytech12.github.io/green-credit/ (static site, no login) ·
**Pitch deck outline:** [`docs/pitch_deck_outline.md`](docs/pitch_deck_outline.md) ·
**Demo script:** [`docs/demo_script.md`](docs/demo_script.md) ·
**Submission checklist:** [`docs/submission_checklist.md`](docs/submission_checklist.md)

> ⚠️ **SYNTHETIC – illustrative only.** No public mobile money transaction data exist, so every business, transaction and credit score in the prototype is simulated. All country statistics and impact figures come from cited official or peer-reviewed sources.

---

## 1. Problem

Small businesses can be reached through mobile money, but they can't borrow, including for equipment that saves resources.

| Evidence (official data) | Source |
|---|---|
| **Active mobile money agents outnumber commercial bank branches in 36 of 38 African countries**, by a median of **226×** per adult | IMF Financial Access Survey (FAS) |
| Outstanding SME loans from commercial banks are **below 3% of GDP in 10 of 23** countries with current data; **0.04%** in Nigeria (2025) | IMF FAS |
| In 24 of 40 countries at least half of adults have an account, but **under 20% borrow from a formal lender** anywhere | World Bank Global Findex 2024 |
| **86%** of firm loans need collateral, worth a median **216%** of the loan | World Bank Enterprise Surveys (2006–2020) |
| Africa's sub-regions lose **16–27%** of food after harvest, against **13%** worldwide | UN SDG 12.3.1 (FAO) |
| In **17** countries under a quarter of rural people have electricity; in **13**, over half of electricity is oil-fired | World Bank WDI; IRENA 2026 |

**Root cause:** at average bank terms, most small borrowers are unprofitable to serve. With Nigeria's 18.45% lending rate and 11.27% deposit rate, a lender breaks even on only **38%** of our (synthetic) applicants. The barrier isn't access to an account; it's missing credit information and collateral.

## 2. Solution

A credit platform that:
1. **Scores** small businesses on 12 months of mobile money history (income level and regularity, balances, account age, trend, seasonality). Each score comes with plain-language reasons and a confidence range.
2. **Finances equipment that pays for itself**: solar cold rooms, milk chillers and solar pumps. The equipment secures the loan (rent-to-own), so no land or house is needed as collateral.
3. **Keeps a human in charge.** A partner-lender officer approves or overrides every loan with a reason code. Low-confidence cases go to manual review. Every action is logged.
4. **Measures impact**: food loss avoided, CO₂ and diesel avoided, and income gained, each as low/base/high ranges with sources. Solar dryers are a *measured asset*: no study quantifies their loss reduction, so each loan records it.

**Who does what** ([decision D5](docs/decisions.md)): Green SME Credit is the **fintech platform**. A **licensed partner lender** (illustrative: a microfinance bank or commercial bank) provides the capital and makes every decision. The applicant's **mobile money provider** shares data with the customer's consent and pays out and collects through its agents. **Equipment suppliers** install and recover equipment. **Green funders** can lower the cost of funds.

## 3. Results

### Pilot business case: 1,000 SMEs in Nigeria ([`notebooks/02_impact.ipynb`](notebooks/02_impact.ipynb))
| | Pessimistic / low | **Base** | Optimistic / high |
|---|---|---|---|
| Loans approved | 939 | **939** | 939 |
| Loan book | NGN 3.85bn | **NGN 3.85bn (USD 2.5m)** | NGN 3.85bn |
| Partner lender's net return on book (loan life) | 2.2% | **9.8%** | 13.8% |
| SME income from the equipment | USD 0.96m/yr | **USD 1.19m/yr** | USD 1.34m/yr |
| Food loss avoided | 3,500 t/yr | **9,500 t/yr** | 19,500 t/yr |
| CO₂ avoided | 3,400 t/yr | **3,500 t/yr** | 3,700 t/yr |
| Diesel avoided | 1.4m L/yr | **1.4m L/yr** | 1.4m L/yr |

* Equipment income covers its own loan repayment for small solar pumps (2.05×), cold rooms (1.89×) and milk chillers (1.21×). The 4 kWp shared pump does **not** (0.71×) without a grant share or cheaper funding.
* A green credit line at half the market cost of funds lifts the lender's return to 22.1%, or the saving can go to borrowers.
* The pilot's loan book equals **2.2% of all SME loans held by Nigerian commercial banks**.
* **Channel:** Nigeria has 38 million active mobile money accounts. Uganda has 687,000 active agents against 574 bank branches.

### Credit model ([`docs/model_card.md`](docs/model_card.md)), trained and tested on SYNTHETIC data
* Logistic regression: AUC **0.66** on held-out data (gradient-boosted benchmark 0.63); calibrated within 95% intervals in all 10 deciles.
* Cut-off = the partner lender's break-even default probability, **20.5%** (22% rate, 11.27% cost of funds, 3% operating cost, 30% loss on default).
* Recommendations: approve 85%, manual review 13%, decline 2%.
* **Fairness:** gender and location are not inputs. Approval-rate ratios are 0.99 (women/men) and 0.97 (rural/urban). Rural applicants who repaid are approved 3.7 percentage points less often, because the model rewards turnover. This is reported, and monitored in the app.

## 4. Try it

**Online:** https://henrytech12.github.io/green-credit/

**Locally** (Python 3.13; Node 20 only for the parity test):
```bash
git clone https://github.com/HenryTech12/green-credit && cd green-credit
python -m http.server 8000 -d app          # open http://localhost:8000
```

**The three views:**
1. **Business owner:** pick a demo business and equipment, see the loan, affordability, projected impact with sources, and the model's reasons; apply.
2. **Loan officer:** queue with scores, confidence and reasons; approve or override with a reason code; action log with undo and CSV export.
3. **Portfolio & impact:** loan book, expected loss, overrides, summed impact ranges, decisions by group.

## 5. Reproduce everything

```bash
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m src.data.run_all --download      # re-download official data (or omit --download to rebuild from data/raw)
python -m src.model.synthetic              # SYNTHETIC SME data (fixed seed; byte-identical)
python -m src.model.report                 # train, evaluate, export model JSON, figures, model card
python -m src.app.build_app_data           # app data from impact_parameters.csv
node src/model/check_js_parity.mjs         # browser scoring == Python for all 1,800 test applicants
python src/analysis/build_nb01.py && python src/analysis/build_nb02.py
jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
```
Raw downloads are checksummed (`cd data/raw && sha256sum -c SHA256SUMS`), and every request is logged in `data/raw/download_log.csv`.

## 6. Deploy (GitHub Pages)

`.github/workflows/pages.yml` runs the scoring parity test, then publishes `app/` on every push to `main` that touches it.
**One-time setup:** repository **Settings → Pages → Build and deployment → Source: GitHub Actions**, then re-run the workflow (Actions → *Deploy app to GitHub Pages* → *Run workflow*).
The site is served at `https://<owner>.github.io/<repo>/`. All paths are relative, so it works under that sub-path.

## 7. Repository structure

```
app/                     static web prototype (HTML, CSS, vanilla JS modules) → GitHub Pages
  js/scoring.js          browser scoring (identical to Python)    model/credit_model.json
  data/                  assets.json, config.json, applicants.json (synthetic), impact_parameters.csv
data/
  raw/                   unchanged downloads + SHA256SUMS + download_log.csv
  processed/             tidy CSVs (rebuilt by src/data/run_all.py)
  assumptions/           impact_parameters.csv, pilot_assumptions.csv, synthetic_assumptions.csv, known_data_issues.csv
  synthetic/             synthetic_* SME data (SYNTHETIC – illustrative only)
  README.md              every source: URL, date, licence, citation, coverage, gaps
docs/                    decisions.md, model_card.md, pitch_deck_outline.md, demo_script.md, submission_checklist.md, figures/
notebooks/               01_problem_eda.ipynb, 02_impact.ipynb (both run top to bottom)
src/data/                download, process, flag, coverage
src/model/               synthetic data, training, evaluation, parity test
src/analysis/            EDA charts, focus-country scoring, pilot model, notebook builders
src/app/                 builds the app's data files
```

## 8. Data sources and licences

Full details (URLs, download date 2026-11-29, licences, coverage, gaps) are in [`data/README.md`](data/README.md).

| Source | Used for | Licence / terms |
|---|---|---|
| IMF Financial Access Survey (IMF.STA:FAS 9.0.0) | Agents, branches, mobile money accounts and transactions, SME lending | IMF copyright and usage terms; dataset marked public-open |
| World Bank Global Findex, Enterprise Surveys (country level), WDI | Accounts, borrowing, collateral, electricity, deposit and lending rates, FX, NPLs | CC BY 4.0 |
| UN SDG Global Database (12.3.1, custodian FAO) | Food loss % (regions only) | UN data terms, attribution |
| IRENA Renewable Energy Statistics 2026; IRENA 2016 *Solar pumping for irrigation* | Oil share of power, off-grid solar; pump costs and savings | © IRENA, free use with attribution |
| FAO 2011; FAO SOFA 2019; UNEP & FAO 2022 *Sustainable Food Cold Chains*; FAO/GACSA 2017 | Loss rates, cold-room and milk-chiller figures, emission factors | © FAO / CC BY-NC-SA 3.0 IGO |
| IPCC 2006 Guidelines, Vol. 2 | Diesel CO₂ factors | © IPCC, free public download |
| Matavel et al. 2021 (CC BY 4.0); Venkatesh et al. 2025 (CC BY-NC-ND 4.0) | Evidence on solar dryers (why their impact is not quantified) | as stated |

## 9. Methodology (short)

* **Data rules:**
  * Official public sources only. No login walls were bypassed (UNEP's site served a bot check, so we used FAO's copy).
  * Indicator codes checked against each source's own metadata.
  * Missing values are never filled; 14 documented data issues are flagged, not hidden (`data/assumptions/known_data_issues.csv`).
  * A data finding: FAS "millions" series (SCALE=6) are already in full units. This is checked automatically.
* **Focus countries:** Nigeria (pilot), Senegal, Uganda and DR Congo, scored on reach, credit gap, food loss and energy gap. The ranking is sensitive to weights, so it is reported with a sensitivity check (decision D3).
* **Impact:** 60 parameters, each with citation, page and URL (`impact_parameters.csv`): 51 verified, 6 derived, 3 deliberately unquantified.
* **Decisions:** `docs/decisions.md` (D1–D6) records each choice and the evidence behind it.

## 10. Limitations

* **Synthetic borrowers.** Model performance and pilot repayment are illustrative; real validation needs real repayment data, collected with customer consent.
* **Food loss is regional only.** No African country has an SDG 12.3.1a value; country views use their sub-region's figure, labelled as such.
* **Some impact figures are single sources or company-reported.** ColdHubs' figures are used only as the high case. Solar dryer impact is not quantified.
* **Assumptions drive the lender economics:** operating cost, loss on default, platform fee and the green-line rate are assumptions, listed in `data/assumptions/pilot_assumptions.csv`.
* **Licensing not verified.** Which institutions may lend in Nigeria under current central bank rules was not checked (open item in D5).
* **Fairness gap.** The model favours larger turnover, which slightly disadvantages rural applicants; it is mitigated by human review and monitoring, not removed.

## Licence

Code: MIT (see `LICENSE`). Third-party data and documents keep their own licences (section 8).

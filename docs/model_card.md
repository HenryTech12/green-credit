# Model card: green SME credit score

> **SYNTHETIC – illustrative only.** This model was trained and tested on simulated data.
> Its metrics show that the method works; they say **nothing** about how it would perform on real borrowers.

## Purpose and use
* **Recommends** approve / decline / manual review for loans that finance resource-saving equipment for small businesses, using 12 months of mobile money history.
* **Humans decide.** A loan officer approves or overrides every application and must pick a reason code; every action is logged (prototype, Phase 4).
* **Not for** automatic decisions, pricing individual borrowers, or any real lending without validation on real repayment data.

## Data
* `data/synthetic/synthetic_sme_profiles.csv`: 6,000 simulated Nigerian SMEs (seed 20261129); 12 months of transactions in `synthetic_sme_monthly.csv`.
* Parameters and their sources: `data/assumptions/synthetic_assumptions.csv`. Transaction frequency and ticket size are anchored on IMF FAS; the default rate (10%) is anchored on Nigeria's bank NPL ratio (8.1%, WDI 2025). Most other parameters are assumptions.
* The outcome is generated from **hidden** business traits. The model sees only transaction-derived features, as a lender would.
* 70/30 stratified train/test split. Test set: 1,800 applicants, 10.3% defaulted.

## Model
Logistic regression on standardised features (L2, C = 1). Chosen for explainability: each applicant's reasons are exact feature contributions (coefficient × standardised value).
A small gradient-boosted model was trained as a benchmark only.

| Feature | Meaning | Coefficient (per SD) | Direction |
|---|---|---|---|
| `log_avg_inflow` | Average monthly inflow | -0.415 | lowers risk |
| `balance_to_inflow` | Balance / monthly inflow | -0.222 | lowers risk |
| `tenure_months` | Account age (months) | -0.136 | lowers risk |
| `low_balance_share` | Months near-empty | +0.134 | raises risk |
| `inflow_cv` | Income variability (CV) | +0.127 | raises risk |
| `active_month_share` | Months with income | -0.076 | lowers risk |
| `inflow_trend` | Monthly income trend | -0.063 | lowers risk |
| `seasonality` | Seasonality (log peak/trough) | -0.040 | lowers risk |

`log_txn_per_month` is kept in the data but excluded from the model. It is almost collinear with inflow size and took a counter-intuitive sign, which would produce nonsensical reasons.
Seasonality has a near-zero weight, so **seasonal businesses (e.g. agri-processing) are not penalised**. This matches the simulation, where seasonality does not cause default.

## Performance (held-out test set)
| Metric | Value |
|---|---|
| AUC, logistic regression | **0.661** |
| AUC, gradient-boosted benchmark | 0.633 |
| Brier score | 0.0899 |
| Break-even cut-off (PD) | 20.5% |
| Confusion matrix at cut-off | TN 1531, FP 83, FN 156, TP 30 |
| Decision mix after review routing | approve 84.9%, manual review 12.8%, decline 2.3% |

Figures: `docs/figures/10_model_roc_calibration.png`, `11_model_confusion_matrix.png`. Predicted and observed default rates agree within the 95% intervals across the deciles (calibration panel).

**The cut-off** is the partner lender's break-even default probability (decision D6): PD* = m / (m + LGD), with
m = lending rate − cost of funds − operating cost = 22% − 11.27% − 3% = 7.73%.
The lending rate is a risk-based price chosen in D6 (Nigeria's bank average is 18.45%, WDI FR.INR.LEND 2025). Cost of funds is Nigeria's deposit rate (WDI FR.INR.DPST, 2025).
Operating cost is an ASSUMPTION. LGD = 30% is an ASSUMPTION: the financed equipment is recovered on default (rent-to-own).
*Earlier version:* the cut-off was 17.3%, from a combined 8% cost assumption that turned out to be below Nigeria's deposit rate alone. It was corrected once the deposit rate was sourced.
A model this weak (AUC 0.66) catches only a minority of defaults at this cut-off, so the human review step and the asset-as-collateral structure carry real weight.

## Confidence and manual review
* 200 bootstrap refits give each applicant a 90% range for their PD. The app recomputes it in the browser from the exported coefficients.
* **Manual review** if the 90% range crosses the cut-off, the file is thin (under 6 months observed), or fewer than 50% of months have income.

## Fairness check
Owner gender and location are **not** model inputs. In the simulation they change turnover but **not** true default risk, so any gap the model creates is unfair by construction.

| Attribute | Group | n | Actual default | Mean predicted PD | Approval rate | Approval, repaid borrowers | AUC | Manual review |
|---|---|---|---|---|---|---|---|---|
| gender | female | 897 | 9.6% | 10.7% | 93.3% | 95.1% | 0.71 | 12.6% |
| gender | male | 903 | 11.1% | 10.2% | 94.1% | 94.6% | 0.62 | 13.1% |
| location | rural | 911 | 10.1% | 11.1% | 92.2% | 93.0% | 0.67 | 13.9% |
| location | urban | 889 | 10.6% | 9.8% | 95.3% | 96.7% | 0.65 | 11.7% |

* Approval-rate ratio: female/male **0.99**, rural/urban **0.97** (four-fifths rule: ≥ 0.80, passed).
* Equal-opportunity gap (approval of borrowers who repaid): female − male +0.4 pp, rural − urban **-3.7 pp**.
* **Finding:** rural applicants get higher predicted PDs (+1.4 pp) despite a similar actual default rate (-0.5 pp), because the model rewards turnover and rural SMEs are smaller. The gap is small but systematic.
* **Mitigations in the prototype:** human review of every decision, reason codes for overrides, and this check re-run on every retrain. Options before real use: turnover relative to sector and location peers, or a group-aware review of borderline cases. Both need real outcome data to validate.

## Limitations
* Synthetic data: the relationships were assumed, not learned from real borrowers.
* 12-month lookback; no bureau, agent, or loan-history data; no macro shocks.
* Bootstrap ranges capture sampling uncertainty only, not model misspecification.

## Reproduce
```bash
python -m src.model.synthetic        # regenerate synthetic data (fixed seed, byte-identical)
python -m src.model.report           # train, evaluate, export app/model/credit_model.json, figures, this card
node src/model/check_js_parity.mjs   # browser scoring == Python for all test applicants
```
The parity test checks that `app/js/scoring.js` reproduces every test applicant's PD (max difference ~1e-16), 90% range, recommendation and reason texts exactly.

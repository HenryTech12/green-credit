# Green SME Credit: web prototype

Static site (HTML, CSS, vanilla JavaScript modules). No build step and no server code. **All applicants, transactions and scores are SYNTHETIC – illustrative only.**

## Run locally
```bash
python -m http.server 8000 -d app     # then open http://localhost:8000
```
Opening `index.html` straight from disk will not work: browsers block `fetch()` of the data files over `file://`.

## Deploy (GitHub Pages)
`.github/workflows/pages.yml` runs the scoring parity test and publishes this folder on every push to `main` that touches `app/`.
One-time setup: **Settings → Pages → Source: GitHub Actions**. The site appears at `https://<owner>.github.io/<repo>/`.

## Views
| View | What it does |
|---|---|
| Business owner | Shows who lends: a licensed partner lender (illustrative), with the platform as scorer and router (decision D5). Choose a demo business and equipment. See price, loan, monthly repayment, whether the equipment's income covers the repayment, projected impact (low/base/high, with sources), and the plain-language reasons from the credit model. Apply. |
| Loan officer | Queue with model score, 90% range, confidence and reasons. Every loan needs a human decision **and a reason code**; overrides need a note and are flagged. Append-only action log with undo and CSV export. Owner gender is not shown here. |
| Portfolio & impact | Loan book, expected loss, overrides, summed impact ranges of approved loans (unquantified metrics are never counted as zero), and decisions by gender and location. |

## Files
| Path | Content | Built by |
|---|---|---|
| `model/credit_model.json` | Coefficients, scaler, 200 bootstrap fits, cut-off, reason texts | `python -m src.model.report` |
| `data/assets.json` | Per-asset impact (low/base/high) with the parameter IDs behind every number | `python -m src.app.build_app_data` |
| `data/config.json` | Loan terms, exchange rate, reason codes (with sources) | same |
| `data/applicants.json` | 26 synthetic demo applicants from the model's held-out test set | same |
| `data/impact_parameters.csv` | Verbatim copy of `data/assumptions/impact_parameters.csv` (Sources panel) | same |
| `js/scoring.js` | Browser scoring; identical to Python (`node src/model/check_js_parity.mjs`) | — |

State (applications, decisions, log, theme) is kept only in this browser's `localStorage`. *Portfolio → Reset demo data* clears it.

## Checks run
* Scoring parity with Python: 1,800 of 1,800 test applicants identical (PD, range, decision, reasons).
* axe-core 4.10 (WCAG 2.1 A/AA + best practice): 0 violations on all three views, light and dark.
* No horizontal scrolling at 375 px width; tabs work with arrow, Home and End keys; every chart has a text alternative and tooltips.

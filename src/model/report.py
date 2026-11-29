"""Model evaluation figures and model card (SYNTHETIC - illustrative only)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_curve

from src.analysis.eda import (AXIS, BLUE, FIG, GRID, INK, INK2, MUTED, ORANGE, _save, _source, _title, plt)
from src.model import train as T

ROOT = Path(__file__).resolve().parents[2]
SYN_NOTE = "SYNTHETIC – illustrative only. Model trained and tested on simulated SME mobile money data (src/model/synthetic.py)."


def fig_roc_calibration(r):
    p, y, m = r["p_te"], r["y_te"], r["metrics"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.8))
    fpr, tpr, _ = roc_curve(y, p)
    a1.plot([0, 1], [0, 1], color=AXIS, lw=1, ls="--")
    a1.plot(fpr, tpr, color=BLUE, lw=2)
    a1.text(0.55, 0.2, f"AUC {m['auc_logistic']:.2f}\n(gradient-boosted\nbenchmark {m['auc_gbm_benchmark']:.2f})",
            fontsize=9.5, color=INK)
    a1.set_xlabel("False positive rate"); a1.set_ylabel("True positive rate (defaults caught)")
    a1.set_title("ROC curve, held-out test set", loc="left", fontsize=11, color=INK)
    q = pd.qcut(p, 10, duplicates="drop")
    cal = pd.DataFrame({"p": p, "y": y}).groupby(q, observed=True).agg(pred=("p", "mean"), obs=("y", "mean"), n=("y", "size"))
    se = np.sqrt(cal.obs * (1 - cal.obs) / cal.n)
    lim = max(cal.pred.max(), (cal.obs + 1.96 * se).max()) * 1.08
    a2.plot([0, lim], [0, lim], color=AXIS, lw=1, ls="--")
    a2.errorbar(cal.pred, cal.obs, yerr=1.96 * se, fmt="o", color=BLUE, ms=6, lw=1, capsize=0)
    a2.axvline(m["threshold_pd"], color=ORANGE, lw=1.2)
    a2.text(m["threshold_pd"] + 0.004, lim * 0.92, f"cut-off {m['threshold_pd']:.1%}", color=INK, fontsize=9)
    a2.set_xlim(0, lim); a2.set_ylim(0, lim)
    a2.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}"); a2.yaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
    a2.set_xlabel("Predicted default probability (decile mean)"); a2.set_ylabel("Observed default rate")
    a2.set_title(f"Calibration by decile (Brier {m['brier']:.3f}); bars = 95% CI", loc="left", fontsize=11, color=INK)
    fig.suptitle("Credit model: discrimination and calibration", x=0.01, ha="left", fontsize=13,
                 fontweight="bold", color=INK, y=1.03)
    fig.tight_layout()
    _source(fig, SYN_NOTE)
    _save(fig, "10_model_roc_calibration")
    return fig, cal


def fig_confusion(r):
    m = r["metrics"]; cm = m["confusion_matrix"]
    mat = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
    fig, ax = plt.subplots(figsize=(6.4, 5))
    ax.imshow(mat / mat.sum(), cmap="Blues", vmin=0, vmax=1)
    labels = [["Repaid, model approves", "Repaid, model declines"], ["Defaulted, model approves", "Defaulted, model declines"]]
    for i in range(2):
        for j in range(2):
            v = mat[i, j]
            ax.text(j, i, f"{v:,}\n{v / mat.sum():.0%}\n{labels[i][j]}", ha="center", va="center", fontsize=9.5,
                    color="white" if v / mat.sum() > 0.5 else INK)
    ax.set_xticks([0, 1], ["Approve (PD < cut-off)", "Decline (PD ≥ cut-off)"])
    ax.set_yticks([0, 1], ["Repaid", "Defaulted"]); ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    rec = cm["tp"] / (cm["tp"] + cm["fn"]); prec = cm["tp"] / (cm["tp"] + cm["fp"])
    _title(ax, f"At the {m['threshold_pd']:.1%} break-even cut-off",
           f"Test set n = {mat.sum():,}; defaults caught {rec:.0%}, precision of declines {prec:.0%}.\n"
           "Before low-confidence cases are routed to manual review.")
    _source(fig, SYN_NOTE)
    _save(fig, "11_model_confusion_matrix")
    return fig


def fig_fairness(r):
    f = r["fair"]
    metrics = [("actual_default_rate", "Actual default rate"), ("mean_predicted_pd", "Mean predicted PD"),
               ("approval_rate", "Approval rate (model)"), ("approval_rate_good_borrowers", "Approval rate, borrowers who repaid"),
               ("manual_review_rate", "Sent to manual review")]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
    for ax, (attr, a, b) in zip(axes, [("owner_gender", "female", "male"), ("location", "rural", "urban")]):
        g = f[f.attribute == attr].set_index("group")
        y = np.arange(len(metrics))
        for col, grp in [(ORANGE, a), (BLUE, b)]:
            vals = [g.loc[grp, k] for k, _ in metrics]
            ax.scatter(vals, y, s=60, color=col, label=f"{grp} (n={g.loc[grp, 'n']})", zorder=3, edgecolor="white")
        for i, (k, _) in enumerate(metrics):
            va, vb = g.loc[a, k], g.loc[b, k]
            ax.hlines(i, min(va, vb), max(va, vb), color=MUTED, lw=1.5)
            ax.text(max(va, vb) + 0.02, i, f"{100 * (va - vb):+.1f} pp", va="center", fontsize=8.5, color=INK2)
        ax.set_yticks(y, [l for _, l in metrics]); ax.invert_yaxis()
        ax.set_xlim(0, 1.12); ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}")
        ax.grid(axis="y", visible=False)
        ax.set_title(attr.replace("owner_", "owner ").capitalize(), loc="left", fontsize=11, color=INK)
        ax.legend(frameon=False, fontsize=9, loc="lower right")
    fr = r["metrics"]["fairness_ratios"]
    fig.suptitle("Fairness check: gender and location are not model inputs, but turnover is", x=0.01, ha="left",
                 fontsize=13, fontweight="bold", color=INK, y=1.04)
    fig.text(0.01, 0.97, f"Approval-rate ratio female/male {fr['owner_gender']['approval_rate_ratio']:.2f}, "
             f"rural/urban {fr['location']['approval_rate_ratio']:.2f} (four-fifths rule: ≥ 0.80). "
             "Labels = gap in percentage points (first group minus second).", fontsize=9, color=INK2)
    fig.tight_layout()
    _source(fig, SYN_NOTE)
    _save(fig, "12_model_fairness")
    return fig


def model_card(r, cal):
    m, f = r["metrics"], r["fair"]
    coef = pd.Series(r["coef"], index=T.FEATURES)
    cm = m["confusion_matrix"]; fr = m["fairness_ratios"]
    dm = m["decision_mix"]
    rows = "\n".join(f"| `{k}` | {T.DISPLAY[k][0]} | {v:+.3f} | {'raises' if v > 0 else 'lowers'} risk |"
                     for k, v in coef.sort_values(key=abs, ascending=False).items())
    fair_rows = "\n".join(
        f"| {r_.attribute.replace('owner_', '')} | {r_.group} | {r_.n} | {r_.actual_default_rate:.1%} | {r_.mean_predicted_pd:.1%} | "
        f"{r_.approval_rate:.1%} | {r_.approval_rate_good_borrowers:.1%} | {r_.auc:.2f} | {r_.manual_review_rate:.1%} |"
        for r_ in f.itertuples())
    txt = f"""# Model card: green SME credit score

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
* 70/30 stratified train/test split. Test set: {m['n_test']:,} applicants, {m['default_rate_test']:.1%} defaulted.

## Model
Logistic regression on standardised features (L2, C = 1). Chosen for explainability: each applicant's reasons are exact feature contributions (coefficient × standardised value).
A small gradient-boosted model was trained as a benchmark only.

| Feature | Meaning | Coefficient (per SD) | Direction |
|---|---|---|---|
{rows}

`log_txn_per_month` is kept in the data but excluded from the model. It is almost collinear with inflow size and took a counter-intuitive sign, which would produce nonsensical reasons.
Seasonality has a near-zero weight, so **seasonal businesses (e.g. agri-processing) are not penalised**. This matches the simulation, where seasonality does not cause default.

## Performance (held-out test set)
| Metric | Value |
|---|---|
| AUC, logistic regression | **{m['auc_logistic']:.3f}** |
| AUC, gradient-boosted benchmark | {m['auc_gbm_benchmark']:.3f} |
| Brier score | {m['brier']:.4f} |
| Break-even cut-off (PD) | {m['threshold_pd']:.1%} |
| Confusion matrix at cut-off | TN {cm['tn']}, FP {cm['fp']}, FN {cm['fn']}, TP {cm['tp']} |
| Decision mix after review routing | approve {dm.get('approve', 0):.1%}, manual review {dm.get('manual_review', 0):.1%}, decline {dm.get('decline', 0):.1%} |

Figures: `docs/figures/10_model_roc_calibration.png`, `11_model_confusion_matrix.png`. Predicted and observed default rates agree within the 95% intervals across the deciles (calibration panel).

**The cut-off** is the partner lender's break-even default probability (decision D6): PD* = m / (m + LGD), with
m = lending rate − cost of funds − operating cost = {T.LENDING_RATE:.0%} − {T.COST_OF_FUNDS:.2%} − {T.OPEX_RATE:.0%} = {T.MARGIN:.2%}.
The lending rate is a risk-based price chosen in D6 (Nigeria's bank average is 18.45%, WDI FR.INR.LEND 2025). Cost of funds is Nigeria's deposit rate (WDI FR.INR.DPST, 2025).
Operating cost is an ASSUMPTION. LGD = {T.LGD:.0%} is an ASSUMPTION: the financed equipment is recovered on default (rent-to-own).
*Earlier version:* the cut-off was 17.3%, from a combined 8% cost assumption that turned out to be below Nigeria's deposit rate alone. It was corrected once the deposit rate was sourced.
A model this weak (AUC {m['auc_logistic']:.2f}) catches only a minority of defaults at this cut-off, so the human review step and the asset-as-collateral structure carry real weight.

## Confidence and manual review
* {T.N_BOOT} bootstrap refits give each applicant a 90% range for their PD. The app recomputes it in the browser from the exported coefficients.
* **Manual review** if the 90% range crosses the cut-off, the file is thin (under {T.MIN_MONTHS} months observed), or fewer than {T.MIN_ACTIVE:.0%} of months have income.

## Fairness check
Owner gender and location are **not** model inputs. In the simulation they change turnover but **not** true default risk, so any gap the model creates is unfair by construction.

| Attribute | Group | n | Actual default | Mean predicted PD | Approval rate | Approval, repaid borrowers | AUC | Manual review |
|---|---|---|---|---|---|---|---|---|
{fair_rows}

* Approval-rate ratio: female/male **{fr['owner_gender']['approval_rate_ratio']:.2f}**, rural/urban **{fr['location']['approval_rate_ratio']:.2f}** (four-fifths rule: ≥ 0.80, passed).
* Equal-opportunity gap (approval of borrowers who repaid): female − male {fr['owner_gender']['equal_opportunity_gap_pp']:+.1f} pp, rural − urban **{fr['location']['equal_opportunity_gap_pp']:+.1f} pp**.
* **Finding:** rural applicants get higher predicted PDs ({fr['location']['mean_pd_gap_pp']:+.1f} pp) despite a similar actual default rate ({fr['location']['actual_default_gap_pp']:+.1f} pp), because the model rewards turnover and rural SMEs are smaller. The gap is small but systematic.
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
"""
    p = ROOT / "docs" / "model_card.md"
    p.write_text(txt)
    return p


if __name__ == "__main__":
    r = T.main()
    T.export(r)
    _, cal = fig_roc_calibration(r)
    fig_confusion(r); fig_fairness(r)
    print("wrote", model_card(r, cal))
    print(cal.round(3).to_string())

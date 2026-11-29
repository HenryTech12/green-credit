"""Train, evaluate and export the explainable credit-scoring model.

SYNTHETIC - illustrative only. Trained on data/synthetic/synthetic_sme_profiles.csv.

Outputs
  app/model/credit_model.json          coefficients, scaler, thresholds, bootstrap
                                       coefficients, reason texts (browser scoring)
  data/synthetic/synthetic_scored_test.csv  held-out applicants with PD, interval,
                                       decision and reasons (app demo queue)
  docs/model_card.md                   metrics, fairness, limitations
  docs/figures/10-12_*.png             ROC + calibration, confusion matrix, fairness
"""
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, confusion_matrix, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[2]
SYN = ROOT / "data" / "synthetic"
LABEL = "SYNTHETIC - illustrative only"
SEED = 20261129

# log_txn_per_month is kept in the dataset but NOT used: it is almost collinear with
# log_avg_inflow (transactions ~ inflow / average ticket) and took a counter-intuitive
# positive sign when both were included, which would produce nonsensical reasons.
FEATURES = ["log_avg_inflow", "inflow_cv", "active_month_share", "balance_to_inflow",
            "low_balance_share", "tenure_months", "inflow_trend", "seasonality"]

# Plain-language texts describing the applicant's value: (when ABOVE the typical value, when BELOW).
# Whether a reason is listed as a risk or a strength comes from the sign of its contribution
# (coef x standardised value), so the wording is always true whatever sign the model learned.
REASONS = {
    "log_avg_inflow": ("Strong monthly mobile money inflows", "Low monthly mobile money inflows"),
    "inflow_cv": ("Monthly income varies a lot from month to month", "Steady, predictable monthly income"),
    "active_month_share": ("Money comes in every month", "Several months with no incoming payments"),
    "balance_to_inflow": ("Keeps a healthy balance in the account", "Keeps little money in the account"),
    "low_balance_share": ("Account often runs close to empty at month end", "Account rarely runs close to empty"),
    "tenure_months": ("Long mobile money history", "Mobile money account is fairly new"),
    "inflow_trend": ("Income has been growing over the year", "Income has been flat or falling over the year"),
    "seasonality": ("Income is strongly seasonal", "Income is fairly even through the year"),
}
DISPLAY = {  # how to show the raw value next to a reason
    "log_avg_inflow": ("Average monthly inflow", "ngn_exp"), "inflow_cv": ("Income variability (CV)", "num2"),
    "active_month_share": ("Months with income", "pct"), "balance_to_inflow": ("Balance / monthly inflow", "num2"),
    "low_balance_share": ("Months near-empty", "pct"),
    "tenure_months": ("Account age (months)", "int"), "inflow_trend": ("Monthly income trend", "pct_signed"),
    "seasonality": ("Seasonality (log peak/trough)", "num2"),
}

# ---- lender economics for the break-even threshold (decision D6, docs/decisions.md) ----
# Partner lender (D5) lends at a risk-based rate, funded at market cost; the financed
# equipment is repossessed on default (rent-to-own), which lowers the loss given default.
LENDING_RATE = 0.22          # DECISION D6: risk-based rate (Nigeria bank average 18.45%, WDI FR.INR.LEND 2025)
COST_OF_FUNDS = 0.1127       # WDI FR.INR.DPST, Nigeria deposit rate 2025
OPEX_RATE = 0.03             # ASSUMPTION: operating cost, share of principal per year
COST_RATE = COST_OF_FUNDS + OPEX_RATE
LGD = 0.30                   # ASSUMPTION (D6): asset-backed; equipment recovered and resold on default
# Expected margin per loan = (1-PD)*m - PD*LGD, with m = LENDING_RATE - COST_RATE  ->  break-even PD
MARGIN = LENDING_RATE - COST_RATE
THRESHOLD = MARGIN / (MARGIN + LGD)

# ---- low-confidence rules -> manual review -----------------------------------
N_BOOT = 200
MIN_MONTHS = 6          # thin file
MIN_ACTIVE = 0.5        # too few active months to judge


class Scaler:
    def fit(self, X):
        self.mean_, self.std_ = X.mean(0), X.std(0, ddof=0)
        return self

    def transform(self, X):
        return (X - self.mean_) / self.std_


def fit_lr(Z, y):
    return LogisticRegression(C=1.0, max_iter=2000).fit(Z, y)


def pd_from(coef, intercept, Z):
    return 1 / (1 + np.exp(-(Z @ coef + intercept)))


def _r(v):
    """Round half up, identical to JavaScript Math.round (Python's round() is half-to-even)."""
    return int(np.floor(v + 0.5))


def fmt(feat, v):
    kind = DISPLAY[feat][1]
    if kind == "ngn_exp":
        return f"NGN {100 * _r(np.expm1(v) / 100):,}"  # nearest 100 naira
    if kind == "pct":
        return f"{_r(100 * v)}%"
    if kind == "pct_signed":
        return f"{100 * v:+.1f}% per month"
    if kind == "int":
        return f"{_r(v)}"
    return f"{v:.2f}"


def reasons_for(z_row, x_row, coef, k_up=3, k_down=2, min_abs=0.10):
    contrib = coef * z_row
    order = np.argsort(-contrib)
    up = [i for i in order if contrib[i] > min_abs][:k_up]
    down = [i for i in order[::-1] if contrib[i] < -min_abs][:k_down]
    def text(i):
        f = FEATURES[i]
        return f"{REASONS[f][0 if z_row[i] > 0 else 1]} ({DISPLAY[f][0]}: {fmt(f, x_row[i])})"
    return [text(i) for i in up], [text(i) for i in down]


def main():
    df = pd.read_csv(SYN / "synthetic_sme_profiles.csv")
    X, y = df[FEATURES].to_numpy(float), df.defaulted.to_numpy()
    idx_tr, idx_te = train_test_split(np.arange(len(df)), test_size=0.3, stratify=y, random_state=SEED)
    sc = Scaler().fit(X[idx_tr])
    Z = sc.transform(X)
    lr = fit_lr(Z[idx_tr], y[idx_tr])
    coef, b0 = lr.coef_[0], lr.intercept_[0]
    p_te = pd_from(coef, b0, Z[idx_te])
    y_te = y[idx_te]
    auc = roc_auc_score(y_te, p_te)
    brier = brier_score_loss(y_te, p_te)
    gb = HistGradientBoostingClassifier(max_depth=3, max_iter=200, learning_rate=0.05, random_state=SEED).fit(X[idx_tr], y[idx_tr])
    auc_gb = roc_auc_score(y_te, gb.predict_proba(X[idx_te])[:, 1])

    # bootstrap coefficients (scaler fixed) -> per-applicant PD interval
    rng = np.random.default_rng(SEED)
    boots = []
    for _ in range(N_BOOT):
        s = rng.choice(idx_tr, size=len(idx_tr), replace=True)
        m = fit_lr(Z[s], y[s])
        boots.append(np.r_[m.intercept_[0], m.coef_[0]])
    boots = np.array(boots)
    pb = 1 / (1 + np.exp(-(Z[idx_te] @ boots[:, 1:].T + boots[:, 0])))
    lo, hi = np.percentile(pb, 5, axis=1), np.percentile(pb, 95, axis=1)

    te = df.iloc[idx_te].copy()
    te["pd"], te["pd_lo90"], te["pd_hi90"] = p_te, lo, hi
    thin = (te.months_observed < MIN_MONTHS) | (te.active_month_share < MIN_ACTIVE)
    straddle = (lo <= THRESHOLD) & (hi >= THRESHOLD)
    te["low_confidence"] = thin | straddle
    te["confidence_reason"] = np.select(
        [thin, straddle], ["Thin file: under 6 months of history or few active months",
                           "Score is close to the cut-off: the 90% range crosses it"], "")
    te["model_recommendation"] = np.where(te.low_confidence, "manual_review",
                                          np.where(te.pd < THRESHOLD, "approve", "decline"))
    rs = [reasons_for(Z[i], X[i], coef) for i in idx_te]
    te["reasons_risk"] = [" | ".join(r[0]) for r in rs]
    te["reasons_strength"] = [" | ".join(r[1]) for r in rs]

    # confusion matrix at the break-even threshold (all test applicants, before review routing)
    pred_default = (p_te >= THRESHOLD).astype(int)
    cm = confusion_matrix(y_te, pred_default, labels=[0, 1])

    # fairness: groups are NOT model inputs
    fair = []
    for attr in ["owner_gender", "location"]:
        for gval, g in te.groupby(attr):
            app = g.pd < THRESHOLD
            good = g.defaulted == 0
            fair.append({
                "attribute": attr, "group": gval, "n": len(g),
                "actual_default_rate": g.defaulted.mean(),
                "mean_predicted_pd": g.pd.mean(),
                "approval_rate": app.mean(),
                "approval_rate_good_borrowers": app[good].mean(),   # true positive rate for 'good'
                "approval_rate_defaulters": app[~good].mean(),      # false approval rate
                "auc": roc_auc_score(g.defaulted, g.pd) if g.defaulted.nunique() > 1 else np.nan,
                "manual_review_rate": g.low_confidence.mean(),
            })
    fair = pd.DataFrame(fair)
    ratios = {}
    for attr, (a, b) in {"owner_gender": ("female", "male"), "location": ("rural", "urban")}.items():
        f = fair[fair.attribute == attr].set_index("group")
        ratios[attr] = {
            "approval_rate_ratio": f.approval_rate[a] / f.approval_rate[b],
            "equal_opportunity_gap_pp": 100 * (f.approval_rate_good_borrowers[a] - f.approval_rate_good_borrowers[b]),
            "actual_default_gap_pp": 100 * (f.actual_default_rate[a] - f.actual_default_rate[b]),
            "mean_pd_gap_pp": 100 * (f.mean_predicted_pd[a] - f.mean_predicted_pd[b]),
        }

    metrics = {
        "label": LABEL, "n_train": len(idx_tr), "n_test": len(idx_te),
        "default_rate_test": float(y_te.mean()), "auc_logistic": auc, "auc_gbm_benchmark": auc_gb,
        "brier": brier, "threshold_pd": THRESHOLD,
        "confusion_matrix": {"tn": int(cm[0, 0]), "fp": int(cm[0, 1]), "fn": int(cm[1, 0]), "tp": int(cm[1, 1])},
        "decision_mix": te.model_recommendation.value_counts(normalize=True).round(4).to_dict(),
        "fairness_ratios": ratios,
    }
    return dict(df=df, te=te, sc=sc, coef=coef, b0=b0, boots=boots, metrics=metrics, fair=fair,
                p_te=p_te, y_te=y_te, gb=gb)


def export(r):
    sc, coef, b0, boots, m = r["sc"], r["coef"], r["b0"], r["boots"], r["metrics"]
    model = {
        "label": LABEL,
        "version": "1.0.0", "trained_on": str(date.today()),
        "model_type": "logistic_regression_standardised",
        "target": "default within 12 months (synthetic)",
        "features": [{"name": f, "mean": float(sc.mean_[i]), "std": float(sc.std_[i]), "coef": float(coef[i]),
                      "display": DISPLAY[f][0], "format": DISPLAY[f][1],
                      "text_if_above": REASONS[f][0], "text_if_below": REASONS[f][1]}
                     for i, f in enumerate(FEATURES)],
        "intercept": float(b0),
        "bootstrap": {"n": int(len(boots)), "columns": ["intercept"] + FEATURES,
                      "coefs": [[round(float(v), 5) for v in row] for row in boots]},
        "decision": {
            "threshold_pd": THRESHOLD,
            "threshold_basis": {"lending_rate": LENDING_RATE, "lending_rate_source": "DECISION D6: risk-based rate (Nigeria bank average 18.45%, WDI FR.INR.LEND 2025)",
                                "cost_of_funds": COST_OF_FUNDS, "cost_of_funds_source": "World Bank WDI FR.INR.DPST, Nigeria deposit rate 2025",
                                "opex_rate": OPEX_RATE, "opex_source": "ASSUMPTION",
                                "cost_rate": COST_RATE,
                                "lgd": LGD, "lgd_source": "ASSUMPTION (D6): asset-backed, equipment recovered on default",
                                "formula": "break-even PD = m / (m + LGD), m = lending_rate - cost_of_funds - opex_rate"},
            "interval": "bootstrap 5th-95th percentile of PD",
            "low_confidence_rules": [
                {"rule": "pd_interval_straddles_threshold", "text": "Score is close to the cut-off: the 90% range crosses it"},
                {"rule": "months_observed < %d" % MIN_MONTHS, "text": "Thin file: under 6 months of history"},
                {"rule": "active_month_share < %.1f" % MIN_ACTIVE, "text": "Too few months with income to judge"},
            ],
            "min_months": MIN_MONTHS, "min_active_share": MIN_ACTIVE,
            "human_in_the_loop": "The model only recommends. A loan officer approves or overrides every application and must choose a reason code.",
        },
        "reason_rule": {"top_risk": 3, "top_strength": 2, "min_abs_contribution": 0.10,
                        "contribution": "coef * standardised feature value",
                        "list": "contribution > 0 -> risk reason, < 0 -> strength reason",
                        "wording": "text_if_above when standardised value > 0, else text_if_below"},
        "metrics": {k: v for k, v in m.items() if k != "label"},
    }
    out = ROOT / "app" / "model" / "credit_model.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(model, indent=1, default=float))
    keep = ["sme_id", "owner_gender", "location", "sector", "tenure_months", "months_observed"] + \
           [f for f in FEATURES if f != "tenure_months"] + \
           ["pd", "pd_lo90", "pd_hi90", "low_confidence", "confidence_reason", "model_recommendation",
            "reasons_risk", "reasons_strength", "defaulted", "label"]
    r["te"][keep].to_csv(SYN / "synthetic_scored_test.csv", index=False)
    return out


if __name__ == "__main__":
    r = main()
    p = export(r)
    m = r["metrics"]
    print(LABEL)
    print(f"AUC logistic {m['auc_logistic']:.3f} | GBM benchmark {m['auc_gbm_benchmark']:.3f} | Brier {m['brier']:.4f}")
    print(f"threshold PD {m['threshold_pd']:.3f} | confusion {m['confusion_matrix']} | decisions {m['decision_mix']}")
    print(pd.Series(r["coef"], index=FEATURES).round(3).to_string())
    print(r["fair"].round(3).to_string(index=False))
    print(json_ratios := {k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in m["fairness_ratios"].items()})
    print("wrote", p, p.stat().st_size, "bytes")

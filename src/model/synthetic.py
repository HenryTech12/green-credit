"""Generate the SYNTHETIC SME mobile money dataset (illustrative only).

There is no public SME-level mobile money transaction data, so this module
simulates it. Every parameter is listed in data/assumptions/synthetic_assumptions.csv,
anchored to a cited public figure where one exists and marked ASSUMPTION otherwise.

Outputs (data/synthetic/):
  synthetic_sme_monthly.csv   one row per SME x month (12 months): inflow, outflow,
                              transaction count, month-end balance, in NGN
  synthetic_sme_profiles.csv  one row per SME: attributes, model features, outcome

The default outcome is generated from the *latent* business traits, not from the
features. The model only sees transaction-derived features, as a lender would.
Owner gender and location are NOT model inputs; they exist for the fairness check.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "synthetic"
SEED = 20261129
N = 6000
MONTHS = 12
LABEL = "SYNTHETIC - illustrative only"

# ---- parameters (see synthetic_assumptions.csv for sources) -----------------
TXN_PER_ACCOUNT_YEAR = 251        # median of FA1: SEN 224 (2025), UGA 251 (2025), NGA 285 (2023)
SME_TXN_MULTIPLIER = 2.0          # ASSUMPTION: SMEs transact twice as often as the average account
NGN_PER_TXN = 12948               # FAS FA65/FA66, Nigeria 2025
TARGET_DEFAULT_RATE = 0.10        # ASSUMPTION anchored to WDI NPL Nigeria 2025 = 8.1%, set higher for unsecured SME credit
P_FEMALE = 0.5                    # ASSUMPTION
P_RURAL = 0.5                     # ASSUMPTION
RURAL_SIZE_FACTOR = 0.7           # ASSUMPTION: rural SMEs smaller turnover
FEMALE_SIZE_FACTOR = 0.85         # ASSUMPTION: women-owned SMEs smaller turnover (tests fairness check)
SECTORS = {  # sector: (share, seasonal amplitude) - ASSUMPTION
    "retail_trade": (0.40, 0.10),
    "agri_processing": (0.25, 0.45),
    "food_vending": (0.20, 0.15),
    "services": (0.15, 0.05),
}


def generate(seed: int = SEED, n: int = N):
    rng = np.random.default_rng(seed)
    sme = pd.DataFrame({"sme_id": [f"SYN-{i:05d}" for i in range(n)]})
    sme["owner_gender"] = np.where(rng.random(n) < P_FEMALE, "female", "male")
    sme["location"] = np.where(rng.random(n) < P_RURAL, "rural", "urban")
    names = list(SECTORS)
    sme["sector"] = rng.choice(names, size=n, p=[SECTORS[s][0] for s in names])
    sme["tenure_months"] = rng.integers(3, 61, size=n)

    # latent business traits (unobserved by the lender)
    quality = rng.normal(0, 1, n)                      # management / market strength
    volatility = np.clip(rng.lognormal(np.log(0.30), 0.45, n), 0.05, 1.5)
    p_inactive = np.clip(rng.beta(1.2, 12, n), 0, 0.6)  # chance a month has no inflows
    spend_ratio = np.clip(rng.normal(0.95, 0.05, n) - 0.03 * quality, 0.80, 1.10)
    trend = rng.normal(0.0, 0.015, n) + 0.010 * quality  # monthly growth rate

    txn_month = TXN_PER_ACCOUNT_YEAR * SME_TXN_MULTIPLIER / 12
    size = np.exp(rng.normal(0, 0.8, n) + 0.40 * quality)
    size *= np.where(sme.location == "rural", RURAL_SIZE_FACTOR, 1.0)
    size *= np.where(sme.owner_gender == "female", FEMALE_SIZE_FACTOR, 1.0)
    base_inflow = txn_month * NGN_PER_TXN / 2 * size     # about half of transactions are inflows

    amp = sme.sector.map({k: v[1] for k, v in SECTORS.items()}).to_numpy()
    phase = rng.uniform(0, 2 * np.pi, n)
    m = np.arange(MONTHS)
    seasonal = 1 + amp[:, None] * np.sin(2 * np.pi * m[None, :] / 12 + phase[:, None])
    growth = (1 + trend[:, None]) ** m[None, :]
    noise = rng.lognormal(-volatility[:, None] ** 2 / 2, volatility[:, None], (n, MONTHS))
    active = rng.random((n, MONTHS)) >= p_inactive[:, None]
    # months before the account existed are inactive
    first = np.maximum(0, MONTHS - sme.tenure_months.to_numpy())
    active &= m[None, :] >= first[:, None]
    inflow = np.where(active, base_inflow[:, None] * seasonal * growth * noise, 0.0)
    outflow = inflow * np.clip(spend_ratio[:, None] + rng.normal(0, 0.04, (n, MONTHS)), 0.6, 1.3)
    txn = rng.poisson(np.where(active, 2 * inflow / NGN_PER_TXN, 0.0))
    start_bal = base_inflow * np.clip(rng.lognormal(np.log(0.3), 0.6, n), 0.01, 3)
    bal = np.maximum(0, start_bal[:, None] + np.cumsum(inflow - outflow, axis=1))

    monthly = pd.DataFrame({
        "sme_id": np.repeat(sme.sme_id, MONTHS), "month": np.tile(m + 1, n),
        "inflow_ngn": inflow.ravel().round(0), "outflow_ngn": outflow.ravel().round(0),
        "txn_count": txn.ravel(), "month_end_balance_ngn": bal.ravel().round(0),
    })

    # ---- outcome: default within 12 months of the loan, from LATENT traits only
    new_account = (sme.tenure_months.to_numpy() < 12).astype(float)
    risk = (-0.7 * quality + 1.8 * (volatility - 0.3) + 4.0 * p_inactive
            + 6.0 * (spend_ratio - 0.95) - 15 * trend + 0.4 * new_account
            + rng.normal(0, 0.6, n))
    # calibrate intercept to the target default rate
    lo, hi = -10.0, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2
        rate = (1 / (1 + np.exp(-(risk + mid)))).mean()
        lo, hi = (mid, hi) if rate < TARGET_DEFAULT_RATE else (lo, mid)
    pd_true = 1 / (1 + np.exp(-(risk + mid)))
    sme["defaulted"] = (rng.random(n) < pd_true).astype(int)
    sme = sme.merge(features(monthly, sme.set_index("sme_id").tenure_months), on="sme_id", how="left", validate="one_to_one")
    sme["label"] = LABEL
    monthly["label"] = LABEL
    return sme, monthly


FEATURES = {
    # name: description (used in the model card and the app)
    "log_avg_inflow": "log of average monthly inflow (NGN), active months",
    "inflow_cv": "coefficient of variation of monthly inflows (regularity; higher = less regular)",
    "active_month_share": "share of the last 12 months with any inflow",
    "balance_to_inflow": "average month-end balance / average monthly inflow",
    "low_balance_share": "share of months ending with balance below 5% of average inflow",
    "log_txn_per_month": "log of average transactions per active month",
    "tenure_months": "months since the mobile money account opened (capped at 60)",
    "inflow_trend": "slope of monthly inflow over the last 12 months, relative to the average",
    "seasonality": "log peak-to-trough ratio of quarterly inflows (0 if under 6 months observed)",
}


def features(monthly: pd.DataFrame, tenure: pd.Series) -> pd.DataFrame:
    """Transaction features, computed only over months since the account opened
    (at most the last 12), as a lender would see them. Seasonality needs at
    least 6 observed months, otherwise it is 0 and short tenure is captured by
    tenure_months instead."""
    ten = tenure.to_dict()
    out = []
    for sid, x in monthly.sort_values(["sme_id", "month"]).groupby("sme_id", sort=True):
        obs = int(min(ten[sid], MONTHS))
        x = x.tail(obs)
        inf = x.inflow_ngn.to_numpy()
        act = inf > 0
        avg = inf[act].mean() if act.any() else 0.0
        if obs >= 6 and avg > 0:
            k = obs // 3
            q = inf[-3 * k:].reshape(k, 3).sum(axis=1)
            seas = float(np.log((q.max() + avg * 0.1) / (q.min() + avg * 0.1)))
        else:
            seas = 0.0
        tr = np.polyfit(np.arange(obs), inf, 1)[0] / avg if (avg > 0 and obs >= 3) else 0.0
        bal = x.month_end_balance_ngn.to_numpy()
        out.append({
            "sme_id": sid,
            "months_observed": obs,
            "log_avg_inflow": np.log1p(avg),
            "inflow_cv": inf[act].std() / avg if act.sum() > 1 and avg > 0 else 1.5,
            "active_month_share": act.mean(),
            "balance_to_inflow": min(bal.mean() / avg, 5.0) if avg > 0 else 0.0,
            "low_balance_share": (bal < 0.05 * avg).mean() if avg > 0 else 1.0,
            "log_txn_per_month": np.log1p(x.txn_count.to_numpy()[act].mean()) if act.any() else 0.0,
            "inflow_trend": float(np.clip(tr, -0.3, 0.3)),
            "seasonality": seas,
        })
    return pd.DataFrame(out)


def main():
    sme, monthly = generate()
    sme["tenure_months"] = sme.tenure_months.clip(upper=60)
    OUT.mkdir(parents=True, exist_ok=True)
    sme.to_csv(OUT / "synthetic_sme_profiles.csv", index=False)
    monthly.to_csv(OUT / "synthetic_sme_monthly.csv", index=False)
    print(f"{LABEL}: {len(sme)} SMEs, {len(monthly)} SME-months; default rate {sme.defaulted.mean():.1%}")
    print(sme.groupby(["owner_gender", "location"]).defaulted.agg(["mean", "size"]).round(3))
    print(sme[list(FEATURES)].describe().T[["mean", "std", "min", "max"]].round(3))


if __name__ == "__main__":
    main()

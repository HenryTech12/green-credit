"""Pilot business case: 1,000 SMEs in Nigeria (SYNTHETIC applicants, sourced impact parameters).

Scenarios: pessimistic / base / optimistic (finance) paired with low / base / high (impact),
plus an upside 'green credit line' variant of the base case. All inputs:
data/assumptions/pilot_assumptions.csv, app/data/assets.json (from impact_parameters.csv),
app/model/credit_model.json, app/data/config.json.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261129
LABEL = "SYNTHETIC applicants - illustrative only"
SCEN = ["pessimistic", "base", "optimistic"]
IMPACT_CASE = {"pessimistic": "low", "base": "base", "optimistic": "high", "base_green_line": "base"}


def load():
    A = pd.read_csv(ROOT / "data/assumptions/pilot_assumptions.csv").set_index("parameter")
    assets = {a["id"]: a for a in json.loads((ROOT / "app/data/assets.json").read_text())["assets"]}
    cfg = json.loads((ROOT / "app/data/config.json").read_text())
    model = json.loads((ROOT / "app/model/credit_model.json").read_text())
    test = pd.read_csv(ROOT / "data/synthetic/synthetic_scored_test.csv")
    return A, assets, cfg, model, test


def num(A, p, s="base"):
    return float(A.loc[p, s])


def draw_pilot(A, test):
    rng = np.random.default_rng(SEED)
    n = int(num(A, "pilot_smes"))
    p = test.sample(n=n, random_state=SEED).reset_index(drop=True)
    shares = {k: num(A, f"asset_mix_{k}") for k in ["cold_room", "pump_4kwp", "milk_chiller", "pump_small", "solar_dryer"]}
    ids = {"cold_room": "solar_cold_room", "pump_4kwp": "solar_pump_4kwp", "milk_chiller": "milk_chiller",
           "pump_small": "solar_pump_small", "solar_dryer": "solar_dryer"}
    asset = np.array([None] * n, dtype=object)
    # cold rooms to the largest retail / food traders
    k_cold = int(round(shares["cold_room"] * n))
    trad = p[p.sector.isin(["retail_trade", "food_vending"])].sort_values("log_avg_inflow", ascending=False).index[:k_cold]
    asset[trad] = ids["cold_room"]
    rest = np.where(asset == None)[0]  # noqa: E711
    rng.shuffle(rest)
    order = ["pump_4kwp", "milk_chiller", "pump_small", "solar_dryer"]
    counts = [int(round(shares[k] * n)) for k in order]
    counts[-1] = len(rest) - sum(counts[:-1])
    start = 0
    for k, c in zip(order, counts):
        asset[rest[start:start + c]] = ids[k]; start += c
    p["asset_id"] = asset
    return p


def loan_cashflows(principal, rate, months, pd_annual, lgd, cof, opex):
    """Expected lifetime cash flows for one loan (monthly annuity, constant annual default hazard)."""
    r = rate / 12
    pay = principal * r / (1 - (1 + r) ** -months)
    hazard_m = 1 - (1 - pd_annual) ** (1 / 12)
    bal, surv = principal, 1.0
    out = dict(interest=0.0, funding=0.0, opex=0.0, loss=0.0, collected=0.0, recovered=0.0)
    for _ in range(months):
        d = surv * hazard_m                      # defaults this month (on opening balance)
        out["loss"] += d * lgd * bal
        out["recovered"] += d * (1 - lgd) * bal
        surv -= d
        out["funding"] += surv * bal * cof / 12 + d * bal * cof / 12
        out["opex"] += surv * bal * opex / 12
        interest = bal * r
        out["interest"] += surv * interest
        out["collected"] += surv * pay
        bal = bal - (pay - interest)
    out["survival"] = surv
    out["payment"] = pay
    return out


def run(scenario, A, assets, cfg, model, pilot):
    s = scenario if scenario in SCEN else "base"
    ic = IMPACT_CASE[scenario]
    fx = cfg["fx_ngn_per_usd"]["value"]
    th = model["decision"]["threshold_pd"]
    rate = num(A, "lending_rate", s)
    cof = num(A, "cost_of_funds_green_line", "base") if scenario == "base_green_line" else num(A, "cost_of_funds", s)
    opex, lgd, mult = num(A, "opex_rate", s), num(A, "lgd", s), num(A, "pd_multiplier", s)
    fee, down = num(A, "platform_fee", s), num(A, "down_payment", s)
    rows = []
    for r in pilot.itertuples():
        a = assets[r.asset_id]
        approved = r.pd < th
        price = a["capex_usd"]["base"] if a["capex_usd"]["base"] is not None else num(A, "solar_dryer_price_usd", s)
        months = int(num(A, "term_months_long", s)) if a.get("long_term") else int(num(A, "term_months_standard", s))
        principal = price * (1 - down) * fx
        row = dict(sme_id=r.sme_id, asset_id=r.asset_id, sector=r.sector, location=r.location,
                   owner_gender=r.owner_gender, pd=r.pd, approved=approved, synthetic_default=r.defaulted,
                   price_usd=price, principal_ngn=principal if approved else 0.0, months=months)
        if approved:
            cf = loan_cashflows(principal, rate, months, min(0.99, r.pd * mult), lgd, cof, opex)
            row.update({k: cf[k] for k in ["interest", "funding", "opex", "loss", "collected", "recovered", "payment"]})
            row["platform_fee"] = fee * principal
            row["lender_net"] = cf["interest"] - cf["funding"] - cf["opex"] - cf["loss"] - row["platform_fee"]
            for m_key, out_key in [("annual_benefit_usd", "sme_benefit_usd"), ("food_loss_avoided_t", "food_loss_t"),
                                   ("co2_avoided_t", "co2_t"), ("diesel_avoided_l", "diesel_l")]:
                m = a[m_key]
                v = m.get(ic) if m.get(ic) is not None else m.get("base")
                row[out_key] = v
            row["repay_year_ngn"] = 12 * cf["payment"]
        rows.append(row)
    return pd.DataFrame(rows)


def summarise(df, scenario, cfg):
    fx = cfg["fx_ngn_per_usd"]["value"]
    ap = df[df.approved]
    book = ap.principal_ngn.sum()
    bens = ap.sme_benefit_usd.dropna()
    return {
        "scenario": scenario, "applicants": len(df), "approved": int(len(ap)), "approval_rate": len(ap) / len(df),
        "loan_book_ngn": book, "loan_book_usd": book / fx,
        "expected_interest_ngn": ap.interest.sum(), "funding_cost_ngn": ap.funding.sum(), "opex_ngn": ap.opex.sum(),
        "expected_credit_loss_ngn": ap.loss.sum(), "platform_fees_ngn": ap.platform_fee.sum(),
        "lender_net_ngn": ap.lender_net.sum(), "lender_return_on_book": ap.lender_net.sum() / book,
        "expected_collections_ngn": ap.collected.sum() + ap.recovered.sum(),
        "expected_loss_rate": ap.loss.sum() / book,
        "synthetic_realised_12m_default_rate_approved": ap.synthetic_default.mean(),
        "smes_with_quantified_benefit": int(len(bens)),
        "sme_benefit_usd_per_year": bens.sum(),
        "sme_benefit_ngn_per_year": bens.sum() * fx,
        "median_benefit_to_repayment": float((ap.sme_benefit_usd * fx / ap.repay_year_ngn).median()),
        "food_loss_avoided_t_per_year": ap.food_loss_t.sum(min_count=1),
        "co2_avoided_t_per_year": ap.co2_t.sum(min_count=1),
        "diesel_avoided_l_per_year": ap.diesel_l.sum(min_count=1),
        "measured_assets_financed": int((ap.asset_id == "solar_dryer").sum()),
    }


def main():
    A, assets, cfg, model, test = load()
    pilot = draw_pilot(A, test)
    res, detail = [], {}
    for sc in SCEN + ["base_green_line"]:
        d = run(sc, A, assets, cfg, model, pilot)
        detail[sc] = d
        res.append(summarise(d, sc, cfg))
    out = pd.DataFrame(res).set_index("scenario")
    out.to_csv(ROOT / "data/processed/pilot_results.csv")
    detail["base"].to_csv(ROOT / "data/processed/pilot_loans_base.csv", index=False)
    return out, detail, pilot, cfg, assets


if __name__ == "__main__":
    out, detail, pilot, cfg, assets = main()
    pd.set_option("display.width", 200, "display.float_format", lambda v: f"{v:,.3f}")
    print(LABEL)
    print(pilot.asset_id.value_counts().to_string())
    print(out.T.to_string())
    b = detail["base"]; ap = b[b.approved]
    print(ap.groupby("asset_id").agg(n=("sme_id", "size"), principal=("principal_ngn", "mean"), net=("lender_net", "mean"),
                                     ben=("sme_benefit_usd", "mean"), repay=("repay_year_ngn", "mean")).round(0))

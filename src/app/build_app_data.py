"""Build the static data files the web app loads (app/data/).

  assets.json      per-asset annual impact (low/base/high) computed from
                   data/assumptions/impact_parameters.csv; every figure lists the
                   param_ids it uses, so the app can show sources
  config.json      loan terms, exchange rate, model threshold (with sources)
  applicants.json  demo queue: SYNTHETIC applicants from the held-out test set,
                   with 12-month inflow history and an assigned asset
  impact_parameters.csv  copied verbatim for the app's Sources view

Run: python -m src.app.build_app_data
"""
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "app" / "data"
PAR = ROOT / "data" / "assumptions" / "impact_parameters.csv"
LABEL = "SYNTHETIC - illustrative only"


def params():
    d = pd.read_csv(PAR, dtype=str, keep_default_na=False).set_index("param_id")
    num = lambda pid, col="base": float(d.loc[pid, col])
    return d, num


def metric(low, base, high, unit, basis, pids, note=""):
    r = lambda v: None if v is None else float(round(v, 4))
    return {"low": r(low), "base": r(base), "high": r(high), "unit": unit, "basis": basis,
            "params": pids, "note": note}


def not_quantified(unit, note, pids=()):
    return {"low": None, "base": None, "high": None, "unit": unit, "basis": "NOT_QUANTIFIED",
            "params": list(pids), "note": note}


def build_assets(num):
    # ---- solar cold room (ColdHubs throughput, FAO loss shares, Ecofrost price)
    throughput = num("coldroom_food_saved_total") / 54          # t per unit per year (derived)
    fao_storage = num("loss_fv_ssa_postharvest") / 100
    fao_dist = num("loss_fv_ssa_distribution") / 100
    combined = 1 - (1 - fao_storage) * (1 - fao_dist)
    company = num("coldroom_baseline_loss") / 100
    capex_lo, capex_hi = num("coldroom_capex", "low"), num("coldroom_capex", "high")
    util = num("coldroom_utilisation_implied")
    crates = 150                                                 # Box 29: 150 x 20 kg crates
    fee_usd = 0.26                                               # Box 29: NGN 100 = $0.26 (2021)
    rev = lambda u: crates * fee_usd * 365 * u
    cold = {
        "id": "solar_cold_room", "name": "Solar walk-in cold room", "unit_label": "cold room (3-5 t)",
        "who": "Produce aggregators, market traders, farmer groups",
        "capex_usd": metric(capex_lo, (capex_lo + capex_hi) / 2, capex_hi, "USD", "VERIFIED range; base = midpoint",
                            ["coldroom_capex"], "Ecofrost 5 t unit, India price; no capital subsidy applied"),
        "annual_benefit_usd": metric(rev(0.40), rev(util), rev(0.90), "USD per year", "DERIVED",
                                     ["coldroom_fee", "coldroom_capacity", "coldroom_utilisation_implied"],
                                     "Storage-fee revenue: 150 crates x $0.26 per crate-day x 365 x utilisation. "
                                     "Base utilisation 71% is implied by ColdHubs throughput; low 40% and high 90% are ASSUMPTIONS. "
                                     "Fee in 2021 USD terms."),
        "food_loss_avoided_t": metric(throughput * fao_storage, throughput * combined, throughput * company,
                                      "tonnes per year", "DERIVED",
                                      ["coldroom_food_saved_total", "loss_fv_ssa_postharvest", "loss_fv_ssa_distribution",
                                       "coldroom_baseline_loss"],
                                      f"Produce handled {throughput:.0f} t/yr (ColdHubs, read as throughput) x loss avoided: "
                                      f"low {fao_storage:.0%} (FAO storage-stage loss), base {combined:.1%} "
                                      f"(FAO storage + distribution), high {company:.0%} (company-reported)."),
        "co2_avoided_t": not_quantified("t CO2 per year", "No sourced energy baseline for the cooling it replaces."),
        "diesel_avoided_l": not_quantified("litres per year", "Not applicable or not sourced."),
        "people_benefiting": metric(None, 5240 / 54, None, "users per unit", "DERIVED", ["coldroom_income_uplift"],
                                    "ColdHubs: 5,240 users across 54 hubs; users' income +50% (company-reported)."),
    }
    # ---- biogas / solar milk chiller (FAO SOFA 2019 Box 30)
    g_lo, g_hi = num("milk_biogas_chiller_gain", "low"), num("milk_biogas_chiller_gain", "high")
    milk = {
        "id": "milk_chiller", "name": "Biogas milk chiller", "unit_label": "domestic milk chiller",
        "who": "Dairy farmers and milk collectors",
        "capex_usd": metric(None, num("milk_biogas_chiller_capex"), None, "USD", "VERIFIED", ["milk_biogas_chiller_capex"]),
        "annual_benefit_usd": metric(g_lo * 365, (g_lo + g_hi) / 2 * 365, g_hi * 365, "USD per year", "DERIVED",
                                     ["milk_biogas_chiller_gain"],
                                     "Extra farmer earnings from chilling evening milk: USD 1.96/day (Kenya, low) to 2.17/day "
                                     "(Tanzania, high) x 365; base = midpoint."),
        "food_loss_avoided_t": not_quantified("tonnes per year", "Milk volume saved not reported for this technology.",
                                              ["loss_milk_ssa_postharvest"]),
        "co2_avoided_t": metric(None, num("milk_biogas_chiller_co2"), None, "t CO2e per year", "VERIFIED",
                                ["milk_biogas_chiller_co2"], "By replacing solid biomass fuels (FAO 2019). Single estimate."),
        "diesel_avoided_l": not_quantified("litres per year", "Replaces biomass, not diesel."),
        "people_benefiting": metric(None, 1, None, "households", "VERIFIED", ["milk_biogas_chiller_capex"], "Domestic unit."),
    }
    # ---- solar water pump, small (India programme averages, GACSA emission factors)
    kwh = num("pump_energy_kwh")
    ef_d = num("ef_diesel_kwh")
    sv = lambda ef_s: kwh * (ef_d - ef_s) / 1e6
    pump_s = {
        "id": "solar_pump_small", "name": "Solar water pump (small)", "unit_label": "small solar pump",
        "who": "Smallholder irrigators, market gardens",
        "capex_usd": metric(None, num("spis_capex_system", "low"), None, "USD", "VERIFIED", ["spis_capex_system"],
                            "Entry-level systems 'starting from USD 1 600' (Kenya, 2016)."),
        "annual_benefit_usd": metric(None, num("spis_savings_kutch"), None, "USD per year", "VERIFIED", ["spis_savings_kutch"],
                                     "One case study: Kutch, India, salt-pan farmers' savings vs diesel pumps (IRENA 2016, p.14). "
                                     "Single source; treat as indicative."),
        "food_loss_avoided_t": not_quantified("tonnes per year", "Irrigation raises yields rather than cutting losses."),
        "co2_avoided_t": metric(sv(num("ef_solar_pv_kwh", "high")), sv(num("ef_solar_pv_kwh")), num("spis_co2_per_pump", "low"),
                                "t CO2 per year", "DERIVED",
                                ["pump_energy_kwh", "ef_diesel_kwh", "ef_solar_pv_kwh", "spis_co2_per_pump"],
                                f"{kwh:,.0f} kWh/yr x (diesel 1,000 g - solar 116/32 g CO2e per kWh) for low/base; "
                                "high = IRENA India programme average (5.2 t)."),
        "diesel_avoided_l": metric(None, num("diesel_pump_fuel_use", "low"), None, "litres per year", "DERIVED",
                                   ["diesel_pump_fuel_use"], "India programme average per pump. Smallholder pumps are often petrol."),
        "people_benefiting": metric(None, 1, None, "farm households", "ASSUMPTION", [], "One farm per pump."),
    }
    # ---- solar water pump, 4 kWp community system (Bangladesh, IDCOL)
    cap4 = num("spis_capex_system", "high")
    pump_l = {
        "id": "solar_pump_4kwp", "name": "Solar water pump (4 kWp, shared)", "unit_label": "4 kWp solar pump",
        "who": "Irrigation service providers, farmer groups (20-25 farmers)",
        "capex_usd": metric(None, cap4, None, "USD", "VERIFIED", ["spis_capex_system"], "4 kWp system, Bangladesh (IDCOL 2015)."),
        "annual_benefit_usd": metric(None, cap4 / num("spis_payback_bgd"), None, "USD per year", "DERIVED",
                                     ["spis_capex_system", "spis_payback_bgd"],
                                     "Implied by the 5-year payback from diesel savings and yield gains (IDCOL)."),
        "food_loss_avoided_t": not_quantified("tonnes per year", "Irrigation raises yields rather than cutting losses."),
        "co2_avoided_t": metric(None, num("spis_co2_per_pump", "high"), None, "t CO2 per year", "DERIVED",
                                ["spis_bgd_programme_co2", "spis_co2_per_pump"], "Bangladesh programme projection / 50,000 pumps."),
        "diesel_avoided_l": metric(None, num("diesel_pump_fuel_use", "high"), None, "litres per year", "DERIVED",
                                   ["spis_bgd_programme_diesel", "diesel_pump_fuel_use"], "Bangladesh programme projection / 50,000 pumps."),
        "people_benefiting": metric(20, 22.5, 25, "farmers", "VERIFIED", ["spis_capex_system"],
                                    "IDCOL: groups of 20-25 farmers buy water from one pump (IRENA 2016, Box 5)."),
    }
    # ---- solar dryer: measured asset (decision D1)
    dryer = {
        "id": "solar_dryer", "name": "Solar dryer (measured asset)", "unit_label": "solar dryer",
        "who": "Fruit, vegetable and grain processors",
        "capex_usd": not_quantified("USD", "Only 1 of 18 SSA studies reports any cost (Matavel et al. 2021). "
                                           "The applicant enters a supplier quote.", ["solar_dryer_capex", "solar_dryer_evidence_n_economics"]),
        "annual_benefit_usd": not_quantified("USD per year", "Not quantified: no study measures it.", ["solar_dryer_loss_reduction"]),
        "food_loss_avoided_t": not_quantified("tonnes per year", "Impact not yet quantified. Each loan records before-and-after "
                                              "losses, building the evidence the literature lacks (Matavel et al. 2021).",
                                              ["solar_dryer_loss_reduction", "solar_dryer_evidence_n_studies"]),
        "co2_avoided_t": not_quantified("t CO2 per year", "Passive solar dryers replace open-sun drying, not fuel."),
        "diesel_avoided_l": not_quantified("litres per year", "Not applicable."),
        "people_benefiting": not_quantified("people", "Not quantified."),
        "measured_asset": True,
    }
    for a in (cold, pump_l):           # decision D6: large assets get the long term
        a["long_term"] = True
    return [cold, milk, pump_s, pump_l, dryer]


def build_config(num, model):
    w = pd.read_csv(ROOT / "data/processed/worldbank_africa_long.csv")
    fx = w[(w.iso3 == "NGA") & (w.indicator == "PA.NUS.FCRF") & w.value.notna()].sort_values("year").iloc[-1]
    return {
        "label": LABEL, "country": "Nigeria", "currency": "NGN",
        "fx_ngn_per_usd": {"value": float(fx.value), "year": int(fx.year), "source": "World Bank WDI PA.NUS.FCRF"},
        "interest_rate": {"value": model["decision"]["threshold_basis"]["lending_rate"],
                          "source": "risk-based rate, decision D6 (Nigeria bank average 18.45%, WDI 2025)"},
        "cost_of_funds": {"value": model["decision"]["threshold_basis"]["cost_of_funds"], "source": "World Bank WDI FR.INR.DPST, Nigeria 2025"},
        "opex_rate": {"value": model["decision"]["threshold_basis"]["opex_rate"], "source": "ASSUMPTION"},
        "down_payment_share": {"value": num("spis_finance_equity_bgd") / 100, "source": "IDCOL equity share (IRENA 2016, p.20)"},
        "term_months": {"value": int(num("loan_term_rent_to_own")), "source": "Rent-to-own term (IRENA 2016, Box 6, p.23)"},
        "long_term_months": {"value": 60, "source": "Decision D6: 5-year payback of 4 kWp pumps (IRENA 2016, p.13); the 60-month term is an assumption"},
        "lgd": {"value": model["decision"]["threshold_basis"]["lgd"], "source": "ASSUMPTION"},
        "threshold_pd": model["decision"]["threshold_pd"],
        "asset_as_collateral": True,
        "operating_model": {
            "note": "Illustrative. No real institution is named (docs/decisions.md D5).",
            "lender": "Partner lender: a licensed microfinance bank or commercial bank (illustrative)",
            "platform": "Green SME Credit: scoring, officer workflow, impact reporting (fintech platform, not the lender)",
            "mobile_money": "The applicant's mobile money provider: shares history with consent; pays out and collects via agents",
            "supplier": "Equipment supplier: installs, services, helps recover equipment on default",
            "funders": "Optional: development finance or climate funds for cheaper green credit lines",
        },
        "officer_reason_codes": [
            {"code": "AGREE", "text": "Agree with the model recommendation"},
            {"code": "INCOME_VERIFIED", "text": "Income verified with agent / invoices"},
            {"code": "ASSET_COVER", "text": "Financed asset gives enough security"},
            {"code": "SEASONAL", "text": "Seasonal business: timing of cash flows considered"},
            {"code": "SITE_VISIT", "text": "Business visit completed"},
            {"code": "AFFORDABILITY", "text": "Repayment not affordable"},
            {"code": "DOCS", "text": "Missing or inconsistent documents"},
            {"code": "FRAUD_RISK", "text": "Identity or fraud concern"},
            {"code": "OTHER", "text": "Other (note required)"},
        ],
    }


def build_applicants(assets):
    te = pd.read_csv(ROOT / "data/synthetic/synthetic_scored_test.csv")
    mon = pd.read_csv(ROOT / "data/synthetic/synthetic_sme_monthly.csv")
    rng = np.random.default_rng(20261129)
    # stratified demo sample: mix of recommendations, groups and sectors
    picks = []
    for rec, k in [("approve", 14), ("manual_review", 8), ("decline", 4)]:
        pool = te[te.model_recommendation == rec]
        picks.append(pool.sample(n=min(k, len(pool)), random_state=int(rng.integers(1e9))))
    s = pd.concat(picks).sample(frac=1, random_state=7)
    q75 = te.log_avg_inflow.quantile(0.75)
    cycle = ["milk_chiller", "solar_pump_small", "solar_dryer", "solar_pump_4kwp"]
    assigned, k = {}, 0
    for r in s.itertuples():   # cold rooms only for larger-turnover traders; others rotate evenly
        if r.sector in ("retail_trade", "food_vending") and r.log_avg_inflow >= q75:
            assigned[r.sme_id] = "solar_cold_room"
        else:
            assigned[r.sme_id] = cycle[k % len(cycle)]; k += 1
    asset_for = lambda r: assigned[r.sme_id]
    model = json.loads((ROOT / "app/model/credit_model.json").read_text())
    feats = [f["name"] for f in model["features"]]
    out = []
    for r in s.itertuples():
        m = mon[mon.sme_id == r.sme_id].sort_values("month")
        out.append({
            "id": r.sme_id, "label": LABEL,
            "sector": r.sector, "location": r.location, "owner_gender": r.owner_gender,
            "asset_id": asset_for(r),
            "dryer_quote_usd": 1500 if asset_for(r) == "solar_dryer" else None,
            "features": {f: float(getattr(r, f)) for f in feats} | {"months_observed": int(r.months_observed)},
            "inflow_12m_ngn": m.inflow_ngn.astype(int).tolist(),
            "outflow_12m_ngn": m.outflow_ngn.astype(int).tolist(),
            "balance_12m_ngn": m.month_end_balance_ngn.astype(int).tolist(),
            "py_pd": float(r.pd), "py_recommendation": r.model_recommendation,
        })
    return out


def main():
    APP.mkdir(parents=True, exist_ok=True)
    _, num = params()
    model = json.loads((ROOT / "app/model/credit_model.json").read_text())
    assets = build_assets(num)
    (APP / "assets.json").write_text(json.dumps({"label": "Impact parameters: data/assumptions/impact_parameters.csv",
                                                 "assets": assets}, indent=1))
    (APP / "config.json").write_text(json.dumps(build_config(num, model), indent=1))
    apps = build_applicants(assets)
    (APP / "applicants.json").write_text(json.dumps({"label": LABEL, "applicants": apps}))
    shutil.copyfile(PAR, APP / "impact_parameters.csv")
    for a in assets:
        print(f"{a['id']:18s} capex {a['capex_usd']['base']} | benefit {a['annual_benefit_usd']['low']}/{a['annual_benefit_usd']['base']}/"
              f"{a['annual_benefit_usd']['high']} | loss t {a['food_loss_avoided_t']['base']} | co2 {a['co2_avoided_t']['low']}/"
              f"{a['co2_avoided_t']['base']}/{a['co2_avoided_t']['high']}")
    print(len(apps), "demo applicants:", pd.Series([a["asset_id"] for a in apps]).value_counts().to_dict())


if __name__ == "__main__":
    main()

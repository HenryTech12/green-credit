"""Figures and tables for notebooks/02_impact.ipynb (pilot business case + scalability)."""
from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis.eda import (AXIS, BLUE, FIG, INK, INK2, MUTED, ORANGE, _save, _source, _title, plt)

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data" / "processed"
NOTE = ("SYNTHETIC applicants – illustrative only. Impact parameters: data/assumptions/impact_parameters.csv; "
        "pilot assumptions: data/assumptions/pilot_assumptions.csv.")
ASSET_NAME = {"solar_cold_room": "Solar cold room", "milk_chiller": "Biogas milk chiller", "solar_pump_small": "Solar pump (small)",
              "solar_pump_4kwp": "Solar pump (4 kWp, shared)", "solar_dryer": "Solar dryer (measured)"}


def lender_waterfall(res):
    b = res.loc["base"]
    steps = [("Interest income", b.expected_interest_ngn), ("Cost of funds", -b.funding_cost_ngn),
             ("Operating cost", -b.opex_ngn), ("Expected credit loss", -b.expected_credit_loss_ngn),
             ("Platform fee", -b.platform_fees_ngn)]
    fig, ax = plt.subplots(figsize=(10, 4.8))
    run = 0.0
    for i, (lab, v) in enumerate(steps):
        left = run if v >= 0 else run + v
        ax.barh(i, abs(v) / 1e6, left=left / 1e6, height=0.6, color=BLUE if v >= 0 else MUTED)
        ax.text((run + v) / 1e6 + (10 if v >= 0 else -10), i, f"{'+' if v >= 0 else '−'}{abs(v) / 1e6:,.0f}m",
                va="center", ha="left" if v >= 0 else "right", fontsize=9, color=INK2)
        run += v
    i = len(steps)
    ax.barh(i, run / 1e6, height=0.6, color=ORANGE)
    ax.text(run / 1e6 + 10, i, f"{run / 1e6:,.0f}m net", va="center", fontsize=9.5, color=INK, fontweight="bold")
    for sc, mk in [("pessimistic", "<"), ("optimistic", ">")]:
        v = res.loc[sc].lender_net_ngn / 1e6
        ax.plot(v, i + 0.45, marker="v", color=INK2, ms=6)
        ax.text(v, i + 0.62, f"{sc} {v:,.0f}m", ha="center", fontsize=8, color=INK2)
    ax.set_yticks(range(len(steps) + 1), [s for s, _ in steps] + ["Lender net (base)"])
    ax.set_ylim(len(steps) + 1.0, -0.6); ax.grid(axis="y", visible=False)
    ax.set_xlabel("NGN millions, expected over the life of the loans (36–60 months)")
    _title(ax, f"The partner lender earns {res.loc['base'].lender_return_on_book:.1%} of the loan book in the base case",
           f"{int(b.approved)} loans, book NGN {b.loan_book_ngn / 1e9:.2f}bn (USD {b.loan_book_usd / 1e6:.2f}m); 22% rate, cost of funds 11.27% (WDI), "
           f"LGD 30%. Range: {res.loc['pessimistic'].lender_return_on_book:.1%} (pessimistic) to {res.loc['optimistic'].lender_return_on_book:.1%} (optimistic).")
    _source(fig, NOTE)
    _save(fig, "20_pilot_lender_economics")
    return fig


def impact_ranges(res):
    mets = [("sme_benefit_usd_per_year", "SME financial benefit", "USD m / year", 1e6),
            ("food_loss_avoided_t_per_year", "Food loss avoided", "thousand t / year", 1e3),
            ("co2_avoided_t_per_year", "CO₂ avoided", "thousand t CO₂ / year", 1e3),
            ("diesel_avoided_l_per_year", "Diesel avoided", "million litres / year", 1e6)]
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.6))
    for ax, (k, name, unit, div) in zip(axes, mets):
        lo, b, hi = (res.loc[s, k] / div for s in ["pessimistic", "base", "optimistic"])
        ax.hlines(0, lo, hi, color=BLUE, lw=8, alpha=0.3)
        ax.plot(b, 0, "o", color=BLUE, ms=11, markeredgecolor="white")
        ax.text(b, 0.3, f"{b:,.2f}" if b < 10 else f"{b:,.1f}", ha="center", fontsize=12, fontweight="bold", color=INK)
        if hi == lo:
            ax.text(b, -0.32, "single estimate", ha="center", fontsize=8.5, color=INK2)
        else:
            ax.text(lo, -0.32, f"low {lo:,.2f}" if lo < 10 else f"low {lo:,.1f}", ha="center", fontsize=8.5, color=INK2)
            ax.text(hi, -0.32, f"high {hi:,.2f}" if hi < 10 else f"high {hi:,.1f}", ha="center", fontsize=8.5, color=INK2)
        pad = max(hi - lo, b * 0.3) * 0.35
        ax.set_xlim(max(0, lo - pad), hi + pad); ax.set_ylim(-0.6, 0.6)
        ax.set_yticks([]); ax.spines["left"].set_visible(False); ax.grid(axis="y", visible=False)
        ax.set_title(name, loc="left", fontsize=11, color=INK); ax.set_xlabel(unit)
    fig.suptitle("1,000-SME Nigeria pilot: impact per year of the approved loans (low / base / high)",
                 x=0.01, ha="left", fontsize=13, fontweight="bold", color=INK, y=1.06)
    fig.text(0.01, 0.97, "Food loss comes from the 50 cold rooms only; CO₂ from chillers and pumps; solar dryers (284 loans) are measured, not projected.",
             fontsize=9, color=INK2)
    fig.tight_layout()
    _source(fig, NOTE)
    _save(fig, "21_pilot_impact_ranges")
    return fig


def coverage_by_asset(detail):
    rows = []
    for sc in ["pessimistic", "base", "optimistic"]:
        d = detail[sc]; ap = d[d.approved & d.sme_benefit_usd.notna()]
        cov = (ap.sme_benefit_usd * 1518.38 / ap.repay_year_ngn).groupby(ap.asset_id).median()
        rows.append(cov.rename(sc))
    c = pd.concat(rows, axis=1).sort_values("base")
    fig, ax = plt.subplots(figsize=(9, 3.8))
    y = np.arange(len(c))
    ax.hlines(y, c.pessimistic, c.optimistic, color=MUTED, lw=6)
    ax.scatter(c.base, y, s=70, color=BLUE, zorder=3, edgecolor="white")
    for i, (a, r) in enumerate(c.iterrows()):
        ax.text(max(r.optimistic, r.base) + 0.06, i, f"{r.base:.2f}×", va="center", fontsize=9, color=INK)
    ax.axvline(1, color=ORANGE, lw=1.5)
    ax.text(1.02, 0.5, "← repayment not covered | covered →", color=INK, fontsize=8.5, va="center", ha="center",
            bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.set_yticks(y, [ASSET_NAME[a] for a in c.index]); ax.grid(axis="y", visible=False)
    ax.set_xlim(0, max(2.6, c.optimistic.max() + 0.4))
    ax.set_xlabel("Equipment's annual benefit ÷ annual loan repayment (median loan; bar = low–high)")
    _title(ax, "Most equipment pays for its own loan; the 4 kWp shared pump does not at 22% over 60 months",
           "Benefit cases: low/base/high from impact_parameters.csv. Repayment at 22%, 15% down, 36 months (60 for cold rooms and 4 kWp pumps).\n"
           "Solar dryers have no quantified benefit (measured asset), so they are not shown.")
    _source(fig, NOTE)
    _save(fig, "22_pilot_coverage_by_asset")
    return fig, c


def scalability():
    fas = pd.read_csv(P / "imf_fas_africa_long.csv")
    kl = pd.read_csv(P / "key_indicators_long.csv", keep_default_na=False, na_values=[""])
    kl["flag"] = kl.flag.fillna("")
    def latest(iso, ind, tt, sec="_Z", cp="_Z"):
        x = fas[(fas.iso3 == iso) & (fas.indicator == ind) & (fas.type_of_transformation == tt) & (fas.sector == sec)
                & (fas.counterparty_sector == cp) & (fas.sex == "_T") & fas.value.notna()].sort_values("year")
        return (x.value.iloc[-1], int(x.year.iloc[-1])) if len(x) else (np.nan, None)
    def clean_latest(iso, ind):
        x = kl[(kl.iso3 == iso) & (kl.indicator == ind) & kl.value.notna() & (kl.flag == "")].sort_values("year")
        return (x.value.iloc[-1], int(x.year.iloc[-1])) if len(x) else (np.nan, None)
    rows = []
    for iso, name in [("NGA", "Nigeria"), ("SEN", "Senegal"), ("UGA", "Uganda"), ("COD", "DR Congo")]:
        acc, ya = latest(iso, "FA63", "NUM")
        ag, yg = clean_latest(iso, "fas_mm_agents_active_num")
        br, yb = clean_latest(iso, "fas_branches_combank_num")
        rows.append(dict(iso3=iso, country=name, active_mm_accounts=acc, accounts_year=ya,
                         active_agents=ag, agents_year=yg, bank_branches=br, branches_year=yb))
    s = pd.DataFrame(rows).set_index("iso3")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.8))
    y = np.arange(len(s))
    a1.barh(y, s.active_mm_accounts / 1e6, height=0.6, color=BLUE)
    for i, r in enumerate(s.itertuples()):
        a1.text(r.active_mm_accounts / 1e6 + 0.5, i, f"{r.active_mm_accounts / 1e6:,.1f}m ({int(r.accounts_year)})", va="center", fontsize=9, color=INK2)
    a1.set_yticks(y, s.country); a1.invert_yaxis(); a1.grid(axis="y", visible=False)
    a1.set_title("Active mobile money accounts (FAS FA63)", loc="left", fontsize=11, color=INK); a1.set_xlabel("millions")
    a1.set_xlim(0, s.active_mm_accounts.max() / 1e6 * 1.35)
    for i, r in enumerate(s.itertuples()):
        if np.isnan(r.active_agents):
            a2.text(15, i, "no unflagged data", va="center", fontsize=9, color=INK2, style="italic")
            continue
        a2.barh(i, r.active_agents / 1e3, height=0.6, color=BLUE)
        a2.text(r.active_agents / 1e3 + 10, i, f"{r.active_agents / 1e3:,.0f}k ({int(r.agents_year)}); {r.bank_branches:,.0f} branches",
                va="center", fontsize=9, color=INK2)
    a2.set_yticks(y, s.country); a2.set_ylim(len(s) - 0.5, -0.5); a2.grid(axis="y", visible=False)
    a2.set_title("Active mobile money agents (FAS FA5)", loc="left", fontsize=11, color=INK); a2.set_xlabel("thousands")
    a2.set_xlim(0, np.nanmax(s.active_agents) / 1e3 * 1.9)
    fig.suptitle("The distribution channel already exists in the four focus countries", x=0.01, ha="left",
                 fontsize=13, fontweight="bold", color=INK, y=1.05)
    fig.text(0.01, 0.95, "Nigeria's agent counts are flagged (definition change, 2021) and not shown; DR Congo reports no active agents.",
             fontsize=9, color=INK2)
    fig.tight_layout()
    _source(fig, "Source: IMF Financial Access Survey (IMF.STA:FAS 9.0.0), retrieved 2026-11-29.")
    _save(fig, "23_scalability_channel")
    return fig, s

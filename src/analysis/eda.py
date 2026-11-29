"""Problem EDA: data preparation and charts for notebooks/01_problem_eda.ipynb.

Every chart uses ONE definition, stated in its title/subtitle, and never uses
flagged observations (series_break, suspect_value, possible_break) unless the
chart's purpose is to show the flag. Figures are saved to docs/figures/.

Colours follow the validated reference palette (dataviz skill): slot 1 blue,
slot 2 orange, neutral greys. Orange is below 3:1 contrast on white, so every
chart using it carries direct value labels.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data" / "processed"
FIG = ROOT / "docs" / "figures"
FOCUS = ["NGA", "SEN", "UGA", "COD"]
BAD = {"series_break", "suspect_value", "possible_break"}

BLUE, ORANGE = "#257de0", "#f47230"
INK, INK2, GRID, AXIS, MUTED = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#b5b5b5"
SOURCE_NOTE = {
    "fas": "Source: IMF Financial Access Survey (IMF.STA:FAS 9.0.0), retrieved 2026-11-29.",
    "findex": "Source: World Bank Global Findex Database, via WB Indicators API, retrieved 2026-11-29.",
    "sdg": "Source: UN SDG Global Database, AG_FLS_PCT (custodian FAO), release 2026.Q3.G.01.",
    "wdi": "Source: World Bank WDI, EG.ELC.ACCS.RU.ZS, retrieved 2026-11-29.",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": AXIS,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.dpi": 200,
})


# ---------------------------------------------------------------- data access
def load():
    kl = pd.read_csv(P / "key_indicators_long.csv", keep_default_na=False, na_values=[""])
    kl["flag"] = kl.flag.fillna("")
    names = (pd.read_csv(P / "worldbank_africa_long.csv")[["iso3", "country"]]
             .drop_duplicates("iso3").set_index("iso3").country)
    return kl, names


def clean(kl, ind):
    return kl[(kl.indicator == ind) & kl.value.notna() & ~kl.flag.isin(BAD)]


def paired_latest(kl, a, b):
    """Latest year where both a and b exist (unflagged), per country."""
    x = kl[kl.indicator.isin([a, b]) & kl.value.notna() & ~kl.flag.isin(BAD)]
    w = x.pivot_table(index=["iso3", "year"], columns="indicator", values="value").dropna()
    return w.reset_index().sort_values("year").groupby("iso3").tail(1).set_index("iso3")


def _title(ax, title, subtitle):
    """Title above a subtitle; the gap grows with the subtitle's line count."""
    lines = subtitle.count("\n") + 1
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=INK, pad=12 + 13 * lines)
    ax.annotate(subtitle, xy=(0, 1), xycoords="axes fraction", xytext=(0, 6), textcoords="offset points",
                fontsize=9, color=INK2, va="bottom", ha="left")


def _source(fig, text):
    """Source line placed below everything else (bbox_inches='tight' keeps it in frame)."""
    fig.canvas.draw()
    bottom = min(a.get_tightbbox().y0 for a in fig.axes) / fig.bbox.height
    fig.text(0.01, bottom - 0.012, text, fontsize=7.5, color=INK2, ha="left", va="top")


def _ylabels(ax, iso, names, years=None):
    labels = []
    for i, c in enumerate(iso):
        lab = names.get(c, c)
        if years is not None:
            lab += f" ({int(years[i])})"
        labels.append(lab)
    ax.set_yticks(range(len(iso)), labels)
    for t, c in zip(ax.get_yticklabels(), iso):
        if c in FOCUS:
            t.set_fontweight("bold"); t.set_color(INK)


def _save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight")


# ---------------------------------------------------------------- 1 agents vs branches
def agents_vs_branches(kl, names):
    d = paired_latest(kl, "fas_mm_agents_active_per100k", "fas_branches_combank_per100k")
    d = d.rename(columns={"fas_mm_agents_active_per100k": "agents", "fas_branches_combank_per100k": "branches"})
    d["ratio"] = d.agents / d.branches
    d = d.sort_values("agents")
    fig, ax = plt.subplots(figsize=(9, 11))
    y = np.arange(len(d))
    ax.hlines(y, d.branches, d.agents, color=MUTED, lw=1.5, zorder=1)
    ax.scatter(d.branches, y, s=46, color=BLUE, label="Commercial bank branches", zorder=3, edgecolor="white", lw=1)
    ax.scatter(d.agents, y, s=46, color=ORANGE, label="Active mobile money agents", zorder=3, edgecolor="white", lw=1)
    for i, (c, r) in enumerate(d.iterrows()):
        lab = f"{r.ratio:,.0f}×" if r.ratio >= 10 else f"{r.ratio:.1f}×"
        if r.ratio >= 1:
            ax.text(r.agents * 1.25, i, lab, va="center", fontsize=8, color=INK2)
        else:  # agents fewer than branches: label left of the agent dot
            ax.text(r.agents / 1.25, i, lab, va="center", ha="right", fontsize=8, color=INK)
    ax.set_xscale("log")
    ax.set_xlim(min(d.agents.min(), d.branches.min()) / 4, d.agents.max() * 6)
    _ylabels(ax, list(d.index), names, list(d.year))
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Per 100,000 adults (log scale)")
    n_more = int((d.ratio > 1).sum())
    _title(ax, f"Active mobile money agents outnumber bank branches in {n_more} of {len(d)} countries",
           f"Per 100,000 adults, same country and year (latest common year in brackets). Median ratio {d.ratio.median():,.0f}×.\n"
           "Flagged data excluded (Nigeria active 2021–23, Kenya 2025, Zimbabwe zero-reports 2020–23). Bold = focus country.")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    _source(fig, SOURCE_NOTE["fas"] + " Indicators FA5 (active agent outlets), FA22 (branches excl. HQ, commercial banks).")
    _save(fig, "01_agents_vs_branches")
    return fig, d


# ---------------------------------------------------------------- 2 active vs registered
def active_share(kl, names):
    d = paired_latest(kl, "fas_mm_agents_active_num", "fas_mm_agents_registered_num")
    d["active_share"] = 100 * d.fas_mm_agents_active_num / d.fas_mm_agents_registered_num
    d["identical"] = d.fas_mm_agents_active_num == d.fas_mm_agents_registered_num
    d = d.sort_values("active_share")
    distinct = d[~d.identical]
    fig, ax = plt.subplots(figsize=(9, 10))
    y = np.arange(len(d))
    ax.barh(y, d.active_share, height=0.62, color=[MUTED if t else BLUE for t in d.identical])
    for i, (v, t) in enumerate(zip(d.active_share, d.identical)):
        ax.text(v + 1, i, f"{v:.0f}%" + ("  identical counts" if t else ""), va="center", fontsize=8, color=INK2)
    ax.axvline(100, color=AXIS, lw=1, ls="--")
    _ylabels(ax, list(d.index), names, list(d.year))
    ax.set_xlim(0, 125); ax.grid(axis="y", visible=False)
    ax.set_xlabel("Active agent outlets as % of registered agent outlets")
    _title(ax, f"Where both are reported, a median {distinct.active_share.median():.0f}% of registered agents are active",
           "Active (FA5) ÷ registered (FA57) mobile money agent outlets, same country and year (in brackets).\n"
           f"Grey: {int(d.identical.sum())} countries report identical active and registered counts (probably not reported\n"
           f"separately); excluded from the median of {len(distinct)}. Flagged data excluded (Nigeria 2021–23, Kenya 2025,\n"
           "Zimbabwe 2020–23). Bold = focus country.")
    _source(fig, SOURCE_NOTE["fas"])
    _save(fig, "02_active_vs_registered_agents")
    return fig, d


def data_breaks(kl):
    """Small multiples (separate axes, not a dual axis): the two documented breaks."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    ng = kl[(kl.iso3 == "NGA") & (kl.indicator == "fas_mm_agents_registered_num") & kl.value.notna()].sort_values("year")
    ax = axes[0]
    pre, post = ng[ng.year <= 2020], ng[ng.year >= 2021]
    ax.plot(pre.year, pre.value, color=BLUE, lw=2, marker="o", ms=5)
    ax.plot(post.year, post.value, color=BLUE, lw=2, marker="o", ms=5, ls="none")
    ax.axvline(2020.5, color=INK2, lw=1, ls="--")
    ax.text(2020.4, ng.value.max() / 3, "definition change\n(series break):\nnot comparable", ha="right", fontsize=8.5, color=INK2)
    for _, r in ng[ng.year.isin([2020, 2021])].iterrows():
        ax.annotate(f"{r.value/1e6:.2f}M" if r.value > 1e6 else f"{r.value/1e3:.0f}k", (r.year, r.value),
                    textcoords="offset points", xytext=(6, -4), fontsize=8.5, color=INK)
    ax.set_yscale("log"); ax.set_title("Nigeria: registered agent outlets (log scale)", loc="left", fontsize=11, color=INK)
    ax.grid(axis="x", visible=False)
    ke = kl[(kl.iso3 == "KEN") & kl.indicator.isin(["fas_mm_agents_active_num", "fas_mm_agents_registered_num"])
            & kl.value.notna() & (kl.year >= 2015)]
    ax = axes[1]
    for ind, col, lab in [("fas_mm_agents_registered_num", BLUE, "Registered"), ("fas_mm_agents_active_num", ORANGE, "Active")]:
        s = ke[ke.indicator == ind].sort_values("year")
        ax.plot(s.year, s.value / 1e3, color=col, lw=2, marker="o", ms=5, label=lab)
    sus = ke[(ke.indicator == "fas_mm_agents_active_num") & (ke.flag == "suspect_value")]
    ax.scatter(sus.year, sus.value / 1e3, s=140, facecolor="none", edgecolor=INK, lw=1.2, zorder=4)
    ax.annotate("2025: active = registered\n(473,536), flagged suspect", (sus.year.iloc[0], sus.value.iloc[0] / 1e3),
                xytext=(-150, 10), textcoords="offset points", fontsize=8.5, color=INK2,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax.set_title("Kenya: agent outlets, thousands", loc="left", fontsize=11, color=INK)
    ax.legend(frameon=False, fontsize=9, loc="upper left"); ax.grid(axis="x", visible=False)
    fig.suptitle("Two documented breaks in the FAS agent data, shown rather than hidden", x=0.01, ha="left",
                 fontsize=13, fontweight="bold", color=INK, y=1.02)
    _source(fig, SOURCE_NOTE["fas"] + " FA57 registered, FA5 active agent outlets (number).")
    fig.tight_layout()
    _save(fig, "03_data_breaks_nga_ken")
    return fig


# ---------------------------------------------------------------- 3 SME lending
def sme_lending(kl, names):
    x = kl[(kl.indicator == "fas_sme_loans_combank_pct_gdp") & kl.value.notna()]
    d = x.sort_values("year").groupby("iso3").tail(1).set_index("iso3").sort_values("value")
    d["stale"] = d.year < 2020
    fig, ax = plt.subplots(figsize=(9, 9))
    y = np.arange(len(d))
    ax.barh(y, d.value, height=0.62, color=[MUTED if s else BLUE for s in d.stale])
    for i, (c, r) in enumerate(d.iterrows()):
        ax.text(r.value + 0.25, i, f"{r.value:.2f}%" + ("  (stale)" if r.stale else ""), va="center", fontsize=8, color=INK2)
    ax.axvline(3, color=INK2, lw=1, ls="--")
    ax.text(3.15, len(d) - 0.6, "3% of GDP", fontsize=8.5, color=INK2)
    _ylabels(ax, list(d.index), names, list(d.year))
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Outstanding SME loans from commercial banks, % of GDP (latest year in brackets)")
    cur = d[~d.stale]
    _title(ax, f"SME lending is below 3% of GDP in {int((cur.value < 3).sum())} of {len(cur)} countries with current data",
           "FAS OUTL, commercial banks, counterparty SMEs, % of GDP. Grey = latest value before 2020 (stale; not counted).\n"
           f"Only {len(d)} of 54 African countries report this series at all. Bold = focus country (Uganda: not reported).")
    _source(fig, SOURCE_NOTE["fas"])
    _save(fig, "04_sme_lending_pct_gdp")
    return fig, d


# ---------------------------------------------------------------- 4 Findex gaps
def findex_gap(kl, names):
    wb = pd.read_csv(P / "worldbank_africa_long.csv")
    w = wb[wb.indicator.isin(["account.t.d", "fin22a"]) & (wb.year == 2024)].pivot_table(
        index="iso3", columns="indicator", values="value").dropna()
    ssf = w.loc[["SSF"]] if "SSF" in w.index else None
    d = w.drop(index=[i for i in ["SSF", "MEA", "WLD"] if i in w.index]).sort_values("account.t.d")
    fig, ax = plt.subplots(figsize=(9, 10.5))
    y = np.arange(len(d))
    ax.hlines(y, d["fin22a"], d["account.t.d"], color=MUTED, lw=1.5, zorder=1)
    ax.scatter(d["fin22a"], y, s=46, color=ORANGE, label="Borrowed from a formal financial institution", zorder=3, edgecolor="white", lw=1)
    ax.scatter(d["account.t.d"], y, s=46, color=BLUE, label="Has an account (bank or mobile money)", zorder=3, edgecolor="white", lw=1)
    for i, (c, r) in enumerate(d.iterrows()):
        ax.text(r["account.t.d"] + 1.5, i, f"{r['account.t.d']:.0f}%", va="center", fontsize=8, color=INK2)
        ax.text(r["fin22a"] - 1.5, i, f"{r['fin22a']:.0f}%", va="center", ha="right", fontsize=8, color=INK2)
    _ylabels(ax, list(d.index), names)
    ax.set_xlim(-8, 105); ax.grid(axis="y", visible=False)
    ax.set_xlabel("% of adults aged 15+ (Global Findex 2024)")
    sub = "Same survey wave (2024) for every country. Bold = focus country."
    if ssf is not None:
        sub += f" Sub-Saharan Africa: {ssf['account.t.d'].iloc[0]:.0f}% have an account, {ssf['fin22a'].iloc[0]:.0f}% borrowed formally."
    n_half = int((d["account.t.d"] >= 50).sum())
    _title(ax, f"Accounts are common; formal borrowing is rare (under 20% everywhere)",
           sub + f"\nAccount ownership is 50% or more in {n_half} of {len(d)} countries; formal borrowing tops out at {d['fin22a'].max():.0f}%.")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    _source(fig, SOURCE_NOTE["findex"] + " Indicators account.t.d and fin22a.")
    _save(fig, "05_findex_account_vs_borrowing")
    return fig, d, ssf


# ---------------------------------------------------------------- 5 food loss, electricity
def food_loss_regions():
    fl = pd.read_csv(P / "un_sdg_12_3_1_africa.csv")
    fl = fl[(fl.series == "AG_FLS_PCT") & (fl["product"] == "ALP")]
    yr = int(fl.year.max())
    order = ["World", "Sub-Saharan Africa", "Northern Africa", "Eastern Africa", "Middle Africa", "Southern Africa", "Western Africa"]
    d = fl[fl.year == yr].set_index("geo_name").value.reindex(order).dropna()
    fig, ax = plt.subplots(figsize=(9, 4.6))
    y = np.arange(len(d))
    ax.barh(y, d.values, height=0.62, color=[MUTED if n in ("World", "Sub-Saharan Africa") else BLUE for n in d.index])
    for i, v in enumerate(d.values):
        ax.text(v + 0.3, i, f"{v:.1f}%", va="center", fontsize=9, color=INK2)
    ax.set_yticks(y, d.index); ax.grid(axis="y", visible=False)
    ax.set_xlabel("Food lost after harvest up to (not including) retail, % of production, all products")
    sub = d.drop(index=["World", "Sub-Saharan Africa"])
    _title(ax, f"Africa's sub-regions lose {sub.min():.0f}–{sub.max():.0f}% of food after harvest, vs {d['World']:.0f}% worldwide",
           f"SDG 12.3.1a food loss percentage, {yr}. Grey = aggregates. Published for regions only: no African country has a value.")
    _source(fig, SOURCE_NOTE["sdg"])
    _save(fig, "06_food_loss_regions")
    return fig, d


def rural_electricity(kl, names):
    x = clean(kl, "EG.ELC.ACCS.RU.ZS")
    x = x[x.year >= 2020]
    d = x.sort_values("year").groupby("iso3").tail(1).set_index("iso3").sort_values("value")
    fig, ax = plt.subplots(figsize=(9, 12))
    y = np.arange(len(d))
    ax.barh(y, d.value, height=0.62, color=BLUE)
    for i, v in enumerate(d.value):
        ax.text(v + 0.8, i, f"{v:.0f}%", va="center", fontsize=7.5, color=INK2)
    _ylabels(ax, list(d.index), names)
    ax.set_xlim(0, 110); ax.grid(axis="y", visible=False)
    ax.set_xlabel("% of rural population with access to electricity (latest year, 2020 or later)")
    lo = int((d.value < 25).sum())
    _title(ax, f"In {lo} African countries, under a quarter of rural people have electricity",
           "WDI EG.ELC.ACCS.RU.ZS. Chad 2024 (100%, a source error) is excluded, so Chad shows 2023. Bold = focus country.")
    _source(fig, SOURCE_NOTE["wdi"])
    _save(fig, "07_rural_electricity")
    return fig, d

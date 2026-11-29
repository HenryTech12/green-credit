# Decisions log

Decisions made by the team, with the evidence behind each.

## D1. Assets financed in the prototype (2026-11-29)

**Decision:** three assets with quantified impact, plus solar dryers as a "measured asset".

| Asset | Impact shown | Main sources (see `data/assumptions/impact_parameters.csv`) |
|---|---|---|
| Solar walk-in cold room | Food loss avoided, income | UNEP & FAO 2022 (Box 29, company-reported, used as the **high** case); FAO 2011 SSA loss shares (low case) |
| Milk chiller (solar or biogas) | Milk loss, income, CO₂ | FAO SOFA 2019, Box 30 |
| Solar water pump | Diesel/CO₂ avoided, income | IRENA 2016; IPCC 2006; FAO/GACSA 2017 |
| Solar dryer | **"Impact not yet quantified"** | Matavel et al. 2021: SSA evidence is too thin to quantify loss reduction or cost |

For solar dryers, every loan records before-and-after losses, so the portfolio generates the evidence that the literature lacks. No made-up impact number is shown for dryers.

## D2. Headline statistic (2026-11-29)

**Decision:** "Active mobile money agents outnumber commercial bank branches in **35 of 38** African countries, by a median of **226×**" (both per 100,000 adults, same country and year, flagged observations excluded; `data/processed/headline_facts.csv`).

*Update, same day:* this was first decided as "36 of 39, 230×". Nigeria's active-agent series was then found to start only after its 2021 definition change (17.8 million agents in 2023), so it is excluded as not comparable. The decision (use active agents) is unchanged; only the figure moved.

**Why active, not registered:** registered counts include dormant agents. Active agents are the ones generating the transaction history our credit score uses. The registered-agent version (39 of 42, 290×) is kept as a robustness check.

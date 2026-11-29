// Shared impact display: low / base / high per metric, or an explicit "not quantified" note, plus sources.
import { el, fmtNum, fmtUSD, fmtNGN } from "../ui.js";
import { rangeBar } from "../charts.js";
import { rangeOf } from "../finance.js";

export const METRICS = [
  { key: "annual_benefit_usd", name: "Financial benefit", unit: "USD / year", fmt: (v) => fmtUSD(v), d: 0 },
  { key: "food_loss_avoided_t", name: "Food loss avoided", unit: "tonnes / year", fmt: (v) => `${fmtNum(v, 1)} t`, d: 1 },
  { key: "co2_avoided_t", name: "CO₂ avoided", unit: "t CO₂ / year", fmt: (v) => `${fmtNum(v, 1)} t`, d: 1 },
  { key: "diesel_avoided_l", name: "Diesel avoided", unit: "litres / year", fmt: (v) => `${fmtNum(v, 0)} L`, d: 0 },
];

export function impactPanel(asset, impact, ctx) {
  const wrap = el("div", { class: "metric-rows" });
  if (asset.measured_asset)
    wrap.append(el("div", { class: "callout warn" }, el("strong", {}, "Measured asset. "),
      "No study gives a reliable figure for how much loss a solar dryer prevents, so we show no number. ",
      "Each loan records losses before and after, so the portfolio builds the missing evidence."));
  for (const m of METRICS) {
    const r = rangeOf(impact[m.key]);
    const row = el("div", { class: "metric" });
    if (!r) {
      row.append(el("div", { class: "m-top" }, el("span", { class: "m-name" }, m.name), el("span", { class: "nq" }, "not quantified")),
        el("div", { class: "small muted" }, impact[m.key].note));
    } else {
      row.append(
        el("div", { class: "m-top" }, el("span", { class: "m-name" }, m.name),
          el("span", {}, el("span", { class: "m-base num" }, m.fmt(r.base)),
            m.key === "annual_benefit_usd" ? el("span", { class: "small muted" }, ` ≈ ${fmtNGN(r.base * ctx.cfg.fx_ngn_per_usd.value)}`) : null)),
        r.single ? el("div", { class: "m-range" }, "single published estimate (no range)")
                 : el("div", { class: "m-range num" }, `low ${m.fmt(r.low)} · high ${m.fmt(r.high)}`),
        rangeBar(r, r.high * 1.1, m.name),
        el("div", { class: "small muted" }, impact[m.key].note));
    }
    wrap.append(row);
  }
  return wrap;
}

export function sourcesList(asset, ctx) {
  const ids = new Set();
  for (const k of ["capex_usd", ...METRICS.map((m) => m.key)]) (asset[k]?.params || []).forEach((p) => ids.add(p));
  return el("ul", { class: "sources" }, [...ids].map((id) => {
    const p = ctx.params[id];
    if (!p) return el("li", {}, id);
    return el("li", {},
      el("strong", {}, p.parameter), ` [${p.status}] `,
      p.citation ? `${p.citation}${p.page_or_table ? `, ${p.page_or_table}` : ""}. ` : "",
      p.url ? el("a", { href: p.url, rel: "noopener", target: "_blank" }, "Source") : "",
      el("span", { class: "muted" }, ` (param: ${id})`));
  }));
}

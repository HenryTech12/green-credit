// View 3: portfolio and impact. Built from the loans approved in this browser session (synthetic).
import { el, fmtNGN, fmtCompactNGN, fmtPct, fmtNum, fmtUSD } from "../ui.js";
import { rangeBar } from "../charts.js";
import { rangeOf } from "../finance.js";
import * as store from "../store.js";
import { METRICS } from "./impact_panel.js";

export function renderPortfolio(root, ctx) {
  const st = store.getState();
  const apps = st.applications;
  const approved = apps.filter((a) => a.status === "approved");
  const decided = apps.filter((a) => a.status !== "pending");
  const live = st.log.filter((e) => e.type === "decision" && !e.undone);
  const overrides = live.filter((e) => e.override).length;
  const book = sum(approved, (a) => a.loan.principalNgn);
  const lgd = ctx.cfg.lgd.value;
  const expLoss = sum(approved, (a) => a.score.pd * lgd * a.loan.principalNgn);
  const expRepay = sum(approved, (a) => (1 - a.score.pd) * a.loan.totalRepayNgn + a.score.pd * (1 - lgd) * a.loan.principalNgn);
  const measured = approved.filter((a) => ctx.assets[a.assetId].measured_asset).length;
  root.replaceChildren();

  root.append(el("section", { class: "card", "aria-labelledby": "ph" },
    el("h2", { id: "ph" }, "Portfolio"),
    el("p", { class: "small muted" }, "All loans approved by officers in this browser. SYNTHETIC – illustrative only."),
    el("div", { class: "kpis" },
      kpi("Applications", fmtNum(apps.length), `${apps.length - decided.length} waiting`),
      kpi("Approved loans", fmtNum(approved.length), decided.length ? `${fmtPct(approved.length / decided.length, 0)} of decisions` : "–"),
      kpi("Loan book", fmtCompactNGN(book), fmtUSD(book / ctx.cfg.fx_ngn_per_usd.value)),
      kpi("Expected loss", fmtCompactNGN(expLoss), book ? `${fmtPct(expLoss / book)} of book (PD × LGD ${fmtPct(lgd, 0)})` : "–"),
      kpi("Expected collections", fmtCompactNGN(expRepay), "repayments + recoveries"),
      kpi("Model overrides", fmtNum(overrides), live.length ? `${fmtPct(overrides / live.length, 0)} of decisions` : "–"))));

  // impact totals
  const totals = {};
  for (const m of METRICS) {
    let lo = 0, base = 0, hi = 0, n = 0, nq = 0;
    for (const a of approved) {
      const r = rangeOf(a.impact[m.key]);
      if (!r) { nq++; continue; }
      lo += r.low; base += r.base; hi += r.high; n++;
    }
    totals[m.key] = { n, nq, r: n ? { low: lo, base, high: hi, single: lo === hi } : null };
  }
  root.append(el("section", { class: "card", "aria-labelledby": "ih" },
    el("h2", { id: "ih" }, "Environmental and financial impact per year (approved loans)"),
    el("p", { class: "small muted" }, "Sum of each loan's low, base and high case. Loans whose asset has no sourced figure for a metric are counted as “not quantified”, never as zero."),
    el("div", { class: "grid cols-2" }, METRICS.map((m) => {
      const t = totals[m.key];
      return el("div", { class: "metric" },
        el("div", { class: "m-top" }, el("span", { class: "m-name" }, m.name),
          t.r ? el("span", { class: "m-base num" }, m.fmt(t.r.base)) : el("span", { class: "nq" }, "none yet")),
        t.r ? el("div", { class: "m-range num" }, `low ${m.fmt(t.r.low)} · high ${m.fmt(t.r.high)} · from ${t.n} loan(s)`) : null,
        t.r ? rangeBar(t.r, t.r.high * 1.1 || 1, m.name) : null,
        t.nq ? el("div", { class: "small muted" }, `${t.nq} approved loan(s) not quantified for this metric`) : null);
    })),
    measured ? el("p", { class: "callout warn" }, `${measured} approved solar-dryer loan(s) are “measured assets”: their impact will be recorded after installation, not projected.`) : null));

  // governance: human decisions by group (gender and location are not model inputs)
  const rows = [];
  for (const [attr, label] of [["owner_gender", "Owner gender"], ["location", "Location"]]) {
    const groups = [...new Set(apps.map((a) => a[attr]))].sort();
    for (const g of groups) {
      const d = decided.filter((a) => a[attr] === g);
      const ap = d.filter((a) => a.status === "approved").length;
      const ov = live.filter((e) => apps.find((a) => a.appId === e.appId)?.[attr] === g && e.override).length;
      rows.push([label, g, d.length, d.length ? fmtPct(ap / d.length, 0) : "–",
        fmtPct(avg(apps.filter((a) => a[attr] === g), (a) => a.score.pd)), ov]);
    }
  }
  root.append(el("section", { class: "card", "aria-labelledby": "gh" },
    el("h2", { id: "gh" }, "Governance: decisions by group"),
    el("p", { class: "small muted" }, "Gender and location are never model inputs. This table monitors the combined human + model outcome. See docs/model_card.md for the model's own fairness check."),
    el("div", { class: "table-wrap" }, el("table", {},
      el("thead", {}, el("tr", {}, ["Attribute", "Group", "Decided", "Approval rate", "Mean model PD", "Overrides"].map((h) => el("th", { scope: "col" }, h)))),
      el("tbody", {}, rows.map((r) => el("tr", {}, r.map((c, i) => el("td", { class: i >= 2 ? "num" : "" }, c))))))),
    el("div", { class: "btn-row", style: "margin-top:1rem" },
      el("button", { class: "btn ghost small", type: "button", onclick: () => {
        if (confirm("Reset the demo? This clears all decisions and applications stored in this browser.")) store.reset();
      } }, "Reset demo data"))));
}

const sum = (xs, f) => xs.reduce((s, x) => s + f(x), 0);
const avg = (xs, f) => (xs.length ? sum(xs, f) / xs.length : null);
function kpi(label, value, sub) {
  return el("div", { class: "kpi" }, el("div", { class: "label" }, label), el("div", { class: "value num" }, value),
    sub ? el("div", { class: "sub" }, sub) : null);
}

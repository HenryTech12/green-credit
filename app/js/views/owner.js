// View 1: small business owner. Pick equipment, see the loan, affordability and projected impact, apply.
import { el, fmtNGN, fmtUSD, fmtPct, fmtNum, SECTOR, toast } from "../ui.js";
import { inflowBars } from "../charts.js";
import { reasonText } from "../scoring.js";
import * as store from "../store.js";
import { impactPanel, sourcesList } from "./impact_panel.js";

let sel = { applicantId: null, assetId: "solar_cold_room", units: 1, quoteUsd: 1500 };

export function renderOwner(root, ctx) {
  if (!sel.applicantId) sel.applicantId = ctx.applicants[0].id;
  const applicant = ctx.applicants.find((a) => a.id === sel.applicantId);
  const asset = ctx.assets[sel.assetId];
  const app = ctx.buildApplication(applicant, sel.assetId, sel.units, sel.quoteUsd, "owner");
  const f = applicant.features;
  root.replaceChildren();

  root.append(el("div", { class: "grid cols-2" },
    // ---- step 1: business
    el("section", { class: "card", "aria-labelledby": "o1" },
      el("h2", { id: "o1", class: "step-title" }, el("span", { class: "step-n" }, "1"), "Your business"),
      el("div", { class: "field" },
        el("label", { for: "bizSel" }, "Demo business (synthetic)"),
        selectEl("bizSel", ctx.applicants.map((a) => [a.id, `${a.id} · ${SECTOR[a.sector]} · ${cap(a.location)}`]), sel.applicantId,
          (v) => { sel.applicantId = v; renderOwner(root, ctx); }),
        el("div", { class: "hint" }, "Each demo business has 12 months of simulated mobile money history.")),
      el("div", { class: "kpis" },
        kpi("Average monthly inflow", fmtNGN(Math.expm1(f.log_avg_inflow)), fmtUSD(Math.expm1(f.log_avg_inflow) / ctx.cfg.fx_ngn_per_usd.value)),
        kpi("Months with income", fmtPct(f.active_month_share, 0), `${f.months_observed} months observed`),
        kpi("Account age", `${Math.round(f.tenure_months)} months`, "mobile money")),
      el("h3", { class: "small muted", style: "margin-top:1rem" }, "Monthly inflows, last 12 months"),
      inflowBars(applicant.inflow_12m_ngn)),

    // ---- step 2: equipment
    el("section", { class: "card", "aria-labelledby": "o2" },
      el("h2", { id: "o2", class: "step-title" }, el("span", { class: "step-n" }, "2"), "Choose equipment"),
      el("fieldset", { style: "border:0;padding:0;margin:0" },
        el("legend", { class: "visually-hidden" }, "Equipment to finance"),
        el("div", { class: "assets" }, Object.values(ctx.assets).map((a) => el("div", { class: "asset-opt" },
          el("input", { type: "radio", name: "asset", id: `a-${a.id}`, value: a.id, checked: a.id === sel.assetId,
            onchange: () => { sel.assetId = a.id; renderOwner(root, ctx); } }),
          el("label", { for: `a-${a.id}` },
            el("span", { class: "t" }, a.name),
            el("span", { class: "d" }, a.capex_usd.base != null ? `about ${fmtUSD(a.capex_usd.base)} per unit` : "price: supplier quote"),
            el("span", { class: "d" }, a.who)))))),
      el("div", { class: "grid cols-2", style: "margin-top:.9rem" },
        asset.capex_usd.base != null
          ? el("div", { class: "field" }, el("label", { for: "units" }, "Number of units"),
              el("input", { type: "number", id: "units", min: 1, max: 5, step: 1, value: sel.units, inputmode: "numeric",
                onchange: (e) => { sel.units = clamp(+e.target.value, 1, 5); renderOwner(root, ctx); } }))
          : el("div", { class: "field" }, el("label", { for: "quote" }, "Supplier quote (USD)"),
              el("input", { type: "number", id: "quote", min: 100, max: 50000, step: 50, value: sel.quoteUsd, inputmode: "decimal",
                onchange: (e) => { sel.quoteUsd = clamp(+e.target.value, 100, 50000); renderOwner(root, ctx); } }),
              el("div", { class: "hint" }, "No published price for solar dryers, so the loan uses your quote.")))),
  ));

  // ---- step 3: loan
  const L = app.loan, A = app.afford;
  root.append(el("section", { class: "card", "aria-labelledby": "o3", style: "margin-top:1rem" },
    el("h2", { id: "o3", class: "step-title" }, el("span", { class: "step-n" }, "3"), "Your loan"),
    el("p", { class: "small" }, el("strong", {}, "Lender: "), ctx.cfg.operating_model.lender,
      ". Green SME Credit is the platform that scores and routes your application; it does not lend."),
    L ? el("div", { class: "kpis" },
      kpi("Equipment price", fmtUSD(L.capexUsd), fmtNGN(L.capexUsd * ctx.cfg.fx_ngn_per_usd.value)),
      kpi("Your down payment", fmtUSD(L.downUsd), `${fmtPct(ctx.cfg.down_payment_share.value, 0)} of price`),
      kpi("Loan amount", fmtNGN(L.principalNgn), fmtUSD(L.principalUsd)),
      kpi("Monthly repayment", fmtNGN(L.paymentNgn), `${L.months} months at ${fmtPct(L.rate, 2)} a year`),
    ) : el("p", {}, "Enter a supplier quote to see the loan."),
    A ? el("div", { class: A.coverage != null && A.coverage >= 1 ? "callout" : "callout warn" },
      el("p", {}, el("strong", {}, "Can the equipment pay for itself? "),
        A.coverage == null
          ? `Repayment is ${fmtPct(A.shareOfInflow, 0)} of your current monthly inflow. This equipment's income effect is not yet quantified, so repayment must come from existing income.`
          : `The equipment is expected to bring in about ${fmtNGN(A.benefitMonthlyNgn)} a month (base case), ${fmtNum(A.coverage, 1)}× the repayment. `
            + `Repayment is ${fmtPct(A.shareOfInflow, 0)} of your current monthly inflow.`),
      el("p", { class: "small muted", style: "margin:0" }, "The equipment itself secures the loan (rent-to-own), so no land or house is needed as collateral.")) : null,
    el("p", { class: "small muted" },
      `Terms: interest ${fmtPct(ctx.cfg.interest_rate.value, 2)} (${ctx.cfg.interest_rate.source}); down payment ${fmtPct(ctx.cfg.down_payment_share.value, 0)} (${ctx.cfg.down_payment_share.source}); `
      + `${L ? L.months : ctx.cfg.term_months.value} months (${L ? L.termSource : ctx.cfg.term_months.source}); NGN ${fmtNum(ctx.cfg.fx_ngn_per_usd.value, 2)} per USD (${ctx.cfg.fx_ngn_per_usd.source} ${ctx.cfg.fx_ngn_per_usd.year}).`),
    el("details", {}, el("summary", {}, "Who is involved in your loan"),
      el("ul", { class: "sources" },
        ["lender", "platform", "mobile_money", "supplier", "funders"].map((k) => el("li", {}, ctx.cfg.operating_model[k]))),
      el("p", { class: "small muted" }, ctx.cfg.operating_model.note))));

  // ---- step 4: impact + what lenders see
  root.append(el("div", { class: "grid cols-2", style: "margin-top:1rem" },
    el("section", { class: "card", "aria-labelledby": "o4" },
      el("h2", { id: "o4", class: "step-title" }, el("span", { class: "step-n" }, "4"), "Projected impact per year"),
      impactPanel(asset, app.impact, ctx),
      el("details", {}, el("summary", {}, "Sources for these numbers"), sourcesList(asset, ctx))),
    el("section", { class: "card", "aria-labelledby": "o5" },
      el("h2", { id: "o5" }, "What a lender sees in your mobile money history"),
      el("p", { class: "small muted" }, "Plain-language reasons from the credit model. A loan officer makes the final decision."),
      app.score.strengths.length ? el("div", {}, el("h3", {}, "Strengths"),
        el("ul", { class: "reasons strength" }, app.score.strengths.map((r) => el("li", {}, reasonText(r))))) : null,
      app.score.risks.length ? el("div", {}, el("h3", {}, "Things that raise risk"),
        el("ul", { class: "reasons risk" }, app.score.risks.map((r) => el("li", {}, reasonText(r))))) : null,
      app.score.lowConfidence ? el("p", { class: "callout warn" }, "Your application will get a closer look from a loan officer: ",
        app.score.confidenceReasons.join("; "), ".") : null,
      el("div", { class: "btn-row", style: "margin-top:1rem" },
        el("button", { class: "btn", type: "button", disabled: !L, onclick: () => {
          const a = ctx.buildApplication(applicant, sel.assetId, sel.units, sel.quoteUsd, "owner");
          store.submit(a);
          toast(`Application ${a.appId} sent to the loan officer queue.`);
          ctx.goTo("officer", a.appId);
        } }, "Apply for this loan"),
        el("span", { class: "small muted" }, "Goes to the loan officer queue")))));
}

const cap = (s) => s[0].toUpperCase() + s.slice(1);
const clamp = (v, a, b) => Math.min(b, Math.max(a, Number.isFinite(v) ? v : a));
function kpi(label, value, sub) {
  return el("div", { class: "kpi" }, el("div", { class: "label" }, label), el("div", { class: "value num" }, value),
    sub ? el("div", { class: "sub" }, sub) : null);
}
function selectEl(id, options, value, onChange) {
  return el("select", { id, onchange: (e) => onChange(e.target.value) },
    options.map(([v, t]) => el("option", { value: v, selected: v === value }, t)));
}

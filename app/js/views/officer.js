// View 2: loan officer. Queue with model scores; a human approves or overrides every loan with a reason code.
import { el, fmtNGN, fmtUSD, fmtPct, fmtNum, SECTOR, recBadge, toast, download } from "../ui.js";
import { inflowBars, pdRange } from "../charts.js";
import { reasonText } from "../scoring.js";
import * as store from "../store.js";
import { impactPanel } from "./impact_panel.js";

let filter = "pending";
let selected = null;
const FILTERS = [["pending", "To decide"], ["manual_review", "Manual review"], ["decided", "Decided"], ["all", "All"]];

export function renderOfficer(root, ctx, focusId) {
  const st = store.getState();
  if (focusId) { selected = focusId; filter = "all"; }
  const apps = st.applications.filter((a) =>
    filter === "all" ? true : filter === "pending" ? a.status === "pending"
      : filter === "decided" ? a.status !== "pending" : a.status === "pending" && a.score.recommendation === "manual_review");
  if (!selected || !st.applications.some((a) => a.appId === selected)) selected = apps[0]?.appId ?? null;
  const app = st.applications.find((a) => a.appId === selected);
  root.replaceChildren();

  const officerField = el("div", { class: "field", style: "max-width:260px" },
    el("label", { for: "officerName" }, "Signed in as (partner-lender officer)"),
    el("input", { type: "text", id: "officerName", value: st.officer, autocomplete: "off",
      onchange: (e) => store.setOfficer(e.target.value.trim()) }));

  const queue = el("section", { class: "card", "aria-labelledby": "qh" },
    el("h2", { id: "qh" }, "Application queue"),
    officerField,
    el("div", { class: "queue-filters", role: "group", "aria-label": "Filter queue" },
      FILTERS.map(([k, t]) => el("button", { type: "button", class: "btn ghost small", "aria-pressed": String(filter === k),
        onclick: () => { filter = k; selected = null; renderOfficer(root, ctx); } }, `${t} (${count(st, k)})`))),
    apps.length ? el("ul", { class: "queue" }, apps.map((a) => el("li", {},
      el("button", { type: "button", "aria-current": String(a.appId === selected),
        onclick: () => { selected = a.appId; renderOfficer(root, ctx); document.getElementById("detail")?.focus(); } },
        el("span", { class: "q-id" }, `${a.appId} · ${ctx.assets[a.assetId].name}`),
        statusBadge(a),
        el("span", { class: "q-sub num" }, `${SECTOR[a.sector]} · ${a.location} · loan ${fmtNGN(a.loan.principalNgn)} · PD ${fmtPct(a.score.pd)}`))))) :
      el("p", { class: "muted" }, "Nothing here."));

  root.append(el("div", { class: "officer-layout" }, queue,
    el("div", {}, app ? detail(app, ctx, root) : el("div", { class: "card" }, "Select an application."), logPanel(ctx, root))));
}

function count(st, k) {
  return st.applications.filter((a) => k === "all" ? true : k === "pending" ? a.status === "pending"
    : k === "decided" ? a.status !== "pending" : a.status === "pending" && a.score.recommendation === "manual_review").length;
}

function statusBadge(a) {
  if (a.status === "approved") return el("span", { class: "badge approve" }, el("span", { "aria-hidden": "true" }, "✓"), "Approved");
  if (a.status === "declined") return el("span", { class: "badge decline" }, el("span", { "aria-hidden": "true" }, "✕"), "Declined");
  return recBadge(a.score.recommendation, "");
}

function detail(a, ctx, root) {
  const s = a.score, L = a.loan, A = a.afford, t = ctx.model.decision.threshold_pd;
  const decided = a.status !== "pending";
  const lastDecision = [...store.getState().log].reverse().find((e) => e.type === "decision" && e.appId === a.appId && !e.undone);
  const form = decided ? el("div", { class: "callout" },
      el("strong", {}, `${a.status === "approved" ? "Approved" : "Declined"} by ${lastDecision?.officer}`),
      ` · reason: ${reasonLabel(ctx, lastDecision?.reasonCode)}${lastDecision?.note ? ` · "${lastDecision.note}"` : ""}`,
      lastDecision?.override ? el("span", { class: "badge manual_review", style: "margin-left:.5rem" }, "Override") : null)
    : decisionForm(a, ctx, root);

  return el("section", { class: "card", id: "detail", tabindex: "-1", "aria-labelledby": "dh" },
    el("div", { class: "btn-row", style: "justify-content:space-between" },
      el("h2", { id: "dh", style: "margin:0" }, `${a.appId}: ${ctx.assets[a.assetId].name}`), recBadge(s.recommendation)),
    // Owner gender is deliberately not shown to the officer (not relevant to credit; avoids bias).
    // It is used only in the portfolio's governance table to monitor outcomes by group.
    el("p", { class: "muted small" }, `${a.applicantId} · ${SECTOR[a.sector]} · ${a.location} · `,
      a.source === "owner" ? "submitted in the owner view" : "demo application", " · SYNTHETIC"),
    el("p", { class: "small muted" }, `Lender: ${ctx.cfg.operating_model.lender}. You decide; the platform's model only recommends.`),
    el("h3", {}, "Credit score"),
    el("p", { class: "num" }, `Probability of default ${fmtPct(s.pd)} (90% range ${fmtPct(s.lo)}–${fmtPct(s.hi)}). `,
      `Break-even cut-off ${fmtPct(t)}.`),
    el("div", { class: "range-wrap" }, pdRange(s.pd, s.lo, s.hi, t)),
    s.lowConfidence ? el("div", { class: "callout warn", role: "note" }, el("strong", {}, "Low confidence → manual review. "),
      s.confidenceReasons.join("; "), ".") : null,
    el("div", { class: "grid cols-2" },
      el("div", {}, el("h3", {}, "Raises risk"), s.risks.length
        ? el("ul", { class: "reasons risk" }, s.risks.map((r) => el("li", {}, reasonText(r)))) : el("p", { class: "muted" }, "No strong risk factors.")),
      el("div", {}, el("h3", {}, "Lowers risk"), s.strengths.length
        ? el("ul", { class: "reasons strength" }, s.strengths.map((r) => el("li", {}, reasonText(r)))) : el("p", { class: "muted" }, "No strong protective factors."))),
    el("h3", {}, "Cash flow, last 12 months"),
    inflowBars(a.inflow12, { height: 120 }),
    el("h3", { style: "margin-top:1rem" }, "Loan and affordability"),
    el("div", { class: "kpis" },
      kpi("Loan", fmtNGN(L.principalNgn), `${fmtUSD(L.principalUsd)} · ${a.units} unit(s)`),
      kpi("Monthly repayment", fmtNGN(L.paymentNgn), `${L.months} months`),
      kpi("Repayment / current inflow", fmtPct(A.shareOfInflow, 0), `inflow ${fmtNGN(A.avgInflowNgn)}/month`),
      kpi("Asset income / repayment", A.coverage == null ? "not quantified" : `${fmtNum(A.coverage, 1)}×`, "base case")),
    el("details", {}, el("summary", {}, "Projected impact of this loan"), impactPanel(ctx.assets[a.assetId], a.impact, ctx)),
    el("h3", { style: "margin-top:1rem" }, "Your decision"),
    form);
}

function decisionForm(a, ctx, root) {
  const rec = a.score.recommendation;
  const warn = el("p", { class: "callout warn", hidden: true, id: "overrideWarn" });
  const noteHint = el("div", { class: "hint", id: "noteHint" }, "Optional, unless the reason is “Other” or you override the model.");
  const form = el("form", { "aria-describedby": "decHelp", onsubmit: (e) => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const decision = fd.get("decision"), code = fd.get("reason"), note = (fd.get("note") || "").trim();
      const override = rec !== "manual_review" && ((rec === "approve") !== (decision === "approved"));
      if (!decision) return toast("Choose approve or decline.");
      if (!code) return toast("A reason code is required for every decision.");
      if ((code === "OTHER" || override) && !note) return toast("Add a note: required for “Other” and for overrides.");
      store.decide(a.appId, decision, code, note);
      toast(`${a.appId} ${decision}${override ? " (override logged)" : ""}.`);
    } },
    el("p", { id: "decHelp", class: "small muted" }, "Every loan needs a human decision and a reason code. Overrides of the model are flagged in the log."),
    el("fieldset", { style: "border:0;padding:0;margin:0 0 .75rem" },
      el("legend", { style: "font-weight:600;margin-bottom:.25rem" }, "Decision"),
      el("div", { class: "btn-row" },
        radio("decision", "approved", "Approve", rec === "approve", onDecision),
        radio("decision", "declined", "Decline", rec === "decline", onDecision))),
    el("div", { class: "field" }, el("label", { for: "reason" }, "Reason code (required)"),
      el("select", { id: "reason", name: "reason", required: true },
        el("option", { value: "" }, "Choose a reason…"),
        ctx.cfg.officer_reason_codes.map((r) => el("option", { value: r.code, selected: r.code === "AGREE" && rec !== "manual_review" }, r.text)))),
    el("div", { class: "field" }, el("label", { for: "note" }, "Note"), el("textarea", { id: "note", name: "note" }), noteHint),
    warn,
    el("div", { class: "btn-row" }, el("button", { class: "btn", type: "submit" }, "Record decision")));
  function onDecision(v) {
    const override = rec !== "manual_review" && ((rec === "approve") !== (v === "approved"));
    warn.hidden = !override;
    warn.textContent = override ? `This overrides the model's “${rec}” recommendation. A note is required and the override is logged.` : "";
    const sel = form.querySelector("#reason");
    if (override && sel.value === "AGREE") sel.value = "";
  }
  return form;
}

function logPanel(ctx, root) {
  const st = store.getState();
  const rows = [...st.log].reverse();
  return el("section", { class: "card", "aria-labelledby": "lh" },
    el("div", { class: "btn-row", style: "justify-content:space-between" },
      el("h2", { id: "lh", style: "margin:0" }, "Action log"),
      el("div", { class: "btn-row" },
        el("button", { class: "btn ghost small", type: "button", disabled: !st.log.some((e) => e.type === "decision" && !e.undone),
          onclick: () => { const u = store.undoLast(); if (u) toast(`Undid decision #${u.seq} on ${u.appId}.`); } }, "↶ Undo last decision"),
        el("button", { class: "btn ghost small", type: "button", onclick: () => download("decision_log.csv", store.logCsv()) }, "Export CSV"))),
    el("p", { class: "small muted" }, "Append-only: undone decisions stay in the log, struck through, with an undo entry. Stored only in this browser."),
    el("div", { class: "table-wrap" }, el("table", {},
      el("thead", {}, el("tr", {}, ["#", "Time", "Application", "Model", "Decision", "Override", "Reason", "Officer"].map((h) => el("th", { scope: "col" }, h)))),
      el("tbody", {}, rows.length ? rows.map((e) => el("tr", { class: e.undone ? "undone" : "" },
        el("td", { class: "num" }, e.seq),
        el("td", { class: "num" }, new Date(e.time).toLocaleString()),
        el("td", {}, e.appId),
        el("td", {}, e.type === "undo" ? "–" : e.modelRecommendation.replace("_", " ")),
        el("td", {}, e.type === "undo" ? `undo of #${e.undoes}` : e.decision),
        el("td", {}, e.type === "undo" ? "" : e.override ? "yes" : "no"),
        el("td", {}, e.type === "undo" ? "" : reasonLabel(ctx, e.reasonCode) + (e.note ? ` — ${e.note}` : "")),
        el("td", {}, e.officer))) : el("tr", {}, el("td", { colspan: 8, class: "muted" }, "No actions yet."))))));
}

const reasonLabel = (ctx, code) => ctx.cfg.officer_reason_codes.find((r) => r.code === code)?.text ?? code ?? "";
function radio(name, value, label, checked, onChange) {
  const id = `${name}-${value}`;
  return el("label", { for: id, class: "btn ghost small", style: "display:inline-flex;gap:.4rem;align-items:center;font-weight:600" },
    el("input", { type: "radio", id, name, value, checked, onchange: () => onChange(value) }), label);
}
function kpi(label, value, sub) {
  return el("div", { class: "kpi" }, el("div", { class: "label" }, label), el("div", { class: "value num", style: "font-size:1.15rem" }, value),
    sub ? el("div", { class: "sub" }, sub) : null);
}

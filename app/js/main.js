// Entry point: load data, build applications, wire the role switcher and theme.
import { score } from "./scoring.js";
import { loanFor, impactFor, affordability } from "./finance.js";
import * as store from "./store.js";
import { renderOwner } from "./views/owner.js";
import { renderOfficer } from "./views/officer.js";
import { renderPortfolio } from "./views/portfolio.js";

const VIEWS = ["owner", "officer", "portfolio"];

function parseCSV(text) {
  const rows = []; let row = [], cur = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"' && text[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c; }
    else if (c === '"') q = true;
    else if (c === ",") { row.push(cur); cur = ""; }
    else if (c === "\n" || c === "\r") { if (c === "\r" && text[i + 1] === "\n") i++; row.push(cur); rows.push(row); row = []; cur = ""; }
    else cur += c;
  }
  if (cur || row.length) { row.push(cur); rows.push(row); }
  const [head, ...body] = rows.filter((r) => r.length > 1);
  return body.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""])));
}

async function loadAll() {
  const get = (p) => fetch(p).then((r) => { if (!r.ok) throw new Error(`${p}: HTTP ${r.status}`); return r; });
  const [model, assets, cfg, applicants, csv] = await Promise.all([
    get("model/credit_model.json").then((r) => r.json()), get("data/assets.json").then((r) => r.json()),
    get("data/config.json").then((r) => r.json()), get("data/applicants.json").then((r) => r.json()),
    get("data/impact_parameters.csv").then((r) => r.text()),
  ]);
  return { model, assets: Object.fromEntries(assets.assets.map((a) => [a.id, a])), cfg,
           applicants: applicants.applicants, params: Object.fromEntries(parseCSV(csv).map((p) => [p.param_id, p])) };
}

let appSeq = 0;
function makeBuilder(ctx) {
  return function buildApplication(applicant, assetId, units = 1, quoteUsd = null, source = "demo") {
    const asset = ctx.assets[assetId];
    const s = score(ctx.model, applicant.features);
    const loan = loanFor(asset, ctx.cfg, { units, quoteUsd: quoteUsd ?? applicant.dryer_quote_usd });
    appSeq += 1;
    return {
      appId: `APP-${String(appSeq).padStart(3, "0")}`,
      applicantId: applicant.id, source, assetId, units, quoteUsd, sector: applicant.sector, location: applicant.location,
      owner_gender: applicant.owner_gender, features: applicant.features, inflow12: applicant.inflow_12m_ngn,
      score: s, loan, impact: impactFor(asset, units), afford: affordability(applicant.features, loan, asset, ctx.cfg),
      submittedAt: new Date().toISOString(),
    };
  };
}

function setupTabs(ctx) {
  const tabs = VIEWS.map((v) => document.getElementById(`tab-${v}`));
  const show = (v, focusId) => {
    VIEWS.forEach((x, i) => {
      const on = x === v;
      tabs[i].setAttribute("aria-selected", String(on)); tabs[i].tabIndex = on ? 0 : -1;
      document.getElementById(`view-${x}`).hidden = !on;
    });
    ctx.current = v; render(ctx, focusId);
    if (location.hash !== `#${v}`) history.replaceState(null, "", `#${v}`);
  };
  tabs.forEach((t, i) => {
    t.addEventListener("click", () => show(VIEWS[i]));
    t.addEventListener("keydown", (e) => {
      const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (e.key === "Home" || e.key === "End" || d) {
        e.preventDefault();
        const j = e.key === "Home" ? 0 : e.key === "End" ? tabs.length - 1 : (i + d + tabs.length) % tabs.length;
        tabs[j].focus(); show(VIEWS[j]);
      }
    });
  });
  ctx.goTo = (v, focusId) => { show(v, focusId); tabs[VIEWS.indexOf(v)].focus(); };
  const initial = VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "owner";
  show(initial);
  // links, back/forward and typed URLs that change only the hash
  addEventListener("hashchange", () => {
    const v = location.hash.slice(1);
    if (VIEWS.includes(v) && v !== ctx.current) show(v);
  });
}

function render(ctx, focusId) {
  const v = ctx.current;
  if (v === "owner") renderOwner(document.getElementById("view-owner"), ctx);
  if (v === "officer") renderOfficer(document.getElementById("view-officer"), ctx, focusId);
  if (v === "portfolio") renderPortfolio(document.getElementById("view-portfolio"), ctx);
  const pending = store.getState().applications.filter((a) => a.status === "pending").length;
  document.getElementById("pendingCount").textContent = pending || "";
}

function setupTheme() {
  const btn = document.getElementById("themeBtn");
  const apply = (t) => { if (t) document.documentElement.dataset.theme = t; else delete document.documentElement.dataset.theme; };
  let saved = null;
  try { saved = localStorage.getItem("greencredit.theme"); } catch { /* ignore */ }
  apply(saved);
  btn.addEventListener("click", () => {
    const dark = document.documentElement.dataset.theme
      ? document.documentElement.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    const next = dark ? "light" : "dark";
    apply(next);
    try { localStorage.setItem("greencredit.theme", next); } catch { /* ignore */ }
  });
}

async function start() {
  setupTheme();
  try {
    const ctx = await loadAll();
    ctx.buildApplication = makeBuilder(ctx);
    const demo = ctx.applicants.map((a) => ctx.buildApplication(a, a.asset_id, 1, a.dryer_quote_usd, "demo"));
    const st = store.init(demo);
    appSeq = Math.max(appSeq, st.applications.length);
    document.getElementById("loading").remove();
    store.subscribe(() => render(ctx));
    setupTabs(ctx);
  } catch (err) {
    document.getElementById("loading").textContent =
      `Could not load the app data (${err.message}). If you opened index.html from disk, serve the folder instead: python -m http.server -d app`;
    console.error(err);
  }
}
start();

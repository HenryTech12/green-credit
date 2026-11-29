// Application state: applications, officer decisions and an append-only action log with undo.
// Persisted in this browser only (localStorage). Every read/write is guarded: the app works without it.

const KEY = "greencredit.v2";   // v2: decision D6 terms (22% rate, 60-month long term)
let state = null;
const listeners = new Set();

export const getState = () => state;
export const subscribe = (fn) => listeners.add(fn);
const emit = () => { save(); listeners.forEach((fn) => fn(state)); };

function save() {
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* storage unavailable: keep in memory */ }
}
function load() {
  try { const s = localStorage.getItem(KEY); return s ? JSON.parse(s) : null; } catch { return null; }
}

/** First visit: queue all demo applicants and seed a few decisions so the portfolio isn't empty. */
export function init(demoApps, seedCount = 8) {
  state = load();
  if (state && state.version === 2) return state;
  state = { version: 2, officer: "Officer 1", seq: 0, applications: demoApps.map((a) => ({ ...a, status: "pending" })), log: [] };
  const seedable = state.applications.filter((a) => a.score.recommendation !== "manual_review").slice(0, seedCount);
  for (const a of seedable) {
    record(a.appId, a.score.recommendation === "approve" ? "approved" : "declined", "AGREE",
      "Demo seed: decision pre-loaded so the portfolio view has data", "Demo seed", false);
  }
  save();
  return state;
}

export function reset() {
  try { localStorage.removeItem(KEY); } catch { /* ignore */ }
  location.reload();
}

export function setOfficer(name) { state.officer = name || "Officer 1"; save(); }

export function submit(app) {
  state.applications.unshift({ ...app, status: "pending" });
  emit();
}

function record(appId, decision, reasonCode, note, officer, notify = true) {
  const app = state.applications.find((a) => a.appId === appId);
  const rec = app.score.recommendation;
  const override = rec !== "manual_review" && ((rec === "approve") !== (decision === "approved"));
  state.seq += 1;
  state.log.push({
    seq: state.seq, time: new Date().toISOString(), type: "decision", appId, applicant: app.applicantId,
    asset: app.assetId, modelRecommendation: rec, pd: app.score.pd, decision, override,
    reasonCode, note: note || "", officer: officer || state.officer, prevStatus: app.status, undone: false,
  });
  app.status = decision;
  if (notify) emit();
}

export function decide(appId, decision, reasonCode, note) {
  if (!reasonCode) throw new Error("A reason code is required");
  record(appId, decision, reasonCode, note, state.officer);
}

/** Undo the latest decision that has not been undone. The original entry stays in the log, struck through. */
export function undoLast() {
  const last = [...state.log].reverse().find((e) => e.type === "decision" && !e.undone);
  if (!last) return null;
  last.undone = true;
  const app = state.applications.find((a) => a.appId === last.appId);
  app.status = last.prevStatus;
  state.seq += 1;
  state.log.push({ seq: state.seq, time: new Date().toISOString(), type: "undo", undoes: last.seq, appId: last.appId,
                   applicant: last.applicant, officer: state.officer, undone: false });
  emit();
  return last;
}

export function logCsv() {
  const cols = ["seq", "time", "type", "appId", "applicant", "asset", "modelRecommendation", "pd", "decision",
                "override", "reasonCode", "note", "officer", "undoes", "undone"];
  const q = (v) => `"${String(v ?? "").replaceAll('"', '""')}"`;
  return [cols.join(","), ...state.log.map((e) => cols.map((c) => q(e[c])).join(","))].join("\n");
}

// Browser-side credit scoring from app/model/credit_model.json.
// SYNTHETIC - illustrative only. Mirrors src/model/train.py exactly
// (checked by src/model/check_js_parity.mjs against data/synthetic/synthetic_scored_test.csv).

const sigmoid = (x) => 1 / (1 + Math.exp(-x));

function percentile(sorted, p) {
  // numpy default (linear interpolation)
  const idx = (sorted.length - 1) * p;
  const lo = Math.floor(idx), hi = Math.ceil(idx);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
}

export function formatValue(fmt, v) {
  switch (fmt) {
    case "ngn_exp": return `NGN ${(100 * Math.round(Math.expm1(v) / 100)).toLocaleString("en-US")}`; // nearest 100 naira
    case "pct": return `${Math.round(100 * v)}%`;
    case "pct_signed": { const x = 100 * v; return `${x >= 0 ? "+" : ""}${x.toFixed(1)}% per month`; }
    case "int": return `${Math.round(v)}`;
    default: return v.toFixed(2);
  }
}

/**
 * Score one applicant.
 * @param {object} model  parsed credit_model.json
 * @param {object} x      feature values keyed by feature name, plus months_observed
 * @returns {{pd:number, lo:number, hi:number, recommendation:string, lowConfidence:boolean,
 *            confidenceReasons:string[], risks:object[], strengths:object[], contributions:object[]}}
 */
export function score(model, x) {
  const f = model.features;
  const z = f.map((ft) => (x[ft.name] - ft.mean) / ft.std);
  const pd = sigmoid(model.intercept + f.reduce((s, ft, i) => s + ft.coef * z[i], 0));

  const boots = model.bootstrap.coefs.map((row) =>
    sigmoid(row[0] + f.reduce((s, _, i) => s + row[i + 1] * z[i], 0))).sort((a, b) => a - b);
  const lo = percentile(boots, 0.05), hi = percentile(boots, 0.95);

  const d = model.decision, t = d.threshold_pd;
  const confidenceReasons = [];
  if (x.months_observed < d.min_months || x.active_month_share < d.min_active_share)
    confidenceReasons.push("Thin file: under 6 months of history or few active months");
  if (lo <= t && hi >= t) confidenceReasons.push("Score is close to the cut-off: the 90% range crosses it");
  const lowConfidence = confidenceReasons.length > 0;
  const recommendation = lowConfidence ? "manual_review" : (pd < t ? "approve" : "decline");

  const rr = model.reason_rule;
  const contributions = f.map((ft, i) => ({
    feature: ft.name, contribution: ft.coef * z[i],
    text: z[i] > 0 ? ft.text_if_above : ft.text_if_below,
    display: ft.display, value: formatValue(ft.format, x[ft.name]),
  }));
  const risks = contributions.filter((c) => c.contribution > rr.min_abs_contribution)
    .sort((a, b) => b.contribution - a.contribution).slice(0, rr.top_risk);
  const strengths = contributions.filter((c) => c.contribution < -rr.min_abs_contribution)
    .sort((a, b) => a.contribution - b.contribution).slice(0, rr.top_strength);

  return { pd, lo, hi, recommendation, lowConfidence, confidenceReasons, risks, strengths, contributions };
}

export const reasonText = (r) => `${r.text} (${r.display}: ${r.value})`;

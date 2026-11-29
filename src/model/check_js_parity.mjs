// Parity test: browser scoring (app/js/scoring.js) vs Python (synthetic_scored_test.csv).
// Run: node src/model/check_js_parity.mjs
import { readFileSync } from "node:fs";
import { score, reasonText } from "../../app/js/scoring.js";

const model = JSON.parse(readFileSync(new URL("../../app/model/credit_model.json", import.meta.url)));
const lines = readFileSync(new URL("../../data/synthetic/synthetic_scored_test.csv", import.meta.url), "utf8").trim().split("\n");
// minimal CSV parser (quoted fields)
const parse = (l) => { const o = []; let cur = "", q = false;
  for (const ch of l) { if (ch === '"') q = !q; else if (ch === "," && !q) { o.push(cur); cur = ""; } else cur += ch; }
  o.push(cur); return o; };
const head = parse(lines[0]);
let maxPd = 0, maxCi = 0, decMis = 0, reasonMis = 0, n = 0;
for (const l of lines.slice(1)) {
  const r = Object.fromEntries(parse(l).map((v, i) => [head[i], v]));
  const x = {}; for (const ft of model.features) x[ft.name] = +r[ft.name];
  x.months_observed = +r.months_observed;
  const s = score(model, x);
  maxPd = Math.max(maxPd, Math.abs(s.pd - +r.pd));
  maxCi = Math.max(maxCi, Math.abs(s.lo - +r.pd_lo90), Math.abs(s.hi - +r.pd_hi90));
  if (s.recommendation !== r.model_recommendation) decMis++;
  const js = s.risks.map(reasonText).join(" | ") + "||" + s.strengths.map(reasonText).join(" | ");
  const py = (r.reasons_risk || "") + "||" + (r.reasons_strength || "");
  if (js !== py) { reasonMis++; if (reasonMis <= 3) console.log("reason diff", r.sme_id, "\n JS:", js, "\n PY:", py); }
  n++;
}
console.log(`n=${n} max|PD diff|=${maxPd.toExponential(2)} max|interval diff|=${maxCi.toExponential(2)} decision mismatches=${decMis} reason mismatches=${reasonMis}`);
if (maxPd > 1e-4 || maxCi > 1e-3 || decMis || reasonMis) process.exit(1);

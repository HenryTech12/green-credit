// Hand-drawn SVG charts. Every mark carries a <title> tooltip; every chart has a text alternative.
import { fmtNGN, fmtPct } from "./ui.js";

const NS = "http://www.w3.org/2000/svg";
const s = (tag, attrs = {}, ...kids) => {
  const n = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  kids.forEach((c) => n.append(c));
  return n;
};
const title = (t) => { const n = document.createElementNS(NS, "title"); n.textContent = t; return n; };

/** 12 monthly inflow bars (oldest left). */
export function inflowBars(values, { height = 140 } = {}) {
  const w = 480, h = height, padL = 46, padB = 22, padT = 8;
  const max = Math.max(1, ...values);
  const nice = niceMax(max);
  const bw = (w - padL - 4) / values.length;
  const svg = s("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", role: "img",
    "aria-label": `Monthly mobile money inflows over 12 months, from ${fmtNGN(Math.min(...values))} to ${fmtNGN(max)}.` });
  for (const f of [0, 0.5, 1]) {
    const y = padT + (h - padT - padB) * (1 - f);
    svg.append(s("line", { x1: padL, x2: w, y1: y, y2: y, class: f === 0 ? "axis" : "gridline" }));
    svg.append(s("text", { x: padL - 6, y: y + 4, "text-anchor": "end" }, document.createTextNode(short(nice * f))));
  }
  values.forEach((v, i) => {
    const bh = (h - padT - padB) * (v / nice);
    const x = padL + i * bw + 2;
    const r = s("rect", { x, y: h - padB - bh, width: Math.max(2, bw - 4), height: Math.max(0, bh), rx: 3, class: "bar-in" },
      title(`Month ${i + 1} of 12: ${fmtNGN(v)}${v === 0 ? " (no inflows)" : ""}`));
    svg.append(r);
    if (i === 0 || i === values.length - 1)
      svg.append(s("text", { x: i === 0 ? x : x + bw - 4, y: h - 6, "text-anchor": i === 0 ? "start" : "end" },
        document.createTextNode(i === 0 ? "12 mo ago" : "last month")));
  });
  return svg;
}

/** PD with its 90% range against the cut-off. */
export function pdRange(pd, lo, hi, threshold) {
  const w = 480, h = 64, padL = 8, padR = 8;
  const max = Math.max(0.4, hi * 1.15, threshold * 1.4);
  const x = (v) => padL + (w - padL - padR) * (v / max);
  const svg = s("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", role: "img",
    "aria-label": `Default probability ${fmtPct(pd)}, 90% range ${fmtPct(lo)} to ${fmtPct(hi)}, cut-off ${fmtPct(threshold)}.` });
  svg.append(s("line", { x1: padL, x2: w - padR, y1: 30, y2: 30, class: "axis" }));
  svg.append(s("rect", { x: x(lo), y: 22, width: Math.max(2, x(hi) - x(lo)), height: 16, rx: 8, fill: "var(--series-1)", opacity: 0.25 },
    title(`90% range: ${fmtPct(lo)} – ${fmtPct(hi)}`)));
  svg.append(s("line", { x1: x(threshold), x2: x(threshold), y1: 12, y2: 48, stroke: "var(--series-2)", "stroke-width": 2 },
    title(`Cut-off (break-even): ${fmtPct(threshold)}`)));
  svg.append(s("text", { x: x(threshold) + 4, y: 12 }, document.createTextNode(`cut-off ${fmtPct(threshold)}`)));
  svg.append(s("circle", { cx: x(pd), cy: 30, r: 7, fill: "var(--series-1)", stroke: "var(--surface)", "stroke-width": 2 },
    title(`Default probability: ${fmtPct(pd)}`)));
  for (const v of [0, 0.1, 0.2, 0.3].filter((t) => t <= max))
    svg.append(s("text", { x: x(v), y: 60, "text-anchor": v === 0 ? "start" : "middle" }, document.createTextNode(`${v * 100}%`)));
  return svg;
}

/** Low–base–high range bar for an impact metric. */
export function rangeBar(r, max, label) {
  const w = 300, h = 22;
  const x = (v) => 4 + (w - 8) * (max > 0 ? v / max : 0);
  const svg = s("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", height: h, role: "img",
    "aria-label": `${label}: low ${r.low.toFixed(1)}, base ${r.base.toFixed(1)}, high ${r.high.toFixed(1)}` });
  svg.append(s("line", { x1: 4, x2: w - 4, y1: 11, y2: 11, class: "gridline" }));
  if (!r.single) svg.append(s("rect", { x: x(r.low), y: 6, width: Math.max(3, x(r.high) - x(r.low)), height: 10, rx: 5,
    fill: "var(--series-1)", opacity: 0.3 }, title(`Range: ${r.low.toFixed(1)} – ${r.high.toFixed(1)}`)));
  svg.append(s("circle", { cx: x(r.base), cy: 11, r: 6, fill: "var(--series-1)", stroke: "var(--surface)", "stroke-width": 2 },
    title(`Base: ${r.base.toFixed(1)}`)));
  return svg;
}

function niceMax(v) {
  const p = 10 ** Math.floor(Math.log10(v));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((m) => m >= v);
}
function short(v) {
  if (v >= 1e6) return `${(v / 1e6).toFixed(v % 1e6 ? 1 : 0)}m`;
  if (v >= 1e3) return `${Math.round(v / 1e3)}k`;
  return `${Math.round(v)}`;
}

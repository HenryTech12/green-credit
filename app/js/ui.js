// Small DOM and formatting helpers.

export function el(tag, attrs = {}, ...children) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") n.className = v;
    else if (k === "html") n.innerHTML = v;
    else if (k.startsWith("on") && typeof v === "function") n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    n.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return n;
}

export const fmtNGN = (v) => v == null ? "–" : `NGN ${Math.round(v).toLocaleString("en-US")}`;
export const fmtUSD = (v) => v == null ? "–" : `USD ${Math.round(v).toLocaleString("en-US")}`;
export const fmtPct = (v, d = 1) => v == null ? "–" : `${(100 * v).toFixed(d)}%`;
export const fmtNum = (v, d = 0) => v == null ? "–" : Number(v).toLocaleString("en-US", { maximumFractionDigits: d, minimumFractionDigits: d });
export function fmtCompactNGN(v) {
  if (v == null) return "–";
  const a = Math.abs(v);
  if (a >= 1e9) return `NGN ${(v / 1e9).toFixed(2)}bn`;
  if (a >= 1e6) return `NGN ${(v / 1e6).toFixed(1)}m`;
  if (a >= 1e3) return `NGN ${(v / 1e3).toFixed(0)}k`;
  return `NGN ${Math.round(v)}`;
}

export const SECTOR = { retail_trade: "Retail trade", agri_processing: "Agri-processing", food_vending: "Food vending", services: "Services" };
export const REC = {
  approve: { label: "Approve", icon: "✓" },
  decline: { label: "Decline", icon: "✕" },
  manual_review: { label: "Manual review", icon: "!" },
};

export function recBadge(rec, prefix = "Model: ") {
  const r = REC[rec] || { label: rec, icon: "•" };
  return el("span", { class: `badge ${rec}` }, el("span", { "aria-hidden": "true" }, r.icon), `${prefix}${r.label}`);
}

let toastTimer;
export function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 3500);
}

export function download(filename, text, type = "text/csv") {
  const a = el("a", { href: URL.createObjectURL(new Blob([text], { type })), download: filename });
  document.body.append(a); a.click(); a.remove();
}

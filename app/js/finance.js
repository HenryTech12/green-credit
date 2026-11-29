// Loan terms, affordability and impact scaling. All inputs come from app/data/config.json
// and app/data/assets.json (built from data/assumptions/impact_parameters.csv).

export function annuity(principal, annualRate, months) {
  const r = annualRate / 12;
  return r === 0 ? principal / months : (principal * r) / (1 - (1 + r) ** -months);
}

/** Capex (USD) for an asset: catalogue base value, or the applicant's quote for measured assets. */
export function capexUsd(asset, quoteUsd) {
  return asset.capex_usd.base ?? (quoteUsd > 0 ? quoteUsd : null);
}

export function loanFor(asset, cfg, { units = 1, quoteUsd = null } = {}) {
  const unit = capexUsd(asset, quoteUsd);
  if (unit == null) return null;
  const fx = cfg.fx_ngn_per_usd.value;
  const capex = unit * units;
  const down = capex * cfg.down_payment_share.value;
  const principalUsd = capex - down;
  const principalNgn = principalUsd * fx;
  const months = asset.long_term ? cfg.long_term_months.value : cfg.term_months.value;   // decision D6
  const payment = annuity(principalNgn, cfg.interest_rate.value, months);
  const termSource = asset.long_term ? cfg.long_term_months.source : cfg.term_months.source;
  return { units, capexUsd: capex, downUsd: down, principalUsd, principalNgn, months, termSource,
           rate: cfg.interest_rate.value, paymentNgn: payment, totalRepayNgn: payment * months };
}

/** Scale one asset's annual metrics by number of units. null stays null (not quantified). */
export function impactFor(asset, units = 1) {
  const keys = ["annual_benefit_usd", "food_loss_avoided_t", "co2_avoided_t", "diesel_avoided_l"];
  const out = {};
  for (const k of keys) {
    const m = asset[k];
    const s = (v) => (v == null ? null : v * units);
    out[k] = { ...m, low: s(m.low), base: s(m.base), high: s(m.high) };
  }
  return out;
}

/** Affordability: repayment against today's inflow and against the asset's own expected income. */
export function affordability(features, loan, asset, cfg) {
  if (!loan) return null;
  const avgInflow = Math.expm1(features.log_avg_inflow);
  const ben = asset.annual_benefit_usd.base;
  const benefitMonthlyNgn = ben == null ? null : (ben * loan.units * cfg.fx_ngn_per_usd.value) / 12;
  return {
    avgInflowNgn: avgInflow,
    shareOfInflow: loan.paymentNgn / avgInflow,
    benefitMonthlyNgn,
    coverage: benefitMonthlyNgn == null ? null : benefitMonthlyNgn / loan.paymentNgn,
  };
}

/** Value range of a metric: [low, base, high] with missing ends falling back to base. */
export function rangeOf(m) {
  if (m.base == null && m.low == null && m.high == null) return null;
  const b = m.base ?? (m.low + m.high) / 2;
  return { low: m.low ?? b, base: b, high: m.high ?? b, single: m.low == null && m.high == null };
}

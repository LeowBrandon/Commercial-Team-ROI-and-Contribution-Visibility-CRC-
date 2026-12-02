/**
 * Bespoke, high-precision zero-dependency SVG charting components for executive financial analytics.
 */
import { esc, fmtPct, fmtRMCompact } from '../utils/format.js';

const PALETTE = ['#0d7a6e', '#1e3a5f', '#d97706', '#2563eb', '#64748b', '#059669', '#b91c1c'];

/**
 * 1. Precision Radial ROI Gauge (Interface 3: Contribution ROI View)
 */
export function renderROIGauge(roiValue) {
  const roi = Number(roiValue || 0);
  const clamped = Math.max(0, Math.min(350, roi));
  const pct = clamped / 350;
  const r = 64;
  const cx = 84;
  const cy = 84;
  const circ = 2 * Math.PI * r;
  const dash = circ * pct;

  let stroke = '#dc2626';
  let tier = 'At Risk (<50%)';
  if (roi >= 200) {
    stroke = '#059669';
    tier = 'Excellent (>200%)';
  } else if (roi >= 100) {
    stroke = '#0d9488';
    tier = 'Good (100–200%)';
  } else if (roi >= 50) {
    stroke = '#d97706';
    tier = 'Monitor (50–100%)';
  }

  return `
    <div style="display:flex;flex-direction:column;align-items:center;">
      <svg viewBox="0 0 168 168" width="168" height="168" role="img" aria-label="Contribution ROI ${roi.toFixed(1)}%">
        <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="#e2e8f0" stroke-width="12" />
        <circle
          cx="${cx}" cy="${cy}" r="${r}"
          fill="none"
          stroke="${stroke}"
          stroke-width="12"
          stroke-linecap="round"
          stroke-dasharray="${dash.toFixed(1)} ${circ.toFixed(1)}"
          transform="rotate(-90 ${cx} ${cy})"
        />
        <text x="${cx}" y="${cy - 4}" text-anchor="middle" font-family="var(--font-mono)" font-size="24" font-weight="700" fill="#0f172a">
          ${roi.toFixed(1)}%
        </text>
        <text x="${cx}" y="${cy + 16}" text-anchor="middle" font-family="var(--font-sans)" font-size="11" font-weight="600" fill="#64748b">
          CONTRIBUTION ROI
        </text>
      </svg>
      <div style="margin-top:4px;font-size:12px;font-weight:700;color:${stroke};">${esc(tier)}</div>
    </div>
  `;
}

/**
 * 2. Quarterly Commercial ROI & Net Contribution Dual-Axis Combo Chart (Q1–Q4)
 */
export function renderQuarterlyTrendChart(trends = []) {
  if (!trends.length) {
    return `<div class="loading-state">No historical periods available.</div>`;
  }

  const W = 540;
  const H = 225;
  const padL = 56;
  const padR = 46;
  const padT = 24;
  const padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const maxNet = Math.max(100000, ...trends.map((t) => Math.max(0, Number(t.net_contribution || 0)))) * 1.18;
  const minRoi = Math.min(0, ...trends.map((t) => Number(t.roi || 0)));
  const maxRoi = Math.max(100, ...trends.map((t) => Number(t.roi || 0))) * 1.15;
  const roiSpan = Math.max(1, maxRoi - minRoi);

  const stepX = plotW / Math.max(1, trends.length);
  const barW = Math.min(48, stepX * 0.42);

  // Horizontal gridlines
  let gridSvg = '';
  for (let i = 0; i <= 4; i++) {
    const frac = i / 4;
    const y = padT + plotH * (1 - frac);
    const val = maxNet * frac;
    const rVal = minRoi + roiSpan * frac;
    gridSvg += `
      <line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - padR}" y2="${y.toFixed(1)}" stroke="#e2e8f0" stroke-dasharray="${i === 0 ? '' : '3 3'}" />
      <text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="10.5" font-family="var(--font-mono)" fill="#64748b">${esc(fmtRMCompact(val).replace('RM ', ''))}</text>
      <text x="${W - padR + 8}" y="${(y + 4).toFixed(1)}" text-anchor="start" font-size="10.5" font-family="var(--font-mono)" fill="#0d7a6e">${rVal.toFixed(0)}%</text>
    `;
  }

  let barsSvg = '';
  const linePts = [];
  let dotsSvg = '';

  trends.forEach((t, idx) => {
    const cx = padL + stepX * idx + stepX / 2;
    const net = Math.max(0, Number(t.net_contribution || 0));
    const barH = (net / maxNet) * plotH;
    const bx = cx - barW / 2;
    const by = padT + plotH - barH;
    const roi = Number(t.roi || 0);
    const ly = padT + plotH - ((roi - minRoi) / roiSpan) * plotH;
    linePts.push(`${cx.toFixed(1)},${ly.toFixed(1)}`);

    barsSvg += `
      <g>
        <title>${esc(t.period)} — Net Contribution: ${esc(fmtRMCompact(t.net_contribution))} | Overall ROI: ${roi.toFixed(1)}% | NGP%: ${Number(t.ngp_pct || 0).toFixed(1)}%</title>
        <rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${barW.toFixed(1)}" height="${Math.max(2, barH).toFixed(1)}" rx="5" fill="#cbd5e1" opacity="0.72" />
        <text x="${cx.toFixed(1)}" y="${H - 12}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#334155">${esc(t.period)}</text>
      </g>
    `;

    dotsSvg += `
      <g>
        <title>${esc(t.period)} — Commercial ROI: ${roi.toFixed(1)}% | Net: ${esc(fmtRMCompact(t.net_contribution))}</title>
        <circle cx="${cx.toFixed(1)}" cy="${ly.toFixed(1)}" r="5" fill="#ffffff" stroke="#0d7a6e" stroke-width="2.5" />
        <text x="${cx.toFixed(1)}" y="${(ly - 10).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="700" font-family="var(--font-mono)" fill="#0d7a6e">${roi.toFixed(0)}%</text>
      </g>
    `;
  });

  const polyline = `<polyline fill="none" stroke="#0d7a6e" stroke-width="2.5" stroke-linejoin="round" points="${linePts.join(' ')}" />`;

  return `
    <div class="chart-container">
      <svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block;max-height:245px;">
        ${gridSvg}
        ${barsSvg}
        ${polyline}
        ${dotsSvg}
      </svg>
      <div class="chart-legend">
        <span><i class="legend-dot" style="background:#cbd5e1;"></i>Net Contribution (RM, left axis)</span>
        <span><i class="legend-dot" style="background:#0d7a6e;"></i>Commercial Team ROI (%, right axis)</span>
      </div>
    </div>
  `;
}

/**
 * 3. Employee Individual Quarterly Trajectory Spark-Combo (Interface 3)
 */
export function renderEmployeeTrajectoryChart(history = []) {
  return renderQuarterlyTrendChart(
    history.map((h) => ({
      period: h.period,
      net_contribution: h.net_contribution,
      roi: h.contribution_roi,
      ngp_pct: h.ngp_percentage,
    }))
  );
}

/**
 * 4. Department NGP vs Total Cost Grouped Horizontal Comparison
 */
export function renderDepartmentComparisonChart(departments = []) {
  if (!departments.length) return `<div class="loading-state">No department data.</div>`;
  const maxVal = Math.max(100000, ...departments.map((d) => Math.max(Number(d.ngp || 0), Number(d.total_cost || 0))));

  return `
    <div style="display:flex;flex-direction:column;gap:14px;">
      ${departments
        .map((d) => {
          const ngpW = Math.min(100, (Number(d.ngp || 0) / maxVal) * 100);
          const costW = Math.min(100, (Number(d.total_cost || 0) / maxVal) * 100);
          const roi = Number(d.roi || 0);
          const roiBadgeCls = roi >= 150 ? 'badge-green' : roi >= 80 ? 'badge-amber' : 'badge-red';
          return `
            <div>
              <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:5px;gap:8px;">
                <div>
                  <strong style="font-size:13px;color:var(--ink-primary);">${esc(d.department)}</strong>
                  <span style="font-size:11.5px;color:var(--ink-muted);margin-left:6px;">${d.headcount} staff · NGP ${Number(d.ngp_pct || 0).toFixed(1)}%</span>
                </div>
                <div style="display:flex;align-items:center;gap:8px;">
                  <span class="mono" style="font-size:12px;color:var(--ink-secondary);">Net ${esc(fmtRMCompact(d.net_contribution))}</span>
                  <span class="badge ${roiBadgeCls} mono">${fmtPct(roi)}</span>
                </div>
              </div>
              <div style="display:flex;flex-direction:column;gap:4px;">
                <div style="display:flex;align-items:center;gap:8px;">
                  <span style="width:36px;font-size:11px;color:var(--ink-muted);">NGP</span>
                  <div class="bar-track" style="flex:1;height:7px;">
                    <div class="bar-fill teal" style="width:${ngpW.toFixed(1)}%"></div>
                  </div>
                  <span class="mono" style="width:74px;text-align:right;font-size:11.5px;color:var(--ink-primary);">${esc(fmtRMCompact(d.ngp))}</span>
                </div>
                <div style="display:flex;align-items:center;gap:8px;">
                  <span style="width:36px;font-size:11px;color:var(--ink-muted);">Cost</span>
                  <div class="bar-track" style="flex:1;height:7px;">
                    <div class="bar-fill slate" style="width:${costW.toFixed(1)}%"></div>
                  </div>
                  <span class="mono" style="width:74px;text-align:right;font-size:11.5px;color:var(--ink-muted);">${esc(fmtRMCompact(d.total_cost))}</span>
                </div>
              </div>
            </div>
          `;
        })
        .join('')}
    </div>
  `;
}

/**
 * 5. Multi-Segment Proportional Bar (Cost Breakdown & 100% Attribution Split Meter)
 */
export function renderStackedBreakdown(items = [], { valueKey = 'amount', labelKey = 'label', isPct = false } = {}) {
  const total = items.reduce((acc, it) => acc + Math.max(0, Number(it[valueKey] || 0)), 0);
  if (total <= 0) return `<div class="field-hint">No data to chart.</div>`;

  const segs = items
    .map((it, idx) => {
      const val = Math.max(0, Number(it[valueKey] || 0));
      const pct = (val / total) * 100;
      if (pct <= 0) return '';
      return `<div class="stacked-seg" style="width:${pct.toFixed(2)}%;background:${PALETTE[idx % PALETTE.length]};" title="${esc(it[labelKey])}: ${isPct ? fmtPct(val) : fmtRMCompact(val)} (${pct.toFixed(1)}%)"></div>`;
    })
    .join('');

  const legend = items
    .map((it, idx) => {
      const val = Number(it[valueKey] || 0);
      const pct = total > 0 ? (val / total) * 100 : 0;
      return `
        <span style="display:inline-flex;align-items:center;gap:4px;">
          <i class="legend-dot" style="background:${PALETTE[idx % PALETTE.length]};margin-right:2px;"></i>
          <span>${esc(it[labelKey])}</span>
          <strong class="mono" style="color:var(--ink-primary);">${isPct ? fmtPct(val) : fmtRMCompact(val)}</strong>
          ${isPct ? '' : `<span style="color:var(--ink-muted);">(${pct.toFixed(0)}%)</span>`}
        </span>
      `;
    })
    .join('');

  return `
    <div>
      <div class="stacked-meter">${segs}</div>
      <div class="chart-legend" style="margin-top:10px;gap:10px 14px;">${legend}</div>
    </div>
  `;
}

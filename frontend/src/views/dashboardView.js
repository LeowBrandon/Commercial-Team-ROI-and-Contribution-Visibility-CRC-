/**
 * Interface 1 — Today's Commercial Health + Component 5 Shared Performance View
 * + Live Business Value & ROI Uplift Simulator (Sections 10–11).
 */
import { api } from '../utils/api.js';
import { esc, fmtPct, fmtRM, fmtRMCompact, roiColorClass } from '../utils/format.js';
import { renderDepartmentComparisonChart, renderQuarterlyTrendChart } from '../components/charts.js';
import { showToast } from '../components/modal.js';

export async function renderDashboardView(container, ctx) {
  container.innerHTML = `<div class="loading-state"><div class="spinner"></div>Loading Commercial Health for ${esc(ctx.period)}…</div>`;

  const [data, simData] = await Promise.all([
    api.dashboard.get({ period: ctx.period, basis: ctx.basis, department: ctx.departmentFilter || undefined }),
    api.dashboard.simulate({
      period: ctx.period,
      low_roi_target_pct: 120,
      low_ngp_margin_uplift_pp: 4,
      cost_optimization_pct: 10,
      collection_uplift_pp: 5,
      conservative_capture_pct: 35,
    }),
  ]);

  ctx.syncMeta({
    availablePeriods: data.available_periods,
    allDepartments: data.all_departments,
    atRiskCount: data.at_risk_count,
    pendingAI: data.pending_ai_validations,
  });

  const total = Math.max(1, data.total_active);
  const redPct = (data.risk_distribution.RED / total) * 100;
  const amberPct = (data.risk_distribution.AMBER / total) * 100;
  const greenPct = (data.risk_distribution.GREEN / total) * 100;
  const basisLabel = ctx.basis === 'cash_adjusted' ? 'Cash-Adjusted NGP Basis (NGP × Collection% − Cost)' : 'NGP Basis (NGP − Total Employee Cost)';

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Today's Commercial Health</h1>
        <p class="page-subtitle">Unified Finance, HR &amp; Commercial Operations view · <strong>${esc(data.period)}</strong> · ${esc(basisLabel)}</p>
      </div>
      <div class="page-actions">
        <select id="dash-dept-filter" class="select-pill" aria-label="Filter by department">
          <option value="">All Commercial Functions (${data.all_departments.length})</option>
          ${data.all_departments
            .map((d) => `<option value="${esc(d)}" ${ctx.departmentFilter === d ? 'selected' : ''}>${esc(d)}</option>`)
            .join('')}
        </select>
        <a href="#/interventions" class="btn btn-primary">Open Interventions (${data.at_risk_count})</a>
      </div>
    </div>

    ${
      data.critical_count > 0
        ? `
        <div class="callout callout-red" style="margin-bottom:18px;">
          <div>
            <strong>${data.critical_count} Critical (RED) &amp; ${data.risk_distribution.AMBER} Monitor (AMBER) Commercial Employees Require Attention</strong>
            <div style="font-size:12.5px;margin-top:2px;">
              ${data.open_interventions_count} active intervention plan(s) tracked · ${data.pending_ai_validations} AI capture item(s) awaiting Commercial Operations validation.
            </div>
          </div>
          <div style="display:flex;gap:8px;flex-shrink:0;">
            <a href="#/exceptions" class="btn btn-danger btn-sm">Triage Exceptions</a>
            <a href="#/interventions" class="btn btn-danger-solid btn-sm">Take Action</a>
          </div>
        </div>
      `
        : ''
    }

    <!-- Executive KPI Strip -->
    <div class="kpi-grid">
      <div class="kpi-card">
        <span class="kpi-label">Commercial Team ROI</span>
        <span class="kpi-value ${roiColorClass(data.overall_roi)}">${fmtPct(data.overall_roi)}</span>
        <span class="kpi-meta">Primary Quarterly KPI (Sec 16)</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Net Contribution</span>
        <span class="kpi-value positive">${esc(fmtRMCompact(data.total_net_contribution))}</span>
        <span class="kpi-meta">Cost: <span class="mono">${esc(fmtRMCompact(data.total_cost))}</span></span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Revenue &amp; NGP Quality</span>
        <span class="kpi-value">${esc(fmtRMCompact(data.total_revenue))}</span>
        <span class="kpi-meta">NGP <span class="mono">${esc(fmtRMCompact(data.total_ngp))}</span> (${fmtPct(data.weighted_ngp_pct)})</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Collection Efficiency</span>
        <span class="kpi-value accent">${fmtPct(data.weighted_collection_pct)}</span>
        <span class="kpi-meta">Collected: <span class="mono">${esc(fmtRMCompact(data.total_collected_revenue))}</span></span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Active / At-Risk Staff</span>
        <span class="kpi-value ${data.at_risk_count > 0 ? 'danger' : 'positive'}">${data.total_active} <span style="font-size:15px;font-weight:600;color:var(--ink-muted);">/ ${data.at_risk_count} at risk</span></span>
        <span class="kpi-meta">${data.risk_distribution.RED} RED · ${data.risk_distribution.AMBER} AMBER · ${data.risk_distribution.GREEN} GREEN</span>
      </div>
    </div>

    <!-- Exact ROI Performance Tiers & Risk Distribution -->
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">ROI Performance Tiers</h2>
            <p class="card-subtitle">Live server-computed distribution across all ${data.total_active} active employees</p>
          </div>
          <span class="badge badge-slate mono">100% Live Data</span>
        </div>
        ${data.roi_tiers
          .map((t) => {
            const pct = (t.count / total) * 100;
            return `
              <div class="bar-row">
                <div class="bar-row-head">
                  <span style="font-weight:600;">${esc(t.label)}</span>
                  <span class="mono" style="font-weight:700;">${t.count} <span style="color:var(--ink-muted);font-weight:500;">(${pct.toFixed(0)}%)</span></span>
                </div>
                <div class="bar-track">
                  <div class="bar-fill ${esc(t.color)}" style="width:${pct.toFixed(1)}%"></div>
                </div>
              </div>
            `;
          })
          .join('')}
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Risk Distribution</h2>
            <p class="card-subtitle">Rule-based governance flags across ROI, NGP, Cost &amp; Collection discipline</p>
          </div>
          <a href="#/employees" class="btn btn-secondary btn-sm">View Register →</a>
        </div>
        <div class="bar-row">
          <div class="bar-row-head">
            <span style="font-weight:600;color:var(--status-red);">RED — Critical Intervention Required</span>
            <span class="mono" style="font-weight:700;">${data.risk_distribution.RED} (${redPct.toFixed(0)}%)</span>
          </div>
          <div class="bar-track"><div class="bar-fill crimson" style="width:${redPct.toFixed(1)}%"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-row-head">
            <span style="font-weight:600;color:var(--status-amber);">AMBER — Monitor &amp; Targeted Coaching</span>
            <span class="mono" style="font-weight:700;">${data.risk_distribution.AMBER} (${amberPct.toFixed(0)}%)</span>
          </div>
          <div class="bar-track"><div class="bar-fill amber" style="width:${amberPct.toFixed(1)}%"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-row-head">
            <span style="font-weight:600;color:var(--status-green);">GREEN — On Track</span>
            <span class="mono" style="font-weight:700;">${data.risk_distribution.GREEN} (${greenPct.toFixed(0)}%)</span>
          </div>
          <div class="bar-track"><div class="bar-fill emerald" style="width:${greenPct.toFixed(1)}%"></div></div>
        </div>
        <div style="margin-top:16px;padding-top:12px;border-top:1px solid var(--border-subtle);display:flex;justify-content:space-between;font-size:12px;color:var(--ink-muted);">
          <span>Thresholds: RED &lt; 50% ROI · AMBER 50–80% or 2+ risks · GREEN ≥ 80%</span>
        </div>
      </div>
    </div>

    <!-- Quarterly Trend & Department Comparison -->
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Quarterly Commercial Trajectory (Q1–Q4 2026)</h2>
            <p class="card-subtitle">Company-level Net Contribution vs Commercial Team ROI over time</p>
          </div>
        </div>
        ${renderQuarterlyTrendChart(data.quarterly_trends)}
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Department Contribution &amp; Cost Efficiency</h2>
            <p class="card-subtitle">NGP generated vs full employee cost by commercial function</p>
          </div>
        </div>
        ${renderDepartmentComparisonChart(data.departments)}
      </div>
    </div>

    <!-- Compensation Structure + Product Line / Segment Mix (Component 5 Company View) -->
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Compensation Structure ROI Effectiveness</h2>
            <p class="card-subtitle">Standardized ROI comparison across Commission, Bonus, and Fixed models (Sec 4.2)</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Model</th>
                <th class="right">Staff</th>
                <th class="right">NGP%</th>
                <th class="right">Cost</th>
                <th class="right">Net</th>
                <th class="right">ROI</th>
              </tr>
            </thead>
            <tbody>
              ${data.compensation_models
                .map(
                  (c) => `
                  <tr>
                    <td><strong>${esc(c.compensation_type)}</strong></td>
                    <td class="right mono">${c.headcount}</td>
                    <td class="right mono">${fmtPct(c.ngp_pct)}</td>
                    <td class="right mono">${esc(fmtRMCompact(c.total_cost))}</td>
                    <td class="right mono" style="font-weight:600;">${esc(fmtRMCompact(c.net_contribution))}</td>
                    <td class="right mono"><span class="badge ${c.roi >= 150 ? 'badge-green' : c.roi >= 80 ? 'badge-amber' : 'badge-red'}">${fmtPct(c.roi)}</span></td>
                  </tr>
                `
                )
                .join('')}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Product Line &amp; Client Segment Profitability</h2>
            <p class="card-subtitle">Confirmed deals attributed in ${esc(data.period)} (Component 5 Company View)</p>
          </div>
          <a href="#/attributions" class="btn btn-secondary btn-sm">Attribution Workbench →</a>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Product Line</th>
                <th class="right">Deals</th>
                <th class="right">Revenue</th>
                <th class="right">NGP</th>
                <th class="right">NGP%</th>
              </tr>
            </thead>
            <tbody>
              ${
                data.product_lines.length
                  ? data.product_lines
                      .map(
                        (p) => `
                        <tr>
                          <td><strong>${esc(p.product_line)}</strong></td>
                          <td class="right mono">${p.deals}</td>
                          <td class="right mono">${esc(fmtRMCompact(p.revenue))}</td>
                          <td class="right mono" style="font-weight:600;color:var(--status-green);">${esc(fmtRMCompact(p.ngp))}</td>
                          <td class="right mono">${fmtPct(p.ngp_pct)}</td>
                        </tr>
                      `
                      )
                      .join('')
                  : `<tr><td colspan="5" style="text-align:center;color:var(--ink-muted);">No confirmed deals logged for ${esc(data.period)}</td></tr>`
              }
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Interactive Business Value & ROI Uplift Simulator (Sections 10–11) -->
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Business Value &amp; ROI Uplift Simulator (Proposal Sections 10–11)</h2>
          <p class="card-subtitle">Model quantified RM impact of closing underperformance, NGP erosion, cost leaks, and collection lag on live ${esc(data.period)} figures</p>
        </div>
        <span class="badge badge-blue">Interactive Decision Model</span>
      </div>
      <div class="grid-asym" style="margin-bottom:0;">
        <div>
          <div class="slider-row">
            <div class="slider-head">
              <span>Lift Low-ROI (&lt;80%) Staff Target ROI</span>
              <strong class="mono" id="sim-lbl-roi">120%</strong>
            </div>
            <input type="range" class="slider-input" id="sim-roi" min="80" max="200" step="10" value="120" />
          </div>
          <div class="slider-row">
            <div class="slider-head">
              <span>Low-NGP (&lt;20%) Product Mix Margin Expansion</span>
              <strong class="mono" id="sim-lbl-ngp">+4.0 pp</strong>
            </div>
            <input type="range" class="slider-input" id="sim-ngp" min="0" max="12" step="1" value="4" />
          </div>
          <div class="slider-row">
            <div class="slider-head">
              <span>Low-ROI Variable Pay &amp; Hospitality Optimization</span>
              <strong class="mono" id="sim-lbl-cost">10%</strong>
            </div>
            <input type="range" class="slider-input" id="sim-cost" min="0" max="30" step="2" value="10" />
          </div>
          <div class="slider-row">
            <div class="slider-head">
              <span>Collection Rate Acceleration</span>
              <strong class="mono" id="sim-lbl-coll">+5.0 pp</strong>
            </div>
            <input type="range" class="slider-input" id="sim-coll" min="0" max="15" step="1" value="5" />
          </div>
          <div class="slider-row" style="margin-bottom:0;">
            <div class="slider-head">
              <span>Conservative Realization Factor (Pilot Discount)</span>
              <strong class="mono" id="sim-lbl-cap">35%</strong>
            </div>
            <input type="range" class="slider-input" id="sim-cap" min="15" max="100" step="5" value="35" />
          </div>
        </div>
        <div id="sim-output-panel">${renderSimulatorOutput(simData)}</div>
      </div>
    </div>
  `;

  // Bind department filter
  document.getElementById('dash-dept-filter')?.addEventListener('change', (e) => {
    ctx.setDepartmentFilter(e.target.value);
  });

  // Bind simulator sliders with clean debouncing
  let simTimer = null;
  const triggerSim = () => {
    const lowRoi = Number(document.getElementById('sim-roi').value);
    const ngpPp = Number(document.getElementById('sim-ngp').value);
    const costPct = Number(document.getElementById('sim-cost').value);
    const collPp = Number(document.getElementById('sim-coll').value);
    const capPct = Number(document.getElementById('sim-cap').value);

    document.getElementById('sim-lbl-roi').textContent = `${lowRoi}%`;
    document.getElementById('sim-lbl-ngp').textContent = `+${ngpPp.toFixed(1)} pp`;
    document.getElementById('sim-lbl-cost').textContent = `${costPct}%`;
    document.getElementById('sim-lbl-coll').textContent = `+${collPp.toFixed(1)} pp`;
    document.getElementById('sim-lbl-cap').textContent = `${capPct}%`;

    clearTimeout(simTimer);
    simTimer = setTimeout(async () => {
      try {
        const res = await api.dashboard.simulate({
          period: ctx.period,
          low_roi_target_pct: lowRoi,
          low_ngp_margin_uplift_pp: ngpPp,
          cost_optimization_pct: costPct,
          collection_uplift_pp: collPp,
          conservative_capture_pct: capPct,
        });
        const out = document.getElementById('sim-output-panel');
        if (out) out.innerHTML = renderSimulatorOutput(res);
      } catch (err) {
        showToast(err.message, 'error');
      }
    }, 120);
  };

  ['sim-roi', 'sim-ngp', 'sim-cost', 'sim-coll', 'sim-cap'].forEach((id) => {
    document.getElementById(id)?.addEventListener('input', triggerSim);
  });
}

function renderSimulatorOutput(sim) {
  return `
    <div style="background:var(--bg-subtle);border:1px solid var(--border-subtle);border-radius:12px;padding:16px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:12px;">
        <div>
          <div style="font-size:11.5px;font-weight:700;text-transform:uppercase;color:var(--ink-muted);">Conservative Expected Value (${sim.conservative_capture_pct}% Capture)</div>
          <div class="mono" style="font-size:26px;font-weight:800;color:var(--status-green);margin-top:2px;">${esc(fmtRM(sim.conservative_expected_value))}</div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:11.5px;color:var(--ink-muted);">Projected Team ROI</div>
          <div class="mono" style="font-size:18px;font-weight:700;color:var(--accent-primary);">${fmtPct(sim.projected_roi)} <span style="font-size:12px;color:var(--status-green);">(+${Number(sim.roi_delta_pp || 0).toFixed(1)}pp)</span></div>
        </div>
      </div>
      <div class="table-wrap">
      <table class="data-table" style="font-size:12px;">
        <thead>
          <tr>
            <th>Value Driver</th>
            <th class="right">Full Potential</th>
            <th class="right">Conservative</th>
          </tr>
        </thead>
        <tbody>
          ${(sim.breakdown || [])
            .map(
              (b) => `
              <tr>
                <td>${esc(b.driver)}</td>
                <td class="right mono" style="color:var(--ink-muted);">${esc(fmtRMCompact(b.full_potential))}</td>
                <td class="right mono" style="font-weight:700;color:var(--ink-primary);">${esc(fmtRMCompact(b.conservative_value))}</td>
              </tr>
            `
            )
            .join('')}
        </tbody>
      </table>
      </div>
    </div>
  `;
}

/**
 * Interface 5 — Exception Center (Management-by-Exception Triage).
 * Clean Critical / Warning / On-Track grouping with instant drill-down to 360° ROI Analytics.
 */
import { api } from '../utils/api.js';
import { esc, fmtPct, fmtRMCompact } from '../utils/format.js';

export async function renderExceptionView(container, ctx) {
  container.innerHTML = `<div class="loading-state"><div class="spinner"></div>Loading Exception Center…</div>`;

  const data = await api.exceptions.list({ period: ctx.period, basis: ctx.basis });

  function renderSection(title, subtitle, items, tone) {
    const borderColor = tone === 'red' ? 'var(--status-red)' : tone === 'amber' ? 'var(--status-amber)' : 'var(--status-green)';
    const badgeCls = tone === 'red' ? 'badge-red' : tone === 'amber' ? 'badge-amber' : 'badge-green';

    return `
      <div class="card" style="margin-bottom:16px;border-left:4px solid ${borderColor};">
        <div class="card-header" style="margin-bottom:12px;">
          <div>
            <div style="display:flex;align-items:center;gap:8px;">
              <h2 class="card-title">${esc(title)}</h2>
              <span class="badge ${badgeCls} mono">${items.length}</span>
            </div>
            <p class="card-subtitle">${esc(subtitle)}</p>
          </div>
        </div>
        ${
          items.length
            ? `<div class="table-wrap">
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>Employee</th>
                      <th>Department</th>
                      <th class="right">ROI</th>
                      <th class="right">NGP%</th>
                      <th class="right">Coll%</th>
                      <th class="right">Net Contrib</th>
                      <th>Primary Signal / Exception</th>
                      <th class="right">Drill-Down</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${items
                      .map(
                        (item) => `
                        <tr class="clickable" onclick="window.location.hash='#/employees/${esc(item.employee_id)}'">
                          <td><strong>${esc(item.name)}</strong><div style="font-size:11.5px;color:var(--ink-muted);">${esc(item.employee_code)} · ${esc(item.role)}</div></td>
                          <td>${esc(item.department)}</td>
                          <td class="right mono" style="font-weight:800;color:${borderColor};">${fmtPct(item.roi)}</td>
                          <td class="right mono">${fmtPct(item.ngp_percentage)}</td>
                          <td class="right mono">${fmtPct(item.collection_percentage)}</td>
                          <td class="right mono">${esc(fmtRMCompact(item.net_contribution))}</td>
                          <td style="font-size:12.5px;color:var(--ink-secondary);">${esc(item.issue)}</td>
                          <td class="right"><a href="#/employees/${esc(item.employee_id)}" class="btn btn-secondary btn-sm">Analyze →</a></td>
                        </tr>
                      `
                      )
                      .join('')}
                  </tbody>
                </table>
              </div>`
            : `<div style="font-size:13px;color:var(--ink-muted);padding:8px 0;">No employees in this category for ${esc(ctx.period)}.</div>`
        }
      </div>
    `;
  }

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Exception Center</h1>
        <p class="page-subtitle">Management-by-exception view highlighting commercial staff requiring immediate leadership focus · <strong>${esc(ctx.period)}</strong></p>
      </div>
      <div class="page-actions">
        <a href="#/interventions" class="btn btn-primary">Go to Intervention Workbench</a>
      </div>
    </div>

    ${renderSection('Critical Exceptions (RED)', 'ROI below 50% floor or zero/negative net contribution — immediate intervention required', data.critical, 'red')}
    ${renderSection('Monitoring Warnings (AMBER)', 'ROI between 50–80% or multiple margin/cost/collection warning signals', data.warning, 'amber')}
    ${renderSection('On Track (GREEN)', 'All remaining commercial staff performing at or above approved ROI benchmarks', data.on_track, 'green')}
  `;
}

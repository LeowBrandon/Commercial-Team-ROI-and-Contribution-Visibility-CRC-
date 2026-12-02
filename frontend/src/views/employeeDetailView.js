/**
 * Interface 3 — Employee Contribution ROI 360° Analytics View (Component 2).
 * Fixes all prototype flaws: live API detail, transparent formula disclosure, computed 4-axis scores,
 * 7-category cost waterfall, quarterly history, attributed deals, live edit & wired intervention actions.
 */
import { api } from '../utils/api.js';
import { esc, fmtDate, fmtPct, fmtRM, fmtRMCompact, riskBadge, statusBadge } from '../utils/format.js';
import { renderEmployeeTrajectoryChart, renderROIGauge, renderStackedBreakdown } from '../components/charts.js';
import { closeModal, openModal, showToast } from '../components/modal.js';

export async function renderEmployeeDetailView(container, ctx, employeeId) {
  container.innerHTML = `<div class="loading-state"><div class="spinner"></div>Loading 360° Contribution Analytics…</div>`;

  const emp = await api.employees.detail(employeeId, { period: ctx.period, basis: ctx.basis });
  const isCash = ctx.basis === 'cash_adjusted';
  const effectiveGross = isCash ? emp.ngp_amount * (emp.collection_percentage / 100) : emp.ngp_amount;

  container.innerHTML = `
    <div class="page-header">
      <div>
        <div style="margin-bottom:6px;">
          <a href="#/employees" style="font-size:12.5px;font-weight:600;color:var(--accent-primary);">← Back to Employee Register</a>
        </div>
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
          <h1 class="page-title">${esc(emp.name)}</h1>
          ${riskBadge(emp.risk_level)}
          ${statusBadge(emp.status)}
        </div>
        <p class="page-subtitle">
          <span class="mono">${esc(emp.employee_code)}</span> · ${esc(emp.role)} · ${esc(emp.department)} · ${esc(emp.compensation_type)} Model · <strong>${esc(emp.period)}</strong>
        </p>
      </div>
      <div class="page-actions">
        <button class="btn btn-secondary" id="btn-edit-emp">Edit Metrics &amp; Costs</button>
        <button class="btn btn-primary" id="btn-detail-intervene">Record Intervention</button>
      </div>
    </div>

    <!-- Transparent Audit-Ready Formula Disclosure (Section 5.2: Interpretability) -->
    <div class="formula-strip" style="margin-bottom:18px;">
      <div class="formula-step">
        <span>Attributed Revenue</span>
        <strong>${esc(fmtRM(emp.revenue_attributed))}</strong>
      </div>
      <span class="formula-op">×</span>
      <div class="formula-step">
        <span>NGP Margin</span>
        <strong>${fmtPct(emp.ngp_percentage)}</strong>
      </div>
      ${
        isCash
          ? `<span class="formula-op">×</span>
             <div class="formula-step">
               <span>Collection Rate</span>
               <strong>${fmtPct(emp.collection_percentage)}</strong>
             </div>`
          : ''
      }
      <span class="formula-op">=</span>
      <div class="formula-step">
        <span>${isCash ? 'Cash-Adj NGP' : 'NGP Contribution'}</span>
        <strong>${esc(fmtRM(effectiveGross))}</strong>
      </div>
      <span class="formula-op">−</span>
      <div class="formula-step">
        <span>Total Employee Cost</span>
        <strong>${esc(fmtRM(emp.total_cost))}</strong>
      </div>
      <span class="formula-op">=</span>
      <div class="formula-step">
        <span>Net Contribution</span>
        <strong style="color:${emp.net_contribution <= 0 ? 'var(--status-red)' : 'var(--status-green)'};">${esc(fmtRM(emp.net_contribution))}</strong>
      </div>
      <span class="formula-op">÷ Cost =</span>
      <div class="formula-step" style="border-color:var(--accent-primary);background:var(--accent-primary-soft);">
        <span>Contribution ROI</span>
        <strong style="color:var(--accent-primary);">${fmtPct(emp.contribution_roi)}</strong>
      </div>
    </div>

    <!-- Primary 3-Column Analytics Grid -->
    <div class="grid-3">
      <!-- Column 1: ROI Gauge + Role Benchmark -->
      <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
        <div>
          <div class="card-header" style="margin-bottom:8px;">
            <div>
              <h2 class="card-title">Contribution ROI Score</h2>
              <p class="card-subtitle">${isCash ? 'Cash-Adjusted NGP Basis' : 'Standard NGP Basis'}</p>
            </div>
            <span class="badge badge-slate mono">Composite ${emp.composite_score}/100</span>
          </div>
          ${renderROIGauge(emp.contribution_roi)}
        </div>
        <div style="margin-top:16px;padding-top:14px;border-top:1px solid var(--border-subtle);display:grid;grid-template-columns:1fr 1fr;gap:10px;font-size:12.5px;">
          <div>
            <div style="color:var(--ink-muted);">NGP Basis ROI</div>
            <strong class="mono" style="font-size:15px;">${fmtPct(emp.ngp_roi)}</strong>
          </div>
          <div>
            <div style="color:var(--ink-muted);">Cash-Adj ROI</div>
            <strong class="mono" style="font-size:15px;">${fmtPct(emp.cash_adjusted_roi)}</strong>
          </div>
          <div>
            <div style="color:var(--ink-muted);">Dept Avg NGP%</div>
            <strong class="mono">${fmtPct(emp.department_benchmark.avg_ngp_pct)}</strong>
          </div>
          <div>
            <div style="color:var(--ink-muted);">Dept Avg ROI</div>
            <strong class="mono">${fmtPct(emp.department_benchmark.avg_roi)}</strong>
          </div>
        </div>
      </div>

      <!-- Column 2: Computed 4-Axis Score Breakdown -->
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">4-Axis Score Breakdown</h2>
            <p class="card-subtitle">Transparent rule-based component scoring (0–100)</p>
          </div>
        </div>
        ${emp.score_breakdown
          .map((s) => {
            const color = s.score >= 75 ? 'emerald' : s.score >= 50 ? 'amber' : 'crimson';
            return `
              <div class="bar-row" style="margin-bottom:15px;">
                <div class="bar-row-head">
                  <span style="font-weight:700;">${esc(s.label)}</span>
                  <span class="mono" style="font-weight:700;">${Number(s.score).toFixed(0)}/100</span>
                </div>
                <div class="bar-track" style="height:9px;">
                  <div class="bar-fill ${color}" style="width:${Math.min(100, s.score).toFixed(1)}%"></div>
                </div>
                <div style="display:flex;justify-content:space-between;font-size:11.5px;color:var(--ink-muted);margin-top:4px;">
                  <span class="mono">${esc(s.metric_display)} (${esc(s.target_display)})</span>
                </div>
                <div style="font-size:11px;color:var(--ink-muted);margin-top:1px;">${esc(s.formula)}</div>
              </div>
            `;
          })
          .join('')}
      </div>

      <!-- Column 3: Risk Factors + Recommended Interventions + Wired Actions -->
      <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;gap:14px;">
        <div>
          <h2 class="card-title" style="margin-bottom:10px;">Identified Risk Factors</h2>
          ${
            emp.risk_factors.length
              ? `<ul style="margin:0;padding-left:18px;display:flex;flex-direction:column;gap:6px;font-size:13px;color:${emp.risk_level === 'RED' ? 'var(--status-red)' : 'var(--status-amber)'};">
                  ${emp.risk_factors.map((rf) => `<li><strong>${esc(rf)}</strong></li>`).join('')}
                </ul>`
              : `<div class="callout callout-green"><div><strong>No risk factors identified.</strong> All revenue quality, cost, and collection indicators are on track.</div></div>`
          }

          <h2 class="card-title" style="margin:16px 0 8px;">Recommended Interventions</h2>
          <div style="display:flex;flex-direction:column;gap:7px;">
            ${emp.recommended_interventions
              .map(
                (rec) => `
                <div class="callout ${emp.risk_level === 'RED' ? 'callout-red' : emp.risk_level === 'AMBER' ? 'callout-amber' : 'callout-green'}" style="padding:10px 12px;font-size:12.5px;">
                  <span>${esc(rec)}</span>
                </div>
              `
              )
              .join('')}
          </div>
        </div>

        <div style="padding-top:12px;border-top:1px solid var(--border-subtle);">
          <div style="font-size:11.5px;font-weight:700;text-transform:uppercase;color:var(--ink-muted);margin-bottom:8px;">Quick Governance Actions</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <button class="btn btn-primary btn-sm" data-quick-action="ASSIGN_PIP">Assign 60d PIP</button>
            <button class="btn btn-secondary btn-sm" data-quick-action="FOLLOW_UP">Follow Up</button>
            <button class="btn btn-amber btn-sm" data-quick-action="ESCALATE">Escalate</button>
            <button class="btn btn-danger btn-sm" data-quick-action="RELEASE">Release</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 7-Category Cost Breakdown + Quarterly Trajectory -->
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Full 7-Category Employee Cost Breakdown</h2>
            <p class="card-subtitle">Total Cost: <strong class="mono">${esc(fmtRM(emp.total_cost))}</strong> (Dept avg: <span class="mono">${esc(fmtRM(emp.department_benchmark.avg_total_cost))}</span>)</p>
          </div>
        </div>
        ${renderStackedBreakdown(emp.cost_breakdown)}
        <table class="data-table" style="margin-top:14px;">
          <thead>
            <tr><th>Cost Category</th><th>Source System</th><th class="right">Amount</th><th class="right">Share</th></tr>
          </thead>
          <tbody>
            ${emp.cost_breakdown
              .map(
                (c) => `
                <tr>
                  <td><strong>${esc(c.label)}</strong></td>
                  <td style="color:var(--ink-muted);">${esc(c.source)}</td>
                  <td class="right mono">${esc(fmtRM(c.amount))}</td>
                  <td class="right mono">${emp.total_cost > 0 ? ((c.amount / emp.total_cost) * 100).toFixed(1) : '0.0'}%</td>
                </tr>
              `
              )
              .join('')}
          </tbody>
        </table>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Quarterly Performance History</h2>
            <p class="card-subtitle">Net Contribution and ROI progression across Q1–Q4 2026</p>
          </div>
        </div>
        ${renderEmployeeTrajectoryChart(emp.quarterly_history)}
      </div>
    </div>

    <!-- Attributed Deals & Intervention Audit History -->
    <div class="grid-2">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Attributed Deals &amp; Projects (${esc(emp.period)})</h2>
            <p class="card-subtitle">Traceable multi-function attribution splits (Component 4)</p>
          </div>
          <a href="#/attributions" class="btn btn-secondary btn-sm">Workbench →</a>
        </div>
        ${
          emp.attributed_deals.length
            ? `<div class="table-wrap">
                <table class="data-table">
                  <thead><tr><th>Deal / Client</th><th>Role</th><th class="right">Split%</th><th class="right">Credit Rev</th><th class="right">Credit NGP</th></tr></thead>
                  <tbody>
                    ${emp.attributed_deals
                      .map(
                        (d) => `
                        <tr>
                          <td><strong>${esc(d.deal_name)}</strong><div style="font-size:11.5px;color:var(--ink-muted);">${esc(d.deal_code)} · ${esc(d.client_name)}</div></td>
                          <td><span class="badge badge-slate">${esc(d.function_role)}</span></td>
                          <td class="right mono"><strong>${fmtPct(d.allocation_pct, 0)}</strong></td>
                          <td class="right mono">${esc(fmtRMCompact(d.attributed_revenue))}</td>
                          <td class="right mono" style="color:var(--status-green);font-weight:600;">${esc(fmtRMCompact(d.attributed_ngp))}</td>
                        </tr>
                      `
                      )
                      .join('')}
                  </tbody>
                </table>
              </div>`
            : `<div class="loading-state" style="padding:24px;">No shared deal splits assigned yet for ${esc(emp.period)}.</div>`
        }
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Intervention History &amp; Governance Log</h2>
            <p class="card-subtitle">All tracked operational reviews, PIPs, and escalations</p>
          </div>
        </div>
        ${
          emp.interventions_history.length
            ? `<div style="display:flex;flex-direction:column;gap:10px;">
                ${emp.interventions_history
                  .map(
                    (it) => `
                    <div style="border:1px solid var(--border-subtle);border-radius:10px;padding:12px;">
                      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;">
                        <div style="display:flex;align-items:center;gap:6px;">
                          <strong>${esc(it.action_type.replace(/_/g, ' '))}</strong>
                          ${statusBadge(it.status)}
                        </div>
                        <span style="font-size:11.5px;color:var(--ink-muted);">${esc(fmtDate(it.created_at))}</span>
                      </div>
                      <p style="font-size:12.5px;color:var(--ink-secondary);">${esc(it.notes)}</p>
                      <div style="font-size:11.5px;color:var(--ink-muted);margin-top:6px;">
                        Owner: <strong>${esc(it.owner_name)}</strong> · Baseline ROI: <span class="mono">${fmtPct(it.roi_at_creation)}</span> · Timeline: ${it.due_days} days
                      </div>
                    </div>
                  `
                  )
                  .join('')}
              </div>`
            : `<div class="loading-state" style="padding:24px;">No interventions recorded for ${esc(emp.name)}.</div>`
        }
      </div>
    </div>
  `;

  const reload = () => renderEmployeeDetailView(container, ctx, employeeId);

  document.getElementById('btn-edit-emp')?.addEventListener('click', () => openEditEmployeeModal(emp, ctx, reload));
  document.getElementById('btn-detail-intervene')?.addEventListener('click', () => openQuickInterventionModal(emp, ctx, 'FOLLOW_UP', reload));
  container.querySelectorAll('[data-quick-action]').forEach((btn) => {
    btn.addEventListener('click', () => openQuickInterventionModal(emp, ctx, btn.dataset.quickAction, reload));
  });
}

function openEditEmployeeModal(emp, ctx, onSuccess) {
  openModal({
    title: `Update Metrics — ${emp.name}`,
    subtitle: `Period ${ctx.period} · Automatically recalculates NGP, Net Contribution, ROI, 4-Axis Scores & Risk`,
    bodyHtml: `
      <form id="edit-emp-form" style="display:flex;flex-direction:column;gap:14px;">
        <div class="form-grid-3">
          <div class="field"><label>Revenue Attributed (RM)</label><input class="input mono" type="number" name="revenue_attributed" value="${emp.revenue_attributed}" min="0" step="10000" required /></div>
          <div class="field"><label>NGP Margin (%)</label><input class="input mono" type="number" name="ngp_percentage" value="${emp.ngp_percentage}" min="0" max="100" step="0.5" required /></div>
          <div class="field"><label>Collection Rate (%)</label><input class="input mono" type="number" name="collection_percentage" value="${emp.collection_percentage}" min="0" max="100" step="0.5" required /></div>
        </div>
        <div class="form-grid-3">
          <div class="field"><label>Base Salary</label><input class="input mono" type="number" name="base_salary" value="${emp.base_salary}" min="0" /></div>
          <div class="field"><label>Commission</label><input class="input mono" type="number" name="commission" value="${emp.commission}" min="0" /></div>
          <div class="field"><label>Incentives</label><input class="input mono" type="number" name="incentives" value="${emp.incentives}" min="0" /></div>
          <div class="field"><label>Benefits</label><input class="input mono" type="number" name="benefits" value="${emp.benefits}" min="0" /></div>
          <div class="field"><label>Training Cost</label><input class="input mono" type="number" name="training_cost" value="${emp.training_cost}" min="0" /></div>
          <div class="field"><label>Hospitality</label><input class="input mono" type="number" name="entertainment_cost" value="${emp.entertainment_cost}" min="0" /></div>
          <div class="field"><label>Allocated Overhead</label><input class="input mono" type="number" name="allocated_overhead" value="${emp.allocated_overhead}" min="0" /></div>
          <div class="field"><label>Status</label>
            <select class="select" name="status">
              ${['ACTIVE', 'PIP', 'REASSIGNED', 'RELEASED'].map((s) => `<option value="${s}" ${emp.status === s ? 'selected' : ''}>${s}</option>`).join('')}
            </select>
          </div>
        </div>
      </form>
    `,
    footerHtml: `
      <button class="btn btn-secondary" id="cancel-edit-emp">Cancel</button>
      <button class="btn btn-primary" id="save-edit-emp">Save &amp; Recalculate ROI</button>
    `,
    onMount: () => {
      document.getElementById('cancel-edit-emp').onclick = closeModal;
      document.getElementById('save-edit-emp').onclick = async () => {
        const form = document.getElementById('edit-emp-form');
        if (!form.reportValidity()) return;
        const fd = new FormData(form);
        try {
          const updated = await api.employees.update(emp.employee_id, {
            period: ctx.period,
            revenue_attributed: Number(fd.get('revenue_attributed')),
            ngp_percentage: Number(fd.get('ngp_percentage')),
            collection_percentage: Number(fd.get('collection_percentage')),
            base_salary: Number(fd.get('base_salary')),
            commission: Number(fd.get('commission')),
            incentives: Number(fd.get('incentives')),
            benefits: Number(fd.get('benefits')),
            training_cost: Number(fd.get('training_cost')),
            entertainment_cost: Number(fd.get('entertainment_cost')),
            allocated_overhead: Number(fd.get('allocated_overhead')),
            status: fd.get('status'),
          });
          closeModal();
          showToast(`Recalculated ${updated.name}: ROI ${updated.contribution_roi}% (${updated.risk_level})`, 'success');
          onSuccess();
        } catch (err) {
          showToast(err.message, 'error');
        }
      };
    },
  });
}

export function openQuickInterventionModal(emp, ctx, defaultAction, onSuccess) {
  openModal({
    title: `Record Governance Intervention — ${emp.name}`,
    subtitle: `Current ROI: ${fmtPct(emp.contribution_roi ?? emp.roi)} · Risk: ${emp.risk_level} · Role: ${ctx.user?.role_label || 'Commercial Ops'}`,
    maxWidth: '560px',
    bodyHtml: `
      <form id="quick-int-form" style="display:flex;flex-direction:column;gap:12px;">
        <div class="form-grid-2">
          <div class="field">
            <label>Action Type</label>
            <select class="select" name="action_type">
              ${[
                ['ASSIGN_PIP', 'Assign 60/90-Day PIP'],
                ['FOLLOW_UP', 'Schedule Follow-Up'],
                ['COST_REVIEW', 'Finance Cost Structure Review'],
                ['PRODUCT_COACHING', 'Product Mix / Pricing Coaching'],
                ['ESCALATE', 'Escalate to Quarterly Review'],
                ['REASSIGN', 'Reassign Role (Dept Head / HR)'],
                ['RELEASE', 'Release Employee (Dept Head / HR)'],
              ]
                .map(([val, lbl]) => `<option value="${val}" ${defaultAction === val ? 'selected' : ''}>${lbl}</option>`)
                .join('')}
            </select>
          </div>
          <div class="field">
            <label>Review Timeline (Days)</label>
            <input class="input mono" type="number" name="due_days" value="60" min="7" max="180" />
          </div>
        </div>
        <div class="field">
          <label>Target Recovery ROI (%)</label>
          <input class="input mono" type="number" name="target_roi_pct" value="100" min="0" max="500" />
        </div>
        <div class="field">
          <label>Operational Decision Notes *</label>
          <textarea class="textarea" name="notes" rows="4" required placeholder="Document specific financial metrics, cost/NGP review steps, and agreed milestones…"></textarea>
        </div>
      </form>
    `,
    footerHtml: `
      <button class="btn btn-secondary" id="cancel-quick-int">Cancel</button>
      <button class="btn btn-primary" id="submit-quick-int">Confirm &amp; Log Action</button>
    `,
    onMount: () => {
      document.getElementById('cancel-quick-int').onclick = closeModal;
      document.getElementById('submit-quick-int').onclick = async () => {
        const form = document.getElementById('quick-int-form');
        if (!form.reportValidity()) return;
        const fd = new FormData(form);
        try {
          await api.interventions.create({
            employee_id: emp.employee_id,
            period: ctx.period,
            action_type: fd.get('action_type'),
            due_days: Number(fd.get('due_days')),
            target_roi_pct: Number(fd.get('target_roi_pct')),
            notes: fd.get('notes'),
          });
          closeModal();
          showToast(`Intervention recorded for ${emp.name} and logged to Governance Audit Trail.`, 'success');
          onSuccess();
        } catch (err) {
          showToast(err.message, 'error');
        }
      };
    },
  });
}

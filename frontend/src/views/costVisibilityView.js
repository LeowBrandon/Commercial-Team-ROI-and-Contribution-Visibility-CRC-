/**
 * Component 3 — Cost Visibility Engine (100% Missing in Legacy Prototype!).
 * Visualizes 3-tier costs (Individual -> Department -> Company), manages overhead pools,
 * and runs automated proportional overhead allocation recalculating live employee ROI.
 */
import { api } from '../utils/api.js';
import { esc, fmtPct, fmtRM, fmtRMCompact } from '../utils/format.js';
import { renderStackedBreakdown } from '../components/charts.js';
import { closeModal, openModal, showToast } from '../components/modal.js';

export async function renderCostVisibilityView(container, ctx) {
  container.innerHTML = `<div class="loading-state"><div class="spinner"></div>Loading 3-Tier Cost Visibility Engine…</div>`;

  const data = await api.costs.visibility(ctx.period);
  const s = data.summary;

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Cost Visibility Engine</h1>
        <p class="page-subtitle">Component 3 · Complete 3-tier commercial cost attribution from Individual → Department → Company (${esc(ctx.period)})</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-secondary" id="btn-add-pool">+ Add Overhead Pool</button>
        <button class="btn btn-primary" id="btn-run-alloc">Run Overhead Allocation</button>
      </div>
    </div>

    <!-- 3-Tier Waterfall Summary KPIs -->
    <div class="kpi-grid-4">
      <div class="kpi-card">
        <span class="kpi-label">Tier 1 · Individual Direct Costs</span>
        <span class="kpi-value">${esc(fmtRMCompact(s.individual_direct_cost))}</span>
        <span class="kpi-meta">Payroll + Commission + Benefits + Training + Hosp.</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Tier 2 · Department Level Total</span>
        <span class="kpi-value accent">${esc(fmtRMCompact(s.department_level_total))}</span>
        <span class="kpi-meta">Includes <span class="mono">${esc(fmtRMCompact(s.department_pools_total))}</span> dept admin &amp; inter-dept services</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Tier 3 · Company Commercial Total</span>
        <span class="kpi-value">${esc(fmtRMCompact(s.company_level_total))}</span>
        <span class="kpi-meta">Central Admin <span class="mono">${esc(fmtRMCompact(s.central_admin_cost))}</span> + Strategic <span class="mono">${esc(fmtRMCompact(s.strategic_investments))}</span></span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Fully-Loaded Company ROI</span>
        <span class="kpi-value ${s.company_fully_loaded_roi >= 100 ? 'positive' : 'warning'}">${fmtPct(s.company_fully_loaded_roi)}</span>
        <span class="kpi-meta">Pool vs Allocated variance: <span class="mono">${esc(fmtRMCompact(s.unallocated_overhead_variance))}</span></span>
      </div>
    </div>

    <!-- 7-Category Individual Cost Composition -->
    <div class="card" style="margin-bottom:18px;">
      <div class="card-header">
        <div>
          <h2 class="card-title">7-Category Employee Cost Composition</h2>
          <p class="card-subtitle">Total employee-attributed costs: <strong class="mono">${esc(fmtRM(s.employee_recorded_total_cost))}</strong> across HR, Sales Ops, L&amp;D, and Finance sources</p>
        </div>
      </div>
      ${renderStackedBreakdown(data.category_breakdown)}
    </div>

    <!-- Department Tier Matrix & Cost Pools -->
    <div class="grid-asym">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Tier 2 · Department Cost &amp; Efficiency Matrix</h2>
            <p class="card-subtitle">Individual direct costs + department admin + inter-departmental service charges</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Department</th>
                <th class="right">Staff</th>
                <th class="right">Direct</th>
                <th class="right">Dept/Inter</th>
                <th class="right">Total Dept</th>
                <th class="right">Cost/NGP</th>
                <th class="right">Dept ROI</th>
              </tr>
            </thead>
            <tbody>
              ${data.departments
                .map(
                  (d) => `
                  <tr>
                    <td><strong>${esc(d.department)}</strong></td>
                    <td class="right mono">${d.headcount}</td>
                    <td class="right mono">${esc(fmtRMCompact(d.individual_direct_cost))}</td>
                    <td class="right mono">${esc(fmtRMCompact(d.dept_admin_cost + d.inter_dept_service_cost))}</td>
                    <td class="right mono" style="font-weight:700;">${esc(fmtRMCompact(d.total_department_cost))}</td>
                    <td class="right mono" style="color:${d.cost_to_ngp_ratio > 60 ? 'var(--status-red)' : 'var(--ink-primary)'};">${fmtPct(d.cost_to_ngp_ratio)}</td>
                    <td class="right mono"><span class="badge ${d.department_roi >= 150 ? 'badge-green' : d.department_roi >= 80 ? 'badge-amber' : 'badge-red'}">${fmtPct(d.department_roi)}</span></td>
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
            <h2 class="card-title">Department &amp; Company Overhead Pools</h2>
            <p class="card-subtitle">Distributable via Headcount or Revenue Share</p>
          </div>
        </div>
        <div style="display:flex;flex-direction:column;gap:9px;">
          ${
            data.cost_pools.length
              ? data.cost_pools
                  .map(
                    (p) => `
                    <div style="border:1px solid var(--border-subtle);border-radius:9px;padding:11px 13px;display:flex;justify-content:space-between;align-items:flex-start;gap:10px;">
                      <div>
                        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
                          <span class="badge ${p.level === 'COMPANY' ? 'badge-blue' : 'badge-slate'}">${esc(p.level)}</span>
                          <span class="badge badge-slate">${esc(p.category.replace(/_/g, ' '))}</span>
                          ${p.department ? `<strong style="font-size:12.5px;">${esc(p.department)}</strong>` : ''}
                        </div>
                        <div style="font-size:12.5px;color:var(--ink-secondary);margin-top:4px;">${esc(p.description)}</div>
                        <div style="font-size:11px;color:var(--ink-muted);margin-top:2px;">Method: ${esc(p.allocation_method)}${p.source_department ? ` · Source: ${esc(p.source_department)}` : ''}</div>
                      </div>
                      <div style="display:flex;align-items:center;gap:8px;flex-shrink:0;">
                        <strong class="mono" style="font-size:13.5px;">${esc(fmtRM(p.amount))}</strong>
                        <button class="btn btn-ghost btn-sm" data-del-pool="${esc(p.id)}" title="Remove pool">✕</button>
                      </div>
                    </div>
                  `
                  )
                  .join('')
              : `<div class="loading-state" style="padding:20px;">No overhead pools entered for ${esc(ctx.period)}.</div>`
          }
        </div>
      </div>
    </div>

    <!-- Tier 1: Individual Cost Ledger -->
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Tier 1 · Individual Employee Cost Ledger</h2>
          <p class="card-subtitle">Complete 7-category breakdown per commercial employee</p>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Employee</th>
              <th class="right">Salary</th>
              <th class="right">Comm.</th>
              <th class="right">Incentives</th>
              <th class="right">Benefits</th>
              <th class="right">Train.</th>
              <th class="right">Hosp.</th>
              <th class="right">Overhead</th>
              <th class="right">Total Cost</th>
              <th class="right">ROI</th>
            </tr>
          </thead>
          <tbody>
            ${data.individuals
              .map(
                (i) => `
                <tr class="clickable" onclick="window.location.hash='#/employees/${esc(i.employee_id)}'">
                  <td><strong>${esc(i.name)}</strong><div style="font-size:11.5px;color:var(--ink-muted);">${esc(i.department)}</div></td>
                  <td class="right mono">${esc(fmtRMCompact(i.base_salary))}</td>
                  <td class="right mono">${esc(fmtRMCompact(i.commission))}</td>
                  <td class="right mono">${esc(fmtRMCompact(i.incentives))}</td>
                  <td class="right mono">${esc(fmtRMCompact(i.benefits))}</td>
                  <td class="right mono">${esc(fmtRMCompact(i.training_cost))}</td>
                  <td class="right mono" style="color:${i.entertainment_cost >= 15000 ? 'var(--status-amber)' : 'inherit'};font-weight:${i.entertainment_cost >= 15000 ? 700 : 400};">${esc(fmtRMCompact(i.entertainment_cost))}</td>
                  <td class="right mono">${esc(fmtRMCompact(i.allocated_overhead))}</td>
                  <td class="right mono" style="font-weight:700;">${esc(fmtRMCompact(i.total_cost))}</td>
                  <td class="right mono" style="font-weight:700;color:var(--status-${i.contribution_roi >= 80 ? 'green' : i.contribution_roi >= 50 ? 'amber' : 'red'});">${fmtPct(i.contribution_roi)}</td>
                </tr>
              `
              )
              .join('')}
          </tbody>
        </table>
      </div>
    </div>
  `;

  const reload = () => renderCostVisibilityView(container, ctx);

  container.querySelectorAll('[data-del-pool]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        await api.costs.deletePool(btn.dataset.delPool);
        showToast('Cost pool removed.', 'info');
        reload();
      } catch (err) {
        showToast(err.message, 'error');
      }
    });
  });

  document.getElementById('btn-add-pool')?.addEventListener('click', () => openAddPoolModal(ctx, reload));
  document.getElementById('btn-run-alloc')?.addEventListener('click', () => openRunAllocationModal(ctx, reload));
}

function openAddPoolModal(ctx, onSuccess) {
  openModal({
    title: 'Add Department or Company Cost Pool',
    subtitle: `Logs shared overhead or inter-departmental service charge for ${ctx.period}`,
    maxWidth: '560px',
    bodyHtml: `
      <form id="add-pool-form" style="display:flex;flex-direction:column;gap:12px;">
        <div class="form-grid-2">
          <div class="field"><label>Cost Tier Level</label>
            <select class="select" name="level" id="pool-level-sel">
              <option value="DEPARTMENT">DEPARTMENT</option>
              <option value="COMPANY">COMPANY</option>
            </select>
          </div>
          <div class="field"><label>Category</label>
            <select class="select" name="category">
              <option value="DEPT_ADMIN">Department Admin</option>
              <option value="INTER_DEPT_SERVICE">Inter-Dept Service Charge</option>
              <option value="CENTRAL_ADMIN">Central Admin Overhead</option>
              <option value="STRATEGIC_INVESTMENT">Strategic Investment</option>
            </select>
          </div>
        </div>
        <div class="form-grid-2">
          <div class="field"><label>Target Department (for Dept level)</label>
            <input class="input" name="department" value="Enterprise Sales" placeholder="e.g. Enterprise Sales" />
          </div>
          <div class="field"><label>Amount (RM) *</label>
            <input class="input mono" type="number" name="amount" value="25000" min="100" step="500" required />
          </div>
        </div>
        <div class="form-grid-2">
          <div class="field"><label>Source Department</label><input class="input" name="source_department" placeholder="e.g. Finance / IT / Sales Support" /></div>
          <div class="field"><label>Allocation Method</label>
            <select class="select" name="allocation_method">
              <option value="HEADCOUNT">HEADCOUNT</option>
              <option value="REVENUE_SHARE">REVENUE_SHARE</option>
              <option value="DIRECT_USAGE">DIRECT_USAGE</option>
            </select>
          </div>
        </div>
        <div class="field"><label>Description *</label><input class="input" name="description" required placeholder="e.g. Q4 Enterprise CRM Seat Licensing & Cloud Sandbox" /></div>
      </form>
    `,
    footerHtml: `
      <button class="btn btn-secondary" id="cancel-pool">Cancel</button>
      <button class="btn btn-primary" id="save-pool">Add Cost Pool</button>
    `,
    onMount: () => {
      document.getElementById('cancel-pool').onclick = closeModal;
      document.getElementById('save-pool').onclick = async () => {
        const form = document.getElementById('add-pool-form');
        if (!form.reportValidity()) return;
        const fd = new FormData(form);
        const level = fd.get('level');
        try {
          await api.costs.createPool({
            period: ctx.period,
            level,
            department: level === 'DEPARTMENT' ? fd.get('department') : null,
            category: fd.get('category'),
            source_department: fd.get('source_department') || null,
            description: fd.get('description'),
            amount: Number(fd.get('amount')),
            allocation_method: fd.get('allocation_method'),
          });
          closeModal();
          showToast('Cost pool added to Cost Visibility Engine.', 'success');
          onSuccess();
        } catch (err) {
          showToast(err.message, 'error');
        }
      };
    },
  });
}

function openRunAllocationModal(ctx, onSuccess) {
  openModal({
    title: 'Run Automated Proportional Overhead Allocation',
    subtitle: `Distributes Department & Central Admin cost pools to active employees for ${ctx.period} and recalculates ROI`,
    maxWidth: '500px',
    bodyHtml: `
      <div class="callout callout-teal" style="font-size:12.5px;">
        <span>This updates each active employee's <strong>Allocated Overhead</strong> field from current Finance cost pools and automatically recomputes Net Contribution, Contribution ROI, and Risk flags.</span>
      </div>
      <div class="field">
        <label>Allocation Methodology</label>
        <select class="select" id="alloc-method-sel">
          <option value="HEADCOUNT">Proportional by Headcount (Equal share within Dept + Central)</option>
          <option value="REVENUE_SHARE">Proportional by Attributed Revenue Share</option>
        </select>
      </div>
    `,
    footerHtml: `
      <button class="btn btn-secondary" id="cancel-alloc">Cancel</button>
      <button class="btn btn-primary" id="confirm-alloc">Execute Allocation &amp; Recalculate ROI</button>
    `,
    onMount: () => {
      document.getElementById('cancel-alloc').onclick = closeModal;
      document.getElementById('confirm-alloc').onclick = async () => {
        const method = document.getElementById('alloc-method-sel').value;
        try {
          const res = await api.costs.allocate({ period: ctx.period, method });
          closeModal();
          showToast(`Allocated RM ${Number(res.total_allocated).toLocaleString()} across ${res.employees_updated} employees (${method}).`, 'success');
          onSuccess();
        } catch (err) {
          showToast(err.message, 'error');
        }
      };
    },
  });
}

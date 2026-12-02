/**
 * Interface 2 — Employee Contribution Register (Component 1)
 * Server-side filter/search/sort + Add Employee CRUD + CSV/XLSX Bulk Import & CSV Export.
 */
import { api } from '../utils/api.js';
import { esc, fmtPct, fmtRM, fmtRMCompact, riskBadge, roiColorClass, statusBadge } from '../utils/format.js';
import { closeModal, openModal, showToast } from '../components/modal.js';

export async function renderRegisterView(container, ctx) {
  const state = {
    department: '',
    risk: '',
    compensation_type: '',
    search: '',
    sort_by: 'contribution_roi',
    sort_dir: 'desc',
    items: [],
    total: 0,
  };

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Employee Contribution Register</h1>
        <p class="page-subtitle">Unified Finance, HR &amp; Commercial Operations record per employee · <strong>${esc(ctx.period)}</strong></p>
      </div>
      <div class="page-actions">
        <a href="${esc(api.imports.exportUrl(ctx.period))}" class="btn btn-secondary" download>Export CSV</a>
        <button class="btn btn-secondary" id="btn-import-sheet">Import CSV / Excel</button>
        <button class="btn btn-primary" id="btn-add-employee">+ Add Employee</button>
      </div>
    </div>

    <div class="card">
      <div class="filter-bar">
        <input type="search" id="reg-search" class="input filter-input" placeholder="Search name, code, department, role…" />
        <select id="reg-dept" class="select filter-select">
          <option value="">All Departments</option>
          ${(ctx.allDepartments || []).map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join('')}
        </select>
        <select id="reg-risk" class="select filter-select">
          <option value="">All Risk Levels</option>
          <option value="RED">RED (Critical)</option>
          <option value="AMBER">AMBER (Monitor)</option>
          <option value="GREEN">GREEN (On Track)</option>
        </select>
        <select id="reg-comp" class="select filter-select">
          <option value="">All Comp Models</option>
          <option value="Commission">Commission</option>
          <option value="Bonus">Bonus</option>
          <option value="Fixed">Fixed</option>
        </select>
        <div style="margin-left:auto;font-size:12.5px;color:var(--ink-muted);" id="reg-count-label"></div>
      </div>

      <div id="reg-table-mount"><div class="loading-state"><div class="spinner"></div>Loading employee register…</div></div>
    </div>
  `;

  async function loadTable() {
    const mount = document.getElementById('reg-table-mount');
    if (!mount) return;
    try {
      const res = await api.employees.list({
        period: ctx.period,
        basis: ctx.basis,
        department: state.department || undefined,
        risk: state.risk || undefined,
        compensation_type: state.compensation_type || undefined,
        search: state.search || undefined,
        sort_by: state.sort_by,
        sort_dir: state.sort_dir,
      });
      state.items = res.items || [];
      state.total = res.total || 0;
      const lbl = document.getElementById('reg-count-label');
      if (lbl) lbl.textContent = `${state.total} employee${state.total !== 1 ? 's' : ''} matched`;
      renderTable(mount);
    } catch (err) {
      mount.innerHTML = `<div class="callout callout-red">${esc(err.message)}</div>`;
    }
  }

  function sortIndicator(col) {
    if (state.sort_by !== col) return '';
    return state.sort_dir === 'asc' ? ' ▲' : ' ▼';
  }

  function renderTable(mount) {
    if (!state.items.length) {
      mount.innerHTML = `<div class="loading-state">No employees match the active filter criteria.</div>`;
      return;
    }

    mount.innerHTML = `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th class="sortable" data-sort="name">Employee${sortIndicator('name')}</th>
              <th class="sortable" data-sort="department">Department${sortIndicator('department')}</th>
              <th>Comp</th>
              <th class="right sortable" data-sort="revenue_attributed">Revenue${sortIndicator('revenue_attributed')}</th>
              <th class="right sortable" data-sort="ngp_percentage">NGP%${sortIndicator('ngp_percentage')}</th>
              <th class="right sortable" data-sort="collection_percentage">Coll%${sortIndicator('collection_percentage')}</th>
              <th class="right sortable" data-sort="total_cost">Total Cost${sortIndicator('total_cost')}</th>
              <th class="right sortable" data-sort="net_contribution">Net Contrib${sortIndicator('net_contribution')}</th>
              <th class="right sortable" data-sort="contribution_roi">ROI${sortIndicator('contribution_roi')}</th>
              <th>Risk</th>
            </tr>
          </thead>
          <tbody>
            ${state.items
              .map(
                (emp) => `
                <tr class="clickable" data-emp-id="${esc(emp.employee_id)}">
                  <td>
                    <div style="font-weight:700;color:var(--ink-primary);">${esc(emp.name)}</div>
                    <div style="font-size:11.5px;color:var(--ink-muted);">${esc(emp.employee_code)} · ${esc(emp.role)} ${emp.status !== 'ACTIVE' ? statusBadge(emp.status) : ''}</div>
                  </td>
                  <td>${esc(emp.department)}</td>
                  <td><span class="badge badge-slate">${esc(emp.compensation_type)}</span></td>
                  <td class="right mono">${esc(fmtRMCompact(emp.revenue_attributed))}</td>
                  <td class="right mono" style="color:${emp.ngp_percentage < 15 ? 'var(--status-red)' : 'var(--ink-primary)'};font-weight:${emp.ngp_percentage < 15 ? 700 : 500};">${fmtPct(emp.ngp_percentage)}</td>
                  <td class="right mono" style="color:${emp.collection_percentage < 75 ? 'var(--status-red)' : 'var(--ink-primary)'};">${fmtPct(emp.collection_percentage)}</td>
                  <td class="right mono">${esc(fmtRMCompact(emp.total_cost))}</td>
                  <td class="right mono" style="font-weight:700;color:${emp.net_contribution <= 0 ? 'var(--status-red)' : 'var(--status-green)'};">${esc(fmtRMCompact(emp.net_contribution))}</td>
                  <td class="right mono" style="font-weight:800;">
                    <span class="${roiColorClass(emp.contribution_roi)}" style="color:var(--status-${emp.contribution_roi >= 200 ? 'green' : emp.contribution_roi >= 80 ? 'green' : emp.contribution_roi >= 50 ? 'amber' : 'red'});">
                      ${fmtPct(emp.contribution_roi)}
                    </span>
                  </td>
                  <td>${riskBadge(emp.risk_level)}</td>
                </tr>
              `
              )
              .join('')}
          </tbody>
        </table>
      </div>
    `;

    mount.querySelectorAll('th.sortable').forEach((th) => {
      th.onclick = () => {
        const col = th.dataset.sort;
        if (state.sort_by === col) state.sort_dir = state.sort_dir === 'desc' ? 'asc' : 'desc';
        else {
          state.sort_by = col;
          state.sort_dir = col === 'name' || col === 'department' ? 'asc' : 'desc';
        }
        loadTable();
      };
    });

    mount.querySelectorAll('tbody tr.clickable').forEach((tr) => {
      tr.onclick = () => {
        window.location.hash = `#/employees/${tr.dataset.empId}`;
      };
    });
  }

  let searchTimer = null;
  document.getElementById('reg-search')?.addEventListener('input', (e) => {
    state.search = e.target.value;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadTable, 180);
  });
  document.getElementById('reg-dept')?.addEventListener('change', (e) => {
    state.department = e.target.value;
    loadTable();
  });
  document.getElementById('reg-risk')?.addEventListener('change', (e) => {
    state.risk = e.target.value;
    loadTable();
  });
  document.getElementById('reg-comp')?.addEventListener('change', (e) => {
    state.compensation_type = e.target.value;
    loadTable();
  });

  document.getElementById('btn-add-employee')?.addEventListener('click', () => openAddEmployeeModal(ctx, loadTable));
  document.getElementById('btn-import-sheet')?.addEventListener('click', () => openImportModal(ctx, loadTable));

  await loadTable();
}

function openAddEmployeeModal(ctx, onSuccess) {
  openModal({
    title: 'Add Commercial Employee Record',
    subtitle: `Creates unified profile & calculates Contribution ROI automatically for ${ctx.period}`,
    bodyHtml: `
      <form id="add-emp-form" style="display:flex;flex-direction:column;gap:14px;">
        <div class="form-grid-2">
          <div class="field"><label>Full Name *</label><input class="input" name="name" required placeholder="e.g. Nurul Huda binti Zulkifli" /></div>
          <div class="field"><label>Department *</label><input class="input" name="department" required value="Enterprise Sales" list="dept-suggestions" />
            <datalist id="dept-suggestions">
              <option value="Enterprise Sales"></option><option value="SME Sales"></option><option value="Consulting"></option><option value="Product Management"></option><option value="Sales Support"></option>
            </datalist>
          </div>
          <div class="field"><label>Job Role *</label><input class="input" name="role" required placeholder="e.g. Senior Account Manager" /></div>
          <div class="field"><label>Compensation Type</label>
            <select class="select" name="compensation_type">
              <option value="Commission">Commission</option><option value="Bonus">Bonus</option><option value="Fixed">Fixed</option>
            </select>
          </div>
        </div>
        <div style="font-size:12px;font-weight:700;text-transform:uppercase;color:var(--ink-muted);padding-top:4px;border-top:1px solid var(--border-subtle);">Revenue &amp; Quality Metrics (${esc(ctx.period)})</div>
        <div class="form-grid-3">
          <div class="field"><label>Attributed Revenue (RM)</label><input class="input mono" type="number" name="revenue_attributed" value="3500000" min="0" step="10000" required /></div>
          <div class="field"><label>NGP Margin (%)</label><input class="input mono" type="number" name="ngp_percentage" value="24" min="0" max="100" step="0.5" required /></div>
          <div class="field"><label>Collection Rate (%)</label><input class="input mono" type="number" name="collection_percentage" value="90" min="0" max="100" step="0.5" required /></div>
        </div>
        <div style="font-size:12px;font-weight:700;text-transform:uppercase;color:var(--ink-muted);padding-top:4px;border-top:1px solid var(--border-subtle);">7-Category Full Employee Costs (RM)</div>
        <div class="form-grid-3">
          <div class="field"><label>Base Salary</label><input class="input mono" type="number" name="base_salary" value="100000" min="0" /></div>
          <div class="field"><label>Commission</label><input class="input mono" type="number" name="commission" value="75000" min="0" /></div>
          <div class="field"><label>Incentives / Bonus</label><input class="input mono" type="number" name="incentives" value="30000" min="0" /></div>
          <div class="field"><label>Benefits (EPF/SOCSO)</label><input class="input mono" type="number" name="benefits" value="32000" min="0" /></div>
          <div class="field"><label>Training Cost</label><input class="input mono" type="number" name="training_cost" value="5000" min="0" /></div>
          <div class="field"><label>Hospitality</label><input class="input mono" type="number" name="entertainment_cost" value="8000" min="0" /></div>
          <div class="field"><label>Allocated Overhead</label><input class="input mono" type="number" name="allocated_overhead" value="25000" min="0" /></div>
          <div class="field"><label>Revenue KPI Target</label><input class="input mono" type="number" name="target_revenue" value="3500000" min="0" /></div>
          <div class="field"><label>NGP% KPI Target</label><input class="input mono" type="number" name="target_ngp_pct" value="22" min="0" max="100" /></div>
        </div>
      </form>
    `,
    footerHtml: `
      <button class="btn btn-secondary" id="cancel-add-emp">Cancel</button>
      <button class="btn btn-primary" id="submit-add-emp">Create &amp; Score Record</button>
    `,
    onMount: () => {
      document.getElementById('cancel-add-emp').onclick = closeModal;
      document.getElementById('submit-add-emp').onclick = async () => {
        const form = document.getElementById('add-emp-form');
        if (!form.reportValidity()) return;
        const fd = new FormData(form);
        const body = {
          name: fd.get('name'),
          department: fd.get('department'),
          role: fd.get('role'),
          compensation_type: fd.get('compensation_type'),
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
          target_revenue: Number(fd.get('target_revenue')),
          target_ngp_pct: Number(fd.get('target_ngp_pct')),
        };
        try {
          const created = await api.employees.create(body);
          closeModal();
          showToast(`Created ${created.name} — ROI ${created.contribution_roi}% (${created.risk_level})`, 'success');
          onSuccess();
        } catch (err) {
          showToast(err.message, 'error');
        }
      };
    },
  });
}

function openImportModal(ctx, onSuccess) {
  openModal({
    title: 'Bulk Import Finance / HR Spreadsheet',
    subtitle: 'Supports standard .csv and Excel .xlsx files — upserts records & recalculates ROI automatically',
    maxWidth: '560px',
    bodyHtml: `
      <div class="callout callout-teal">
        <div>
          <strong>Need the exact column format?</strong>
          <div style="font-size:12px;margin-top:2px;">Download the pre-populated CRC template containing 2 ready-to-import Malaysian commercial records.</div>
        </div>
        <a href="${esc(api.imports.templateUrl())}" class="btn btn-secondary btn-sm" download>Download Template</a>
      </div>
      <div class="field">
        <label>Select .csv or .xlsx File</label>
        <input type="file" id="import-file-input" class="input" accept=".csv,.xlsx" />
        <span class="field-hint">Target period fallback if omitted in sheet: <strong>${esc(ctx.period)}</strong></span>
      </div>
      <div id="import-result-box"></div>
    `,
    footerHtml: `
      <button class="btn btn-secondary" id="cancel-import">Close</button>
      <button class="btn btn-primary" id="run-import">Upload &amp; Process</button>
    `,
    onMount: () => {
      document.getElementById('cancel-import').onclick = closeModal;
      document.getElementById('run-import').onclick = async () => {
        const input = document.getElementById('import-file-input');
        const file = input?.files?.[0];
        if (!file) {
          showToast('Please select a .csv or .xlsx file first.', 'error');
          return;
        }
        try {
          const res = await api.imports.upload(file, ctx.period);
          document.getElementById('import-result-box').innerHTML = `
            <div class="callout callout-green">
              <div>
                <strong>Import Successful (${esc(res.filename)})</strong>
                <div style="font-size:12.5px;margin-top:2px;">
                  Processed ${res.rows_processed} row(s): <strong>${res.created} created</strong>, <strong>${res.updated} updated</strong>, ${res.errors.length} error(s).
                </div>
              </div>
            </div>
          `;
          showToast(`Imported ${res.created + res.updated} employee record(s).`, 'success');
          onSuccess();
        } catch (err) {
          showToast(err.message, 'error');
        }
      };
    },
  });
}

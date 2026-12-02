/**
 * Component 4 — Attribution Workbench (100% Missing in Legacy Prototype!).
 * Enforces exact 100.00% zero-double-counting proportional credit across Sales, Sales Support,
 * Product, and Consulting with all 5 Proposal scenario templates and hours-weighted normalization.
 */
import { api } from '../utils/api.js';
import { esc, fmtPct, fmtRM, fmtRMCompact, statusBadge } from '../utils/format.js';
import { renderStackedBreakdown } from '../components/charts.js';
import { closeModal, openModal, showToast } from '../components/modal.js';

export async function renderAttributionView(container, ctx) {
  container.innerHTML = `<div class="loading-state"><div class="spinner"></div>Loading Attribution Workbench…</div>`;

  const [dealsData, templates, empRes] = await Promise.all([
    api.attributions.listDeals(ctx.period),
    api.attributions.templates(),
    api.employees.list({ period: ctx.period, limit: 200 }),
  ]);

  const employees = empRes.items || [];
  const s = dealsData.summary;

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Attribution Workbench</h1>
        <p class="page-subtitle">Component 4 · Standardized multi-function deal credit preventing double-counting across Sales, Product, Support &amp; Consulting</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-secondary" id="btn-sync-attr">Sync Confirmed Splits → Employees</button>
        <button class="btn btn-primary" id="btn-new-deal">+ Attribute Shared Deal</button>
      </div>
    </div>

    <div class="kpi-grid-4">
      <div class="kpi-card">
        <span class="kpi-label">Attributed Deals (${esc(ctx.period)})</span>
        <span class="kpi-value">${s.total_deals}</span>
        <span class="kpi-meta">${s.balanced_deals}/${s.total_deals} strictly balanced at 100%</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Total Deal Value</span>
        <span class="kpi-value">${esc(fmtRMCompact(s.total_deal_value))}</span>
        <span class="kpi-meta">NGP Generated: <span class="mono">${esc(fmtRMCompact(s.total_ngp))}</span></span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Double-Counting Variance</span>
        <span class="kpi-value ${Math.abs(s.double_counting_variance) < 1 ? 'positive' : 'danger'}">${esc(fmtRM(s.double_counting_variance))}</span>
        <span class="kpi-meta">${Math.abs(s.double_counting_variance) < 1 ? 'Zero double-counting verified' : 'Reconciliation required'}</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Disputed / Pending Review</span>
        <span class="kpi-value ${s.disputed_deals > 0 ? 'warning' : 'positive'}">${s.disputed_deals}</span>
        <span class="kpi-meta">Traceable cross-functional ledger</span>
      </div>
    </div>

    <!-- Proposal Attribution Framework Reference Strip -->
    <div class="card" style="margin-bottom:18px;padding:14px 18px;">
      <div style="font-size:11.5px;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:var(--ink-muted);margin-bottom:8px;">
        Standardized CRC Attribution Framework (Proposal Component 4)
      </div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;">
        ${templates
          .map(
            (t) => `
            <div style="flex:1;min-width:190px;background:var(--bg-subtle);border:1px solid var(--border-subtle);border-radius:8px;padding:9px 11px;">
              <div style="font-weight:700;font-size:12.5px;color:var(--ink-primary);">${esc(t.label)}</div>
              <div style="font-size:11.5px;color:var(--ink-muted);margin-top:2px;">${esc(t.description)}</div>
            </div>
          `
          )
          .join('')}
      </div>
    </div>

    <!-- Shared Deals Ledger -->
    <div style="display:flex;flex-direction:column;gap:14px;">
      ${
        dealsData.deals.length
          ? dealsData.deals
              .map(
                (deal) => `
                <div class="card">
                  <div class="card-header" style="margin-bottom:12px;">
                    <div>
                      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
                        <span class="mono" style="font-size:12px;color:var(--ink-muted);font-weight:700;">${esc(deal.deal_code)}</span>
                        <h3 style="font-size:15.5px;">${esc(deal.deal_name)}</h3>
                        ${statusBadge(deal.status)}
                        <span class="badge badge-slate">${esc(deal.product_line)}</span>
                        <span class="badge badge-slate">${esc(deal.client_segment)}</span>
                      </div>
                      <p style="font-size:12.5px;color:var(--ink-secondary);margin-top:4px;">
                        Client: <strong>${esc(deal.client_name)}</strong> · Scenario: <strong>${esc(deal.scenario_type.replace(/_/g, ' '))}</strong>
                        ${deal.notes ? ` · ${esc(deal.notes)}` : ''}
                      </p>
                    </div>
                    <div style="display:flex;align-items:center;gap:14px;flex-shrink:0;">
                      <div style="text-align:right;">
                        <div class="mono" style="font-size:16px;font-weight:800;">${esc(fmtRMCompact(deal.deal_value))}</div>
                        <div class="mono" style="font-size:11.5px;color:var(--status-green);">NGP ${fmtPct(deal.ngp_percentage)} (${esc(fmtRMCompact(deal.ngp_amount))})</div>
                      </div>
                      <button class="btn btn-secondary btn-sm" data-edit-deal="${esc(deal.id)}">Adjust Split</button>
                    </div>
                  </div>

                  ${renderStackedBreakdown(
                    deal.splits.map((sp) => ({ label: `${sp.employee_name} (${sp.function_role})`, pct: sp.allocation_pct })),
                    { valueKey: 'pct', labelKey: 'label', isPct: true }
                  )}

                  <div class="table-wrap" style="margin-top:12px;">
                    <table class="data-table">
                      <thead>
                        <tr><th>Contributor</th><th>Function Role</th><th class="right">Hours</th><th class="right">Split %</th><th class="right">Attributed Rev</th><th class="right">Attributed NGP</th><th>Rationale</th></tr>
                      </thead>
                      <tbody>
                        ${deal.splits
                          .map(
                            (sp) => `
                            <tr>
                              <td><a href="#/employees/${esc(sp.employee_id)}" style="font-weight:700;color:var(--accent-primary);">${esc(sp.employee_name)}</a> <span style="font-size:11.5px;color:var(--ink-muted);">(${esc(sp.employee_department)})</span></td>
                              <td><span class="badge badge-slate">${esc(sp.function_role)}</span></td>
                              <td class="right mono">${Number(sp.hours_invested || 0).toFixed(0)}h</td>
                              <td class="right mono" style="font-weight:700;">${fmtPct(sp.allocation_pct, 1)}</td>
                              <td class="right mono">${esc(fmtRM(sp.attributed_revenue))}</td>
                              <td class="right mono" style="color:var(--status-green);font-weight:600;">${esc(fmtRM(sp.attributed_ngp))}</td>
                              <td style="font-size:12px;color:var(--ink-secondary);">${esc(sp.rationale || '—')}</td>
                            </tr>
                          `
                          )
                          .join('')}
                      </tbody>
                    </table>
                  </div>
                </div>
              `
              )
              .join('')
          : `<div class="card"><div class="loading-state">No deals recorded for ${esc(ctx.period)}. Click "+ Attribute Shared Deal" to create one.</div></div>`
      }
    </div>
  `;

  const reload = () => renderAttributionView(container, ctx);

  document.getElementById('btn-sync-attr')?.addEventListener('click', async () => {
    try {
      const res = await api.attributions.sync(ctx.period);
      showToast(`Reconciled confirmed attributions to ${res.synced_employees_count} employee record(s) for ${ctx.period}.`, 'success');
      reload();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  document.getElementById('btn-new-deal')?.addEventListener('click', () => openDealModal({ deal: null, employees, templates, ctx, onSuccess: reload }));

  container.querySelectorAll('[data-edit-deal]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const deal = dealsData.deals.find((d) => d.id === btn.dataset.editDeal);
      if (deal) openDealModal({ deal, employees, templates, ctx, onSuccess: reload });
    });
  });
}

function openDealModal({ deal, employees, templates, ctx, onSuccess }) {
  const isEdit = Boolean(deal);
  let splits = isEdit
    ? deal.splits.map((s) => ({
        employee_id: s.employee_id,
        function_role: s.function_role,
        allocation_pct: s.allocation_pct,
        hours_invested: s.hours_invested || 0,
        rationale: s.rationale || '',
      }))
    : [
        { employee_id: employees[0]?.employee_id || '', function_role: 'Sales', allocation_pct: 70, hours_invested: 70, rationale: 'Account closure' },
        { employee_id: employees[1]?.employee_id || employees[0]?.employee_id || '', function_role: 'Sales Support', allocation_pct: 30, hours_invested: 30, rationale: 'Pre-sales solutioning' },
      ];

  openModal({
    title: isEdit ? `Adjust Attribution Split — ${deal.deal_code}` : 'Attribute New Shared Deal',
    subtitle: 'Strict Zero-Double-Counting Rule: Total contributor allocation must equal exactly 100.0%',
    maxWidth: '760px',
    bodyHtml: `
      <form id="deal-modal-form" style="display:flex;flex-direction:column;gap:14px;">
        ${
          !isEdit
            ? `
            <div class="form-grid-2">
              <div class="field"><label>Deal / Project Name *</label><input class="input" name="deal_name" required placeholder="e.g. Maxis Cloud Security Transformation" /></div>
              <div class="field"><label>Client Name *</label><input class="input" name="client_name" required placeholder="e.g. Maxis Berhad" /></div>
            </div>
            <div class="form-grid-3">
              <div class="field"><label>Deal Value (RM) *</label><input class="input mono" type="number" name="deal_value" value="2500000" min="1000" step="10000" required /></div>
              <div class="field"><label>NGP Margin (%) *</label><input class="input mono" type="number" name="ngp_percentage" value="26" min="0" max="100" step="0.5" required /></div>
              <div class="field"><label>Collection Rate (%)</label><input class="input mono" type="number" name="collection_percentage" value="90" min="0" max="100" step="0.5" /></div>
            </div>
            <div class="form-grid-3">
              <div class="field"><label>Product Line</label>
                <select class="select" name="product_line">
                  <option>Cloud Platform</option><option>AI &amp; Data Analytics</option><option>Cybersecurity</option><option>Managed Services</option><option>Advisory</option>
                </select>
              </div>
              <div class="field"><label>Client Segment</label>
                <select class="select" name="client_segment">
                  <option>Enterprise</option><option>Mid-Market</option><option>SME</option><option>Public Sector</option>
                </select>
              </div>
              <div class="field"><label>Status</label>
                <select class="select" name="status"><option value="CONFIRMED">CONFIRMED</option><option value="PENDING_REVIEW">PENDING REVIEW</option></select>
              </div>
            </div>
          `
            : `
            <div class="form-grid-2">
              <div class="field"><label>Deal</label><input class="input" value="${esc(deal.deal_name)} (${esc(fmtRMCompact(deal.deal_value))})" disabled /></div>
              <div class="field"><label>Status</label>
                <select class="select" name="status">
                  ${['CONFIRMED', 'PENDING_REVIEW', 'DISPUTED'].map((st) => `<option value="${st}" ${deal.status === st ? 'selected' : ''}>${st}</option>`).join('')}
                </select>
              </div>
            </div>
          `
        }

        <div class="form-grid-2">
          <div class="field">
            <label>Apply Proposal Scenario Template</label>
            <select class="select" name="scenario_type" id="deal-scenario-select">
              ${templates
                .map((t) => `<option value="${esc(t.code)}" ${(deal?.scenario_type || 'SALES_SUPPORT') === t.code ? 'selected' : ''}>${esc(t.label)}</option>`)
                .join('')}
            </select>
          </div>
          <div class="field" style="justify-content:flex-end;">
            <div style="display:flex;gap:8px;align-items:center;height:36px;">
              <button type="button" class="btn btn-secondary btn-sm" id="btn-apply-template">Apply Template</button>
              <button type="button" class="btn btn-secondary btn-sm" id="btn-weight-hours">Auto-Split by Hours</button>
              <button type="button" class="btn btn-secondary btn-sm" id="btn-add-split">+ Contributor</button>
            </div>
          </div>
        </div>

        <div id="splits-live-meter"></div>
        <div id="splits-rows-mount" style="display:flex;flex-direction:column;gap:8px;"></div>

        <label style="display:flex;align-items:center;gap:8px;font-size:12.5px;color:var(--ink-secondary);cursor:pointer;">
          <input type="checkbox" name="sync_to_employees" />
          Immediately sync confirmed deal revenue &amp; weighted NGP% to participating employees
        </label>
      </form>
    `,
    footerHtml: `
      <button class="btn btn-secondary" id="cancel-deal-modal">Cancel</button>
      <button class="btn btn-primary" id="save-deal-modal">${isEdit ? 'Save Attribution Split' : 'Create Deal Attribution'}</button>
    `,
    onMount: () => {
      function renderSplitsUI() {
        const total = splits.reduce((acc, s) => acc + Number(s.allocation_pct || 0), 0);
        const balanced = Math.abs(total - 100) <= 0.05;
        document.getElementById('splits-live-meter').innerHTML = `
          <div class="callout ${balanced ? 'callout-green' : 'callout-red'}" style="padding:10px 14px;">
            <span><strong>Total Allocated: <span class="mono">${total.toFixed(1)}%</span></strong> ${balanced ? '— Balanced (Zero Double-Counting)' : '— Must equal exactly 100.0%'}</span>
            <span class="mono" style="font-size:12px;">${splits.length} contributor(s)</span>
          </div>
        `;
        const mount = document.getElementById('splits-rows-mount');
        mount.innerHTML = splits
          .map(
            (sp, idx) => `
            <div style="display:grid;grid-template-columns:1.8fr 1.1fr 0.7fr 0.7fr auto;gap:8px;align-items:center;">
              <select class="select" data-sp-field="employee_id" data-idx="${idx}">
                ${employees
                  .map((e) => `<option value="${esc(e.employee_id)}" ${e.employee_id === sp.employee_id ? 'selected' : ''}>${esc(e.name)} (${esc(e.department)})</option>`)
                  .join('')}
              </select>
              <select class="select" data-sp-field="function_role" data-idx="${idx}">
                ${['Sales', 'Sales Support', 'Product', 'Consulting', 'Delivery'].map((r) => `<option value="${r}" ${r === sp.function_role ? 'selected' : ''}>${r}</option>`).join('')}
              </select>
              <input class="input mono" type="number" min="0" step="5" value="${sp.hours_invested}" data-sp-field="hours_invested" data-idx="${idx}" title="Hours invested" placeholder="Hrs" />
              <input class="input mono" type="number" min="1" max="100" step="0.5" value="${sp.allocation_pct}" data-sp-field="allocation_pct" data-idx="${idx}" title="Allocation %" placeholder="%" />
              <button type="button" class="btn btn-ghost btn-sm" data-remove-idx="${idx}" ${splits.length <= 1 ? 'disabled' : ''}>✕</button>
            </div>
          `
          )
          .join('');

        mount.querySelectorAll('[data-sp-field]').forEach((el) => {
          el.onchange = el.oninput = () => {
            const idx = Number(el.dataset.idx);
            const field = el.dataset.spField;
            splits[idx][field] = field === 'allocation_pct' || field === 'hours_invested' ? Number(el.value) : el.value;
            if (field === 'allocation_pct') {
              const t = splits.reduce((a, b) => a + Number(b.allocation_pct || 0), 0);
              const ok = Math.abs(t - 100) <= 0.05;
              document.getElementById('splits-live-meter').innerHTML = `
                <div class="callout ${ok ? 'callout-green' : 'callout-red'}" style="padding:10px 14px;">
                  <span><strong>Total Allocated: <span class="mono">${t.toFixed(1)}%</span></strong> ${ok ? '— Balanced (Zero Double-Counting)' : '— Must equal exactly 100.0%'}</span>
                  <span class="mono" style="font-size:12px;">${splits.length} contributor(s)</span>
                </div>
              `;
            }
          };
        });
        mount.querySelectorAll('[data-remove-idx]').forEach((btn) => {
          btn.onclick = () => {
            splits.splice(Number(btn.dataset.removeIdx), 1);
            renderSplitsUI();
          };
        });
      }

      renderSplitsUI();

      document.getElementById('btn-apply-template').onclick = () => {
        const code = document.getElementById('deal-scenario-select').value;
        const tpl = templates.find((t) => t.code === code);
        if (!tpl) return;
        splits = tpl.default_roles.map((r, i) => ({
          employee_id: employees[i % employees.length]?.employee_id || '',
          function_role: r.function_role,
          allocation_pct: r.allocation_pct,
          hours_invested: r.allocation_pct,
          rationale: `${tpl.label} standard ratio`,
        }));
        renderSplitsUI();
      };

      document.getElementById('btn-weight-hours').onclick = () => {
        const totH = splits.reduce((acc, s) => acc + Math.max(0, Number(s.hours_invested || 0)), 0);
        if (totH <= 0) {
          showToast('Enter hours > 0 to auto-weight splits.', 'error');
          return;
        }
        let running = 0;
        splits.forEach((s, idx) => {
          if (idx === splits.length - 1) {
            s.allocation_pct = Number((100 - running).toFixed(1));
          } else {
            s.allocation_pct = Number(((Math.max(0, Number(s.hours_invested)) / totH) * 100).toFixed(1));
            running += s.allocation_pct;
          }
        });
        renderSplitsUI();
      };

      document.getElementById('btn-add-split').onclick = () => {
        const used = new Set(splits.map((s) => s.employee_id));
        const nextEmp = employees.find((e) => !used.has(e.employee_id)) || employees[0];
        splits.push({
          employee_id: nextEmp?.employee_id || '',
          function_role: 'Consulting',
          allocation_pct: 0,
          hours_invested: 20,
          rationale: '',
        });
        renderSplitsUI();
      };

      document.getElementById('cancel-deal-modal').onclick = closeModal;
      document.getElementById('save-deal-modal').onclick = async () => {
        const form = document.getElementById('deal-modal-form');
        if (!form.reportValidity()) return;
        const fd = new FormData(form);
        const sync = form.querySelector('[name="sync_to_employees"]').checked;
        try {
          if (isEdit) {
            await api.attributions.updateSplits(deal.id, {
              scenario_type: fd.get('scenario_type'),
              status: fd.get('status'),
              splits,
              sync_to_employees: sync,
            });
            showToast(`Updated attribution split for ${deal.deal_code}.`, 'success');
          } else {
            await api.attributions.createDeal({
              deal_name: fd.get('deal_name'),
              client_name: fd.get('client_name'),
              client_segment: fd.get('client_segment'),
              product_line: fd.get('product_line'),
              period: ctx.period,
              deal_value: Number(fd.get('deal_value')),
              ngp_percentage: Number(fd.get('ngp_percentage')),
              collection_percentage: Number(fd.get('collection_percentage')),
              scenario_type: fd.get('scenario_type'),
              status: fd.get('status'),
              splits,
              sync_to_employees: sync,
            });
            showToast('Deal attribution created with 100% verified balance.', 'success');
          }
          closeModal();
          onSuccess();
        } catch (err) {
          showToast(err.message, 'error');
        }
      };
    },
  });
}

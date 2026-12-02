/**
 * Interface 4 — Intervention Workbench + Active Action Tracker + Governance Audit Trail.
 * Fixes legacy prototype: proper RED-first lowest-ROI-first priority sorting, real backend persistence,
 * RBAC governance guardrails (Dept Head/HR for Release), and live ticket lifecycle management.
 */
import { api } from '../utils/api.js';
import { esc, fmtDate, fmtPct, fmtRMCompact, riskBadge, statusBadge } from '../utils/format.js';
import { openQuickInterventionModal } from './employeeDetailView.js';
import { showToast } from '../components/modal.js';

export async function renderInterventionView(container, ctx) {
  let activeTab = 'queue';
  container.innerHTML = `<div class="loading-state"><div class="spinner"></div>Loading Intervention Workbench…</div>`;

  const [data, auditLogs] = await Promise.all([
    api.interventions.list({ period: ctx.period, basis: ctx.basis }),
    api.interventions.auditLogs(30),
  ]);

  const s = data.summary;

  function render() {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h1 class="page-title">Intervention Workbench</h1>
          <p class="page-subtitle">Prioritized operational actions for underperforming commercial staff · Sorted <strong>RED critical → lowest ROI first</strong></p>
        </div>
        <div class="page-actions">
          <span class="badge badge-slate">Active Role: ${esc(ctx.user?.role_label || 'Head of Commercial Ops')}</span>
        </div>
      </div>

      <div class="kpi-grid-4">
        <div class="kpi-card">
          <span class="kpi-label">Requiring Action</span>
          <span class="kpi-value ${s.total_requiring_action > 0 ? 'danger' : 'positive'}">${s.total_requiring_action}</span>
          <span class="kpi-meta">${s.critical_red} RED Critical · ${s.monitor_amber} AMBER Monitor</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">Open Action Plans</span>
          <span class="kpi-value accent">${s.open_tickets}</span>
          <span class="kpi-meta">PIPs, cost reviews &amp; escalations in progress</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">Completed Interventions</span>
          <span class="kpi-value positive">${s.completed_tickets}</span>
          <span class="kpi-meta">Closed with documented outcomes</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">Governance Policy (Sec 8)</span>
          <span class="kpi-value" style="font-size:15px;font-family:var(--font-sans);margin-top:8px;">Shared Accountability</span>
          <span class="kpi-meta">Release/Reassign gated to Dept Head or HR</span>
        </div>
      </div>

      <div class="tabs">
        <button class="tab-btn ${activeTab === 'queue' ? 'active' : ''}" data-tab="queue">Priority Action Queue (${data.at_risk_queue.length})</button>
        <button class="tab-btn ${activeTab === 'tickets' ? 'active' : ''}" data-tab="tickets">Tracked Interventions (${data.tickets.length})</button>
        <button class="tab-btn ${activeTab === 'audit' ? 'active' : ''}" data-tab="audit">Governance Audit Log (${auditLogs.length})</button>
      </div>

      <div id="interv-tab-body"></div>
    `;

    const body = document.getElementById('interv-tab-body');

    if (activeTab === 'queue') {
      if (!data.at_risk_queue.length) {
        body.innerHTML = `<div class="callout callout-green"><strong>No interventions required.</strong> All commercial employees are currently performing within approved ROI targets.</div>`;
      } else {
        body.innerHTML = `
          <div style="display:flex;flex-direction:column;gap:12px;">
            ${data.at_risk_queue
              .map(
                (item, idx) => `
                <div class="card" style="padding:18px 20px;border-left:4px solid ${item.risk_level === 'RED' ? 'var(--status-red)' : 'var(--status-amber)'};">
                  <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap;">
                    <div style="flex:1;min-width:260px;">
                      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
                        <span class="badge badge-slate mono">#${idx + 1}</span>
                        <a href="#/employees/${esc(item.employee_id)}" style="font-size:16px;font-weight:700;color:var(--ink-primary);">${esc(item.name)}</a>
                        ${riskBadge(item.risk_level)}
                        <span class="badge badge-slate mono">ROI ${fmtPct(item.roi)}</span>
                        <span class="badge badge-slate mono">NGP ${fmtPct(item.ngp_percentage)}</span>
                        <span class="badge badge-slate mono">Cost ${esc(fmtRMCompact(item.total_cost))}</span>
                        ${item.open_tickets_count > 0 ? `<span class="badge badge-blue">${item.open_tickets_count} Active Ticket(s)</span>` : ''}
                      </div>
                      <div style="font-size:12.5px;color:var(--ink-muted);margin-bottom:8px;">
                        ${esc(item.employee_code)} · ${esc(item.department)} · ${esc(item.role)} · ${esc(item.compensation_type)}
                      </div>
                      <div style="font-size:13px;margin-bottom:6px;">
                        <strong style="color:var(--ink-primary);">Risk Drivers:</strong>
                        <span style="color:${item.risk_level === 'RED' ? 'var(--status-red)' : 'var(--status-amber)'};">${esc(item.risk_factors.join(' · '))}</span>
                      </div>
                      <div style="font-size:13px;color:var(--ink-secondary);">
                        <strong style="color:var(--accent-primary);">Recommended Action:</strong> ${esc(item.recommended_intervention)}
                      </div>
                    </div>
                    <div style="display:flex;flex-direction:column;gap:7px;min-width:155px;">
                      <button class="btn btn-primary btn-sm" data-act="ASSIGN_PIP" data-emp="${esc(item.employee_id)}">Assign 60d PIP</button>
                      <button class="btn btn-secondary btn-sm" data-act="COST_REVIEW" data-emp="${esc(item.employee_id)}">Cost / Mix Review</button>
                      <button class="btn btn-amber btn-sm" data-act="ESCALATE" data-emp="${esc(item.employee_id)}">Escalate</button>
                      <button class="btn btn-danger btn-sm" data-act="RELEASE" data-emp="${esc(item.employee_id)}">Release (HR/Head)</button>
                    </div>
                  </div>
                </div>
              `
              )
              .join('')}
          </div>
        `;
      }
    } else if (activeTab === 'tickets') {
      body.innerHTML = `
        <div class="card">
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Action</th>
                  <th>Owner</th>
                  <th class="right">Baseline ROI</th>
                  <th>Timeline</th>
                  <th>Status</th>
                  <th>Notes</th>
                  <th class="right">Update</th>
                </tr>
              </thead>
              <tbody>
                ${
                  data.tickets.length
                    ? data.tickets
                        .map(
                          (t) => `
                          <tr>
                            <td><a href="#/employees/${esc(t.employee_id)}" style="font-weight:700;color:var(--accent-primary);">${esc(t.employee_name)}</a><div style="font-size:11.5px;color:var(--ink-muted);">${esc(t.department)}</div></td>
                            <td><strong>${esc(t.action_type.replace(/_/g, ' '))}</strong></td>
                            <td>${esc(t.owner_name)}<div style="font-size:11px;color:var(--ink-muted);">${esc(t.owner_role)}</div></td>
                            <td class="right mono">${fmtPct(t.roi_at_creation)}</td>
                            <td class="mono">${t.due_days}d</td>
                            <td>${statusBadge(t.status)}</td>
                            <td style="max-width:280px;font-size:12px;color:var(--ink-secondary);">${esc(t.notes)}</td>
                            <td class="right">
                              ${
                                t.status !== 'COMPLETED'
                                  ? `<button class="btn btn-secondary btn-sm" data-complete-ticket="${esc(t.id)}">Mark Complete</button>`
                                  : `<span style="font-size:12px;color:var(--status-green);font-weight:600;">Closed</span>`
                              }
                            </td>
                          </tr>
                        `
                        )
                        .join('')
                    : `<tr><td colspan="8" style="text-align:center;color:var(--ink-muted);">No interventions logged yet.</td></tr>`
                }
              </tbody>
            </table>
          </div>
        </div>
      `;
    } else {
      body.innerHTML = `
        <div class="card">
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr><th>Timestamp</th><th>Actor</th><th>Role</th><th>Action</th><th>Summary</th></tr>
              </thead>
              <tbody>
                ${auditLogs
                  .map(
                    (l) => `
                    <tr>
                      <td class="mono" style="font-size:12px;white-space:nowrap;">${esc(fmtDate(l.created_at))}</td>
                      <td><strong>${esc(l.actor_name)}</strong></td>
                      <td><span class="badge badge-slate">${esc(l.actor_role)}</span></td>
                      <td class="mono" style="font-size:12px;">${esc(l.action)}</td>
                      <td style="font-size:12.5px;color:var(--ink-secondary);">${esc(l.summary)}</td>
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

    container.querySelectorAll('[data-tab]').forEach((btn) => {
      btn.onclick = () => {
        activeTab = btn.dataset.tab;
        render();
      };
    });

    container.querySelectorAll('[data-act]').forEach((btn) => {
      btn.onclick = () => {
        const emp = data.at_risk_queue.find((q) => q.employee_id === btn.dataset.emp);
        if (emp) {
          openQuickInterventionModal(emp, ctx, btn.dataset.act, () => renderInterventionView(container, ctx));
        }
      };
    });

    container.querySelectorAll('[data-complete-ticket]').forEach((btn) => {
      btn.onclick = async () => {
        try {
          await api.interventions.updateStatus(btn.dataset.completeTicket, {
            status: 'COMPLETED',
            outcome_notes: 'Intervention milestones verified in operational review.',
          });
          showToast('Intervention marked COMPLETED and logged to audit trail.', 'success');
          renderInterventionView(container, ctx);
        } catch (err) {
          showToast(err.message, 'error');
        }
      };
    });
  }

  render();
}

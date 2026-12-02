/**
 * Phase 2 AI-Assisted Data Capture & Statistical Pattern Detection (Sections 12–13).
 * Strictly enforces Design Principle #7: "Do Not Allow AI to Make Decisions" —
 * all extracted records stage in PENDING_VALIDATION until approved by Commercial Operations / Finance.
 */
import { api } from '../utils/api.js';
import { esc, fmtDate, fmtPct, fmtRM, fmtRMCompact, statusBadge } from '../utils/format.js';
import { showToast } from '../components/modal.js';

const PRESET_SAMPLES = [
  {
    label: 'Proposal Sec 12 Email Example',
    source_type: 'EMAIL',
    text: 'Ahmad bin Abdullah has just closed a deal with Axiata Digital worth RM500K with an NGP margin of 30% and 95% collection commitment.',
  },
  {
    label: 'Hospitality Expense Receipt',
    source_type: 'EXPENSE_RECEIPT',
    text: 'Client entertainment & hospitality dinner receipt submitted by Tan Wei Ming for Klang Valley account — RM9,500 hospitality charge.',
  },
  {
    label: 'WhatsApp / Chat Deal Win',
    source_type: 'CHAT',
    text: 'Quick update: Lim Mei Ling signed a Managed Services renewal with Sunway Group worth RM1.2M at 26% NGP margin.',
  },
  {
    label: 'Training Cost Record',
    source_type: 'EXPENSE_RECEIPT',
    text: 'AWS Solutions Architect certification workshop invoice for Mohd Hafiz — RM6,500 training expense.',
  },
];

export async function renderAICaptureView(container, ctx) {
  container.innerHTML = `<div class="loading-state"><div class="spinner"></div>Loading AI-Assisted Capture &amp; Pattern Detection…</div>`;

  const [queue, patterns] = await Promise.all([api.ai.queue(), api.ai.patterns(ctx.period)]);

  const pendingCount = queue.filter((q) => q.status === 'PENDING_VALIDATION').length;
  const hi = patterns.cohort_comparison.high_roi;
  const lo = patterns.cohort_comparison.low_roi;

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">AI-Assisted Capture &amp; Pattern Detection</h1>
        <p class="page-subtitle">Proposal Sections 12–13 · Unstructured deal/expense extraction with <strong>mandatory Human-in-the-Loop validation</strong> &amp; statistical ROI pattern insights</p>
      </div>
      <div class="page-actions">
        <span class="badge ${pendingCount > 0 ? 'badge-amber' : 'badge-green'} mono">${pendingCount} Pending Human Validation</span>
      </div>
    </div>

    <div class="callout callout-teal" style="margin-bottom:18px;">
      <div>
        <strong>Design Principle #7 Guardrail Active:</strong> AI extracts structured JSON and detects duplicate submissions to eliminate manual entry —
        <strong>no financial record is ever modified until Commercial Operations or Finance clicks "Validate &amp; Apply".</strong>
      </div>
    </div>

    <!-- Top Row: Live Extractor + Pending Validation Queue -->
    <div class="grid-asym">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Unstructured Deal &amp; Expense Extractor</h2>
            <p class="card-subtitle">Paste emails, chat messages, commission notes, or expense receipt text (AI Use Cases 1 &amp; 3)</p>
          </div>
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;">
          ${PRESET_SAMPLES.map((p, idx) => `<button type="button" class="btn btn-secondary btn-sm" data-preset="${idx}">${esc(p.label)}</button>`).join('')}
        </div>
        <form id="ai-extract-form" style="display:flex;flex-direction:column;gap:12px;">
          <div class="form-grid-2">
            <div class="field">
              <label>Source Channel</label>
              <select class="select" name="source_type" id="ai-source-type">
                <option value="EMAIL">Email Communication</option>
                <option value="CHAT">Chat / WhatsApp / Slack</option>
                <option value="EXPENSE_RECEIPT">Expense / Hospitality Receipt</option>
                <option value="COMMISSION_SHEET">Commission Calculation Note</option>
              </select>
            </div>
            <div class="field">
              <label>Target Period</label>
              <input class="input mono" value="${esc(ctx.period)}" disabled />
            </div>
          </div>
          <div class="field">
            <label>Raw Unstructured Text *</label>
            <textarea class="textarea" name="raw_text" id="ai-raw-text" rows="4" required placeholder="e.g. Raj Kumar has closed a deal with Maybank worth RM650K with an NGP margin of 28%."></textarea>
          </div>
          <div style="display:flex;justify-content:flex-end;">
            <button type="submit" class="btn btn-primary">Extract Structured JSON → Stage for Validation</button>
          </div>
        </form>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Human Validation Queue</h2>
            <p class="card-subtitle">Approve to apply delta &amp; recalculate ROI, or reject duplicates</p>
          </div>
        </div>
        <div style="display:flex;flex-direction:column;gap:12px;max-height:480px;overflow-y:auto;">
          ${
            queue.length
              ? queue
                  .map(
                    (item) => `
                    <div style="border:1px solid ${item.is_duplicate_suspected ? 'var(--status-amber-border)' : 'var(--border-subtle)'};border-radius:10px;padding:13px;background:${item.status === 'PENDING_VALIDATION' ? '#ffffff' : 'var(--bg-subtle)'};">
                      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;flex-wrap:wrap;">
                        <div style="display:flex;align-items:center;gap:6px;">
                          <span class="badge badge-slate">${esc(item.source_type)}</span>
                          ${statusBadge(item.status)}
                          <span class="badge badge-blue mono">${Number(item.confidence_score).toFixed(0)}% conf</span>
                        </div>
                        <span style="font-size:11px;color:var(--ink-muted);">${esc(fmtDate(item.created_at))}</span>
                      </div>
                      <p style="font-size:12.5px;color:var(--ink-secondary);margin-bottom:8px;font-style:italic;">"${esc(item.raw_text)}"</p>
                      ${
                        item.is_duplicate_suspected
                          ? `<div class="callout callout-amber" style="padding:7px 10px;font-size:11.5px;margin-bottom:8px;"><strong>Duplicate Warning:</strong> ${esc(item.duplicate_reason)}</div>`
                          : ''
                      }
                      <pre class="json-box">${esc(JSON.stringify(item.extracted, null, 2))}</pre>
                      ${
                        item.status === 'PENDING_VALIDATION'
                          ? `<div style="display:flex;gap:8px;justify-content:flex-end;margin-top:10px;">
                               <button class="btn btn-danger btn-sm" data-ai-decision="REJECTED" data-item-id="${esc(item.id)}">Reject</button>
                               <button class="btn btn-primary btn-sm" data-ai-decision="APPROVED" data-item-id="${esc(item.id)}">Validate &amp; Apply to Record</button>
                             </div>`
                          : `<div style="font-size:11.5px;color:var(--ink-muted);margin-top:8px;">Reviewed by <strong>${esc(item.reviewed_by || 'System')}</strong></div>`
                      }
                    </div>
                  `
                  )
                  .join('')
              : `<div class="loading-state" style="padding:24px;">No items in validation queue.</div>`
          }
        </div>
      </div>
    </div>

    <!-- Bottom Row: AI Use Case 2 — Performance Pattern Detection -->
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">Performance Pattern Detection (${esc(ctx.period)} Verified Data)</h2>
          <p class="card-subtitle">AI Use Case 2 · Quantifying empirical drivers separating High-ROI (&ge;200%) vs Low-ROI (&lt;80%) commercial staff</p>
        </div>
      </div>
      <div class="grid-2" style="margin-bottom:14px;">
        <div style="border:1px solid var(--status-green-border);background:var(--status-green-bg);border-radius:10px;padding:14px 16px;">
          <div style="font-size:11.5px;font-weight:700;text-transform:uppercase;color:var(--status-green);">High-ROI Cohort (&ge;200% · n=${hi.count})</div>
          <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:10px;">
            <div><div style="font-size:11px;color:var(--ink-secondary);">Avg ROI</div><strong class="mono" style="font-size:16px;color:var(--status-green);">${fmtPct(hi.avg_roi)}</strong></div>
            <div><div style="font-size:11px;color:var(--ink-secondary);">Avg NGP%</div><strong class="mono" style="font-size:16px;">${fmtPct(hi.avg_ngp_pct)}</strong></div>
            <div><div style="font-size:11px;color:var(--ink-secondary);">Avg Coll%</div><strong class="mono" style="font-size:16px;">${fmtPct(hi.avg_collection_pct)}</strong></div>
            <div><div style="font-size:11px;color:var(--ink-secondary);">Avg Cost</div><strong class="mono" style="font-size:15px;">${esc(fmtRMCompact(hi.avg_total_cost))}</strong></div>
          </div>
        </div>
        <div style="border:1px solid var(--status-red-border);background:var(--status-red-bg);border-radius:10px;padding:14px 16px;">
          <div style="font-size:11.5px;font-weight:700;text-transform:uppercase;color:var(--status-red);">Low-ROI Cohort (&lt;80% · n=${lo.count})</div>
          <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:10px;">
            <div><div style="font-size:11px;color:var(--ink-secondary);">Avg ROI</div><strong class="mono" style="font-size:16px;color:var(--status-red);">${fmtPct(lo.avg_roi)}</strong></div>
            <div><div style="font-size:11px;color:var(--ink-secondary);">Avg NGP%</div><strong class="mono" style="font-size:16px;">${fmtPct(lo.avg_ngp_pct)}</strong></div>
            <div><div style="font-size:11px;color:var(--ink-secondary);">Avg Coll%</div><strong class="mono" style="font-size:16px;">${fmtPct(lo.avg_collection_pct)}</strong></div>
            <div><div style="font-size:11px;color:var(--ink-secondary);">Avg Cost</div><strong class="mono" style="font-size:15px;">${esc(fmtRMCompact(lo.avg_total_cost))}</strong></div>
          </div>
        </div>
      </div>

      <div class="grid-2" style="margin-bottom:0;">
        ${patterns.insights
          .map(
            (ins) => `
            <div class="callout ${ins.severity === 'positive' ? 'callout-green' : ins.severity === 'warning' ? 'callout-amber' : 'callout-teal'}" style="padding:12px 14px;">
              <div>
                <strong>${esc(ins.title)}</strong>
                <div style="font-size:12.5px;margin-top:3px;">${esc(ins.detail)}</div>
              </div>
            </div>
          `
          )
          .join('')}
      </div>
    </div>
  `;

  container.querySelectorAll('[data-preset]').forEach((btn) => {
    btn.onclick = () => {
      const p = PRESET_SAMPLES[Number(btn.dataset.preset)];
      document.getElementById('ai-source-type').value = p.source_type;
      document.getElementById('ai-raw-text').value = p.text;
    };
  });

  document.getElementById('ai-extract-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const source_type = document.getElementById('ai-source-type').value;
    const raw_text = document.getElementById('ai-raw-text').value.trim();
    if (!raw_text) return;
    try {
      const staged = await api.ai.extract({ source_type, raw_text, period: ctx.period });
      showToast(
        staged.is_duplicate_suspected
          ? 'Staged with DUPLICATE warning — verify before approving.'
          : `Extracted (${staged.confidence_score}% confidence) & staged for human validation.`,
        staged.is_duplicate_suspected ? 'info' : 'success'
      );
      renderAICaptureView(container, ctx);
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  container.querySelectorAll('[data-ai-decision]').forEach((btn) => {
    btn.onclick = async () => {
      const decision = btn.dataset.aiDecision;
      const itemId = btn.dataset.itemId;
      try {
        const res = await api.ai.review(itemId, { decision });
        showToast(
          decision === 'APPROVED'
            ? `Validated & applied! Employee ROI updated to ${res.updated_roi}% (${res.updated_risk_level}).`
            : 'Staged extraction rejected — zero financial records modified.',
          decision === 'APPROVED' ? 'success' : 'info'
        );
        renderAICaptureView(container, ctx);
      } catch (err) {
        showToast(err.message, 'error');
      }
    };
  });
}

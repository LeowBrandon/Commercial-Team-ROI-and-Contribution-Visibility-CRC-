/**
 * Currency (RM), percentage, XSS-safe escaping, and crisp inline SVG icon helpers.
 */

export function esc(value) {
  if (value === null || value === undefined) return '';
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function fmtRM(amount) {
  const n = Number(amount || 0);
  const sign = n < 0 ? '-' : '';
  return `${sign}RM ${Math.abs(n).toLocaleString('en-MY', { maximumFractionDigits: 0 })}`;
}

export function fmtRMCompact(amount) {
  const n = Number(amount || 0);
  const abs = Math.abs(n);
  const sign = n < 0 ? '-' : '';
  if (abs >= 1_000_000) return `${sign}RM ${(abs / 1_000_000).toFixed(2)}M`;
  if (abs >= 1_000) return `${sign}RM ${(abs / 1_000).toFixed(0)}K`;
  return `${sign}RM ${abs.toFixed(0)}`;
}

export function fmtPct(val, decimals = 1) {
  return `${Number(val || 0).toFixed(decimals)}%`;
}

export function fmtDate(iso) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString('en-MY', {
      day: '2-digit',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return iso;
  }
}

export function riskBadge(level) {
  const lvl = (level || 'GREEN').toUpperCase();
  if (lvl === 'RED') return `<span class="badge badge-red">RED · Critical</span>`;
  if (lvl === 'AMBER') return `<span class="badge badge-amber">AMBER · Monitor</span>`;
  return `<span class="badge badge-green">GREEN · On Track</span>`;
}

export function statusBadge(status) {
  const s = (status || 'ACTIVE').toUpperCase();
  const map = {
    ACTIVE: 'badge-green',
    CONFIRMED: 'badge-green',
    COMPLETED: 'badge-green',
    APPROVED: 'badge-green',
    PIP: 'badge-amber',
    PENDING_REVIEW: 'badge-amber',
    PENDING_VALIDATION: 'badge-amber',
    IN_PROGRESS: 'badge-blue',
    OPEN: 'badge-blue',
    DISPUTED: 'badge-red',
    RELEASED: 'badge-red',
    REJECTED: 'badge-red',
    REASSIGNED: 'badge-slate',
  };
  const cls = map[s] || 'badge-slate';
  return `<span class="badge ${cls}">${esc(s.replace(/_/g, ' '))}</span>`;
}

export function roiColorClass(roi) {
  const v = Number(roi || 0);
  if (v >= 200) return 'positive';
  if (v >= 80) return 'accent';
  if (v >= 50) return 'warning';
  return 'danger';
}

export const ICONS = {
  pulse: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>`,
  users: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>`,
  split: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 21V9a9 9 0 0 0 9 9"/></svg>`,
  layers: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>`,
  wrench: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>`,
  alert: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>`,
  spark: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.912 5.813a2 2 0 0 0 1.275 1.275L21 12l-5.813 1.912a2 2 0 0 0-1.275 1.275L12 21l-1.912-5.813a2 2 0 0 0-1.275-1.275L3 12l5.813-1.912a2 2 0 0 0 1.275-1.275L12 3z"/></svg>`,
  menu: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="18" x2="21" y2="18"/></svg>`,
};

/**
 * CRC MVP Application Shell, Hash SPA Router, Global State (Period, Basis Toggle, RBAC Role Switcher).
 */
import { api, setToken } from './utils/api.js';
import { esc, ICONS } from './utils/format.js';
import { showToast } from './components/modal.js';

import { renderDashboardView } from './views/dashboardView.js';
import { renderRegisterView } from './views/registerView.js';
import { renderEmployeeDetailView } from './views/employeeDetailView.js';
import { renderAttributionView } from './views/attributionView.js';
import { renderCostVisibilityView } from './views/costVisibilityView.js';
import { renderInterventionView } from './views/interventionView.js';
import { renderExceptionView } from './views/exceptionView.js';
import { renderAICaptureView } from './views/aiCaptureView.js';

const appState = {
  period: '2026-Q4',
  basis: 'ngp', // 'ngp' | 'cash_adjusted'
  departmentFilter: '',
  availablePeriods: ['2026-Q1', '2026-Q2', '2026-Q3', '2026-Q4'],
  allDepartments: ['Enterprise Sales', 'SME Sales', 'Consulting', 'Product Management', 'Sales Support'],
  atRiskCount: 0,
  pendingAI: 0,
  user: null,
  roles: [],
  sidebarOpen: false,
};

const NAV_GROUPS = [
  {
    label: 'Decision Visibility',
    items: [
      { route: '/', label: 'Commercial Health', icon: 'pulse', badgeKey: null },
      { route: '/employees', label: 'Employee Register', icon: 'users', badgeKey: null },
      { route: '/exceptions', label: 'Exception Center', icon: 'alert', badgeKey: 'atRiskCount', badgeTone: 'danger' },
      { route: '/interventions', label: 'Intervention Workbench', icon: 'wrench', badgeKey: 'atRiskCount', badgeTone: 'danger' },
    ],
  },
  {
    label: 'Core Engines (C3 & C4)',
    items: [
      { route: '/attributions', label: 'Attribution Workbench', icon: 'split', badgeKey: null },
      { route: '/costs', label: 'Cost Visibility Engine', icon: 'layers', badgeKey: null },
    ],
  },
  {
    label: 'Phase 2 Automation',
    items: [
      { route: '/ai-capture', label: 'AI Capture & Patterns', icon: 'spark', badgeKey: 'pendingAI', badgeTone: 'warn' },
    ],
  },
];

function parseRoute() {
  const raw = window.location.hash.replace(/^#/, '') || '/';
  const [path] = raw.split('?');
  const empMatch = path.match(/^\/employees\/([^/]+)$/);
  if (empMatch) return { route: '/employees/:id', navKey: '/employees', employeeId: decodeURIComponent(empMatch[1]), title: 'Contribution ROI 360°' };

  const titles = {
    '/': "Today's Commercial Health",
    '/employees': 'Employee Contribution Register',
    '/attributions': 'Attribution Workbench',
    '/costs': 'Cost Visibility Engine',
    '/interventions': 'Intervention Workbench',
    '/exceptions': 'Exception Center',
    '/ai-capture': 'AI Capture & Pattern Detection',
  };
  const valid = titles[path] ? path : '/';
  return { route: valid, navKey: valid, employeeId: null, title: titles[valid] };
}

function renderShell() {
  const current = parseRoute();
  const root = document.getElementById('app');

  root.innerHTML = `
    <div class="app-shell">
      <aside class="sidebar ${appState.sidebarOpen ? 'open' : ''}" id="crc-sidebar">
        <div class="sidebar-brand">
          <div class="brand-mark">CRC</div>
          <div>
            <div class="brand-title">Commercial ROI</div>
            <div class="brand-sub">Contribution Visibility MVP</div>
          </div>
        </div>

        <nav class="sidebar-nav" aria-label="Main navigation">
          ${NAV_GROUPS.map(
            (group) => `
            <div class="nav-section-label">${esc(group.label)}</div>
            ${group.items
              .map((item) => {
                const isActive = current.navKey === item.route;
                const badgeVal = item.badgeKey ? appState[item.badgeKey] : 0;
                return `
                  <a href="#${item.route}" class="nav-item ${isActive ? 'active' : ''}" data-nav-link>
                    <span class="nav-item-left">${ICONS[item.icon]}<span>${esc(item.label)}</span></span>
                    ${badgeVal > 0 ? `<span class="nav-badge ${item.badgeTone || ''}">${badgeVal}</span>` : ''}
                  </a>
                `;
              })
              .join('')}
          `
          ).join('')}
        </nav>

        <div class="sidebar-footer">
          <div class="governance-card-mini">
            <strong>${esc(appState.user?.role_label || 'Head of Commercial Ops')}</strong>
            <span>${esc(appState.user?.authority || 'Local Visibility, Shared Accountability across Finance, HR & Commercial Ops.')}</span>
          </div>
        </div>
      </aside>

      <div class="main-area">
        <header class="topbar">
          <div class="topbar-left">
            <button class="mobile-menu-btn" id="btn-mobile-menu" aria-label="Toggle navigation">${ICONS.menu}</button>
            <div class="topbar-breadcrumb">
              <span>CRC</span>
              <span>/</span>
              <strong>${esc(current.title)}</strong>
            </div>
          </div>

          <div class="topbar-controls">
            <!-- Dual-Basis Formula Switcher (Resolves Proposal Sec 5 vs Sec 7!) -->
            <div class="control-group" role="group" aria-label="ROI Calculation Basis">
              <button class="segmented-btn ${appState.basis === 'ngp' ? 'active' : ''}" data-basis="ngp" title="Standard Proposal NGP Basis: (NGP − Total Cost) / Total Cost">NGP Basis</button>
              <button class="segmented-btn ${appState.basis === 'cash_adjusted' ? 'active' : ''}" data-basis="cash_adjusted" title="Cash-Adjusted Basis: (NGP × Collection% − Total Cost) / Total Cost">Cash-Adjusted</button>
            </div>

            <!-- Quarterly Period Selector -->
            <select id="global-period-select" class="select-pill mono" aria-label="Reporting quarter">
              ${appState.availablePeriods
                .map((p) => `<option value="${esc(p)}" ${appState.period === p ? 'selected' : ''}>${esc(p)}</option>`)
                .join('')}
            </select>

            <!-- Live JWT Stakeholder Role Switcher -->
            <div class="role-pill-wrap" title="Switch governance stakeholder role (issues signed JWT)">
              <span class="role-dot"></span>
              <select id="global-role-select" class="role-select" aria-label="Active stakeholder role">
                ${(appState.roles.length
                  ? appState.roles
                  : [
                      { role: 'COMMERCIAL_OPS', label: 'Head of Commercial Ops' },
                      { role: 'DEPT_HEAD', label: 'Dept Head' },
                      { role: 'FINANCE', label: 'Finance Controller' },
                      { role: 'HR', label: 'HR Partner' },
                      { role: 'ADMIN', label: 'Executive Admin' },
                    ]
                )
                  .map(
                    (r) =>
                      `<option value="${esc(r.role)}" ${appState.user?.role === r.role ? 'selected' : ''}>${esc(r.label || r.role)}</option>`
                  )
                  .join('')}
              </select>
            </div>
          </div>
        </header>

        <main class="workspace-content" id="view-root"></main>
      </div>
    </div>
  `;

  // Wire global shell interactions
  document.getElementById('btn-mobile-menu')?.addEventListener('click', () => {
    appState.sidebarOpen = !appState.sidebarOpen;
    document.getElementById('crc-sidebar')?.classList.toggle('open', appState.sidebarOpen);
  });

  root.querySelectorAll('[data-nav-link]').forEach((a) => {
    a.addEventListener('click', () => {
      appState.sidebarOpen = false;
    });
  });

  root.querySelectorAll('[data-basis]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (appState.basis !== btn.dataset.basis) {
        appState.basis = btn.dataset.basis;
        showToast(
          appState.basis === 'cash_adjusted'
            ? 'Switched to Cash-Adjusted NGP ROI (weighted by actual collection rate).'
            : 'Switched to Standard NGP Contribution ROI.',
          'info'
        );
        renderCurrentRoute();
      }
    });
  });

  document.getElementById('global-period-select')?.addEventListener('change', (e) => {
    appState.period = e.target.value;
    renderCurrentRoute();
  });

  document.getElementById('global-role-select')?.addEventListener('change', async (e) => {
    try {
      const res = await api.auth.demoSwitch(e.target.value);
      setToken(res.access_token);
      appState.user = res.user;
      showToast(`Switched governance view to ${res.user.full_name} (${res.user.role_label})`, 'success');
      renderCurrentRoute();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });
}

async function renderCurrentRoute() {
  renderShell();
  const viewRoot = document.getElementById('view-root');
  const current = parseRoute();

  const ctx = {
    get period() {
      return appState.period;
    },
    get basis() {
      return appState.basis;
    },
    get departmentFilter() {
      return appState.departmentFilter;
    },
    get allDepartments() {
      return appState.allDepartments;
    },
    get user() {
      return appState.user;
    },
    setDepartmentFilter(val) {
      appState.departmentFilter = val;
      renderCurrentRoute();
    },
    syncMeta({ availablePeriods, allDepartments, atRiskCount, pendingAI }) {
      let changed = false;
      if (availablePeriods?.length) appState.availablePeriods = availablePeriods;
      if (allDepartments?.length) appState.allDepartments = allDepartments;
      if (typeof atRiskCount === 'number' && appState.atRiskCount !== atRiskCount) {
        appState.atRiskCount = atRiskCount;
        changed = true;
      }
      if (typeof pendingAI === 'number' && appState.pendingAI !== pendingAI) {
        appState.pendingAI = pendingAI;
        changed = true;
      }
      if (changed) updateSidebarBadges();
    },
  };

  try {
    if (current.route === '/') {
      await renderDashboardView(viewRoot, ctx);
    } else if (current.route === '/employees') {
      await renderRegisterView(viewRoot, ctx);
    } else if (current.route === '/employees/:id') {
      await renderEmployeeDetailView(viewRoot, ctx, current.employeeId);
    } else if (current.route === '/attributions') {
      await renderAttributionView(viewRoot, ctx);
    } else if (current.route === '/costs') {
      await renderCostVisibilityView(viewRoot, ctx);
    } else if (current.route === '/interventions') {
      await renderInterventionView(viewRoot, ctx);
    } else if (current.route === '/exceptions') {
      await renderExceptionView(viewRoot, ctx);
    } else if (current.route === '/ai-capture') {
      await renderAICaptureView(viewRoot, ctx);
    }
  } catch (err) {
    viewRoot.innerHTML = `
      <div class="callout callout-red">
        <div>
          <strong>Unable to load view</strong>
          <div style="margin-top:4px;">${esc(err.message)}</div>
        </div>
        <button class="btn btn-secondary btn-sm" onclick="window.location.reload()">Retry</button>
      </div>
    `;
  }
}

function updateSidebarBadges() {
  const sidebar = document.getElementById('crc-sidebar');
  if (!sidebar) return;
  sidebar.querySelectorAll('a.nav-item').forEach((a) => {
    const href = a.getAttribute('href') || '';
    let badgeVal = 0;
    let tone = '';
    if (href === '#/exceptions' || href === '#/interventions') {
      badgeVal = appState.atRiskCount;
      tone = 'danger';
    } else if (href === '#/ai-capture') {
      badgeVal = appState.pendingAI;
      tone = 'warn';
    }
    const existing = a.querySelector('.nav-badge');
    if (badgeVal > 0) {
      if (existing) existing.textContent = String(badgeVal);
      else a.insertAdjacentHTML('beforeend', `<span class="nav-badge ${tone}">${badgeVal}</span>`);
    } else if (existing) {
      existing.remove();
    }
  });
}

async function bootstrap() {
  try {
    const [me, roles, dash] = await Promise.all([
      api.auth.me(),
      api.auth.roles(),
      api.dashboard.get({ period: appState.period, basis: appState.basis }),
    ]);
    appState.user = me;
    appState.roles = roles;
    appState.availablePeriods = dash.available_periods || appState.availablePeriods;
    appState.allDepartments = dash.all_departments || appState.allDepartments;
    appState.atRiskCount = dash.at_risk_count || 0;
    appState.pendingAI = dash.pending_ai_validations || 0;
  } catch (err) {
    console.warn('Bootstrap notice:', err.message);
  }

  window.addEventListener('hashchange', renderCurrentRoute);
  await renderCurrentRoute();
}

bootstrap();

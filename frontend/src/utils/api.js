/**
 * Lightweight, typed-style Fetch API client with JWT token persistence and structured error handling.
 */

const TOKEN_KEY = 'crc_jwt_token';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request(path, { method = 'GET', body = null, isFormData = false } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;
  if (body && !isFormData) headers['Content-Type'] = 'application/json';

  const res = await fetch(`/api${path}`, {
    method,
    headers,
    body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
  });

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      if (typeof errData.detail === 'string') {
        msg = errData.detail;
      } else if (Array.isArray(errData.detail) && errData.detail.length > 0) {
        msg = errData.detail.map((d) => d.msg || JSON.stringify(d)).join('; ');
      }
    } catch {
      // keep fallback message
    }
    throw new Error(msg);
  }

  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) return res.json();
  return res.text();
}

function qs(params) {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params || {})) {
    if (v !== undefined && v !== null && v !== '') sp.set(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : '';
}

export const api = {
  auth: {
    me: () => request('/auth/me'),
    roles: () => request('/auth/roles'),
    demoSwitch: (role) => request('/auth/demo-switch', { method: 'POST', body: { role } }),
    login: (email, password) => request('/auth/login', { method: 'POST', body: { email, password } }),
  },
  dashboard: {
    get: (params) => request(`/dashboard${qs(params)}`),
    simulate: (body) => request('/dashboard/simulate', { method: 'POST', body }),
  },
  employees: {
    list: (params) => request(`/employees${qs(params)}`),
    detail: (id, params) => request(`/employees/${encodeURIComponent(id)}${qs(params)}`),
    create: (body) => request('/employees', { method: 'POST', body }),
    update: (id, body) => request(`/employees/${encodeURIComponent(id)}`, { method: 'PATCH', body }),
    remove: (id) => request(`/employees/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  },
  attributions: {
    templates: () => request('/attributions/templates'),
    listDeals: (period) => request(`/attributions/deals${qs({ period })}`),
    createDeal: (body) => request('/attributions/deals', { method: 'POST', body }),
    updateSplits: (dealId, body) => request(`/attributions/deals/${encodeURIComponent(dealId)}/splits`, { method: 'PUT', body }),
    sync: (period) => request(`/attributions/sync${qs({ period })}`, { method: 'POST' }),
  },
  costs: {
    visibility: (period) => request(`/costs/visibility${qs({ period })}`),
    createPool: (body) => request('/costs/pools', { method: 'POST', body }),
    deletePool: (id) => request(`/costs/pools/${encodeURIComponent(id)}`, { method: 'DELETE' }),
    allocate: (body) => request('/costs/allocate', { method: 'POST', body }),
  },
  interventions: {
    list: (params) => request(`/interventions${qs(params)}`),
    create: (body) => request('/interventions', { method: 'POST', body }),
    updateStatus: (id, body) => request(`/interventions/${encodeURIComponent(id)}`, { method: 'PATCH', body }),
    auditLogs: (limit = 35) => request(`/audit-logs${qs({ limit })}`),
  },
  exceptions: {
    list: (params) => request(`/exceptions${qs(params)}`),
  },
  imports: {
    upload: (file, defaultPeriod) => {
      const fd = new FormData();
      fd.append('file', file);
      return request(`/imports/upload${qs({ default_period: defaultPeriod })}`, {
        method: 'POST',
        body: fd,
        isFormData: true,
      });
    },
    templateUrl: () => '/api/imports/template.csv',
    exportUrl: (period) => `/api/imports/export.csv${qs({ period })}`,
  },
  ai: {
    extract: (body) => request('/ai/extract', { method: 'POST', body }),
    queue: (status) => request(`/ai/queue${qs({ status })}`),
    review: (id, body) => request(`/ai/queue/${encodeURIComponent(id)}/review`, { method: 'POST', body }),
    patterns: (period) => request(`/ai/patterns${qs({ period })}`),
  },
};

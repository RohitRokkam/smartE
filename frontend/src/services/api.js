const API_BASE = import.meta.env?.VITE_API_BASE_URL || '/api/v1'

export function getAuthHeaders() {
  const token = localStorage.getItem('smarte_access_token')
  const orgId = localStorage.getItem('smarte_org_id')
  const headers = { 'Content-Type': 'application/json' }
  if (token) headers['Authorization'] = `Bearer ${token}`
  if (orgId) headers['X-Organization-Id'] = orgId
  return headers
}

async function request(path, options = {}) {
  const headers = {
    ...getAuthHeaders(),
    ...(options.headers || {}),
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  if (res.status === 401 && !options._retried) {
    const refresh = localStorage.getItem('smarte_refresh_token')
    if (refresh) {
      try {
        const refreshRes = await fetch(`${API_BASE}/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: refresh }),
        })
        if (refreshRes.ok) {
          const data = await refreshRes.json()
          localStorage.setItem('smarte_access_token', data.access_token)
          localStorage.setItem('smarte_refresh_token', data.refresh_token)
          return request(path, { ...options, _retried: true })
        }
      } catch {
        // Fall through to clear auth
      }
    }
    localStorage.removeItem('smarte_access_token')
    localStorage.removeItem('smarte_refresh_token')
    localStorage.removeItem('smarte_org_id')
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('smarte:unauthorized'))
    }
  }

  if (res.status === 204) return null

  const contentType = res.headers.get('content-type') || ''
  if (!res.ok) {
    let message = `Request failed (${res.status})`
    if (contentType.includes('application/json')) {
      const err = await res.json().catch(() => ({}))
      message = err.detail || err.message || message
    }
    throw new Error(typeof message === 'string' ? message : JSON.stringify(message))
  }

  if (contentType.includes('application/json')) {
    return res.json()
  }
  return res.blob()
}

export const api = {
  // Auth
  login: (body) => request('/auth/login', { method: 'POST', body: JSON.stringify(body) }),
  register: (body) => request('/auth/register', { method: 'POST', body: JSON.stringify(body) }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  forgotPassword: (body) => request('/auth/forgot-password', { method: 'POST', body: JSON.stringify(body) }),
  resetPassword: (body) => request('/auth/reset-password', { method: 'POST', body: JSON.stringify(body) }),
  me: () => request('/auth/me'),

  // Users
  updateProfile: (body) => request('/users/profile', { method: 'PUT', body: JSON.stringify(body) }),

  // Organizations & Company Management
  getMyOrgs: () => request('/organizations/mine'),
  getCurrentOrg: () => request('/organizations/current'),
  createOrg: (body) => request('/organizations', { method: 'POST', body: JSON.stringify(body) }),
  updateOrg: (body) => request('/organizations/current', { method: 'PUT', body: JSON.stringify(body) }),
  getOrgAnalytics: () => request('/organizations/analytics'),
  listBuildings: () => request('/organizations/buildings'),
  createBuilding: (body) => request('/organizations/buildings', { method: 'POST', body: JSON.stringify(body) }),
  deleteBuilding: (id) => request(`/organizations/buildings/${id}`, { method: 'DELETE' }),
  listFloors: () => request('/organizations/floors'),
  createFloor: (body) => request('/organizations/floors', { method: 'POST', body: JSON.stringify(body) }),
  listDepartments: () => request('/organizations/departments'),
  createDepartment: (body) => request('/organizations/departments', { method: 'POST', body: JSON.stringify(body) }),
  deleteDepartment: (id) => request(`/organizations/departments/${id}`, { method: 'DELETE' }),
  listRooms: () => request('/organizations/rooms'),
  createRoom: (body) => request('/organizations/rooms', { method: 'POST', body: JSON.stringify(body) }),
  listEmployees: () => request('/organizations/employees'),
  addEmployee: (body) => request('/organizations/employees', { method: 'POST', body: JSON.stringify(body) }),
  updateEmployee: (id, body) => request(`/organizations/employees/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  removeEmployee: (id) => request(`/organizations/employees/${id}`, { method: 'DELETE' }),

  // Appliances
  listAppliances: (category = '') =>
    request(`/appliances${category ? `?category=${encodeURIComponent(category)}` : ''}`),
  getApplianceCategories: () => request('/appliances/categories'),
  createAppliance: (body) => request('/appliances', { method: 'POST', body: JSON.stringify(body) }),
  updateAppliance: (id, body) => request(`/appliances/${id}`, { method: 'PUT', body: JSON.stringify(body) }),
  deleteAppliance: (id) => request(`/appliances/${id}`, { method: 'DELETE' }),

  // Energy Readings & Monitoring
  listReadings: (params = '') => request(`/readings${params ? `?${params}` : ''}`),
  ingestReading: (body) => request('/readings', { method: 'POST', body: JSON.stringify(body) }),
  simulatePulse: () => request('/readings/simulate-pulse', { method: 'POST' }),

  // Analytics & AI Insights
  getDashboard: () => request('/analytics/dashboard'),
  getMonitoring: (granularity = 'daily', source = 'all') =>
    request(`/analytics/monitoring?granularity=${granularity}&source=${source}`),
  getAnomalies: () => request('/analytics/anomalies'),
  getForecast: () => request('/analytics/forecast'),
  getInsights: () => request('/analytics/insights'),

  // AI Multi-Agent Chat
  listConversations: () => request('/agents/conversations'),
  getConversationMessages: (id) => request(`/agents/conversations/${id}/messages`),
  deleteConversation: (id) => request(`/agents/conversations/${id}`, { method: 'DELETE' }),
  chatWithAgents: (body) => request('/agents/chat', { method: 'POST', body: JSON.stringify(body) }),

  // Billing
  getTariff: () => request('/billing/tariff'),
  updateTariff: (body) => request('/billing/tariff', { method: 'PUT', body: JSON.stringify(body) }),
  calculateBill: (body) => request('/billing/calculate', { method: 'POST', body: JSON.stringify(body) }),
  listBills: () => request('/billing/bills'),
  updateBillStatus: (id, status) => request(`/billing/bills/${id}/status?status=${status}`, { method: 'PATCH' }),

  // Alerts & Notifications
  listAlerts: (resolved = null) =>
    request(`/alerts${resolved !== null ? `?is_resolved=${resolved}` : ''}`),
  evaluateAlerts: () => request('/alerts/evaluate', { method: 'POST' }),
  resolveAlert: (id) => request(`/alerts/${id}/resolve`, { method: 'PATCH' }),
  listNotifications: () => request('/notifications'),
  markNotificationRead: (id) => request(`/notifications/${id}/read`, { method: 'PATCH' }),
  markAllNotificationsRead: () => request('/notifications/read-all', { method: 'POST' }),

  // Reports
  listReports: () => request('/reports'),
  generateReport: (body) => request('/reports/generate', { method: 'POST', body: JSON.stringify(body) }),
  downloadReportCsv: (id) => request(`/reports/${id}/export/csv`),
  downloadReportPdf: (id) => request(`/reports/${id}/export/pdf`),

  // Recommendations & Settings
  listRecommendations: () => request('/settings/recommendations'),
  refreshRecommendations: () => request('/settings/recommendations/refresh', { method: 'POST' }),
  updateRecommendationStatus: (id, status) =>
    request(`/settings/recommendations/${id}/status?status=${status}`, { method: 'PATCH' }),
  getSystemCapabilities: () => request('/settings/system'),
  getAuditLogs: () => request('/settings/audit-logs'),
}

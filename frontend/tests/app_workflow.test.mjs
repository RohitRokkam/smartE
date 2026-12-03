import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'

const SRC_DIR = path.resolve(import.meta.dirname, '..', 'src')

test('all 14 required frontend pages exist', () => {
  const expectedPages = [
    'LandingPage.jsx',
    'RegisterPage.jsx',
    'LoginPage.jsx',
    'DashboardPage.jsx',
    'AppliancesPage.jsx',
    'MonitoringPage.jsx',
    'AIInsightsPage.jsx',
    'AIAssistantPage.jsx',
    'BillingPage.jsx',
    'AlertsPage.jsx',
    'ReportsPage.jsx',
    'CompanyPage.jsx',
    'EmployeesPage.jsx',
    'SettingsPage.jsx',
  ]
  for (const page of expectedPages) {
    const fullPath = path.join(SRC_DIR, 'pages', page)
    assert.equal(fs.existsSync(fullPath), true, `Missing page: ${page}`)
  }
})

test('App.jsx wires all 14 required application routes', () => {
  const appSource = fs.readFileSync(path.join(SRC_DIR, 'App.jsx'), 'utf8')
  const expectedRoutes = [
    'path="/"',
    'path="/register"',
    'path="/login"',
    'path="/dashboard"',
    'path="/appliances"',
    'path="/monitoring"',
    'path="/insights"',
    'path="/assistant"',
    'path="/billing"',
    'path="/alerts"',
    'path="/reports"',
    'path="/company"',
    'path="/employees"',
    'path="/settings"',
  ]
  for (const route of expectedRoutes) {
    assert.equal(appSource.includes(route), true, `Missing route in App.jsx: ${route}`)
  }
})

test('api service builds auth and org headers cleanly', async () => {
  const store = new Map([
    ['smarte_access_token', 'jwt-demo-token'],
    ['smarte_org_id', '42'],
  ])
  globalThis.localStorage = {
    getItem: (k) => store.get(k) ?? null,
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  }
  const { getAuthHeaders, api } = await import('../src/services/api.js')
  const headers = getAuthHeaders()
  assert.equal(headers.Authorization, 'Bearer jwt-demo-token')
  assert.equal(headers['X-Organization-Id'], '42')
  assert.equal(typeof api.login, 'function')
  assert.equal(typeof api.chatWithAgents, 'function')
  assert.equal(typeof api.downloadReportPdf, 'function')
})

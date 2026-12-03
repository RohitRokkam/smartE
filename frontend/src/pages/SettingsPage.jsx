import { useEffect, useState } from 'react'
import { Save, Shield, User } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { useToast } from '../context/ToastContext'

export default function SettingsPage() {
  const { user, refreshUser } = useAuth()
  const { theme, setTheme } = useTheme()
  const { addToast } = useToast()

  const [profile, setProfile] = useState({
    full_name: '',
    phone: '',
    currency: 'INR',
    timezone_str: 'Asia/Kolkata',
  })
  const [orgSettings, setOrgSettings] = useState(null)
  const [sysInfo, setSysInfo] = useState(null)

  useEffect(() => {
    if (user) {
      setProfile({
        full_name: user.full_name || '',
        phone: user.phone || '',
        currency: user.currency || 'INR',
        timezone_str: user.timezone_str || 'Asia/Kolkata',
      })
    }
    api.getCurrentOrg().then(setOrgSettings).catch(() => {})
    api.getSystemCapabilities().then(setSysInfo).catch(() => {})
  }, [user])

  const saveProfile = async (e) => {
    e.preventDefault()
    try {
      await api.updateProfile({ ...profile, theme_preference: theme })
      await refreshUser()
      addToast('Profile & preferences saved', 'success')
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const saveOrgBudgets = async (e) => {
    e.preventDefault()
    try {
      const updated = await api.updateOrg({
        name: orgSettings.name,
        monthly_budget_kwh: Number(orgSettings.monthly_budget_kwh),
        monthly_budget_cost: Number(orgSettings.monthly_budget_cost),
      })
      setOrgSettings(updated)
      addToast('Organization budgets updated', 'success')
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Settings &amp; Preferences</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage your profile, theme, organization energy budgets, and AI provider status
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={saveProfile} className="card-surface p-6 space-y-4">
          <h2 className="text-base font-semibold flex items-center gap-2">
            <User className="w-4 h-4 text-emerald-500" />
            Profile &amp; Appearance
          </h2>
          <div>
            <label className="block text-xs font-medium mb-1">Full Name</label>
            <input
              className="input-field"
              value={profile.full_name}
              onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Phone</label>
              <input
                className="input-field"
                value={profile.phone}
                onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Theme</label>
              <select
                className="input-field"
                value={theme}
                onChange={(e) => setTheme(e.target.value)}
              >
                <option value="light">Light Theme</option>
                <option value="dark">Dark Theme</option>
              </select>
            </div>
          </div>
          <button type="submit" className="btn-primary text-xs">
            <Save className="w-3.5 h-3.5" /> Save Profile
          </button>
        </form>

        {orgSettings && (
          <form onSubmit={saveOrgBudgets} className="card-surface p-6 space-y-4">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <Shield className="w-4 h-4 text-teal-500" />
              Energy Budget Thresholds
            </h2>
            <div>
              <label className="block text-xs font-medium mb-1">Workspace Name</label>
              <input
                className="input-field"
                value={orgSettings.name}
                onChange={(e) => setOrgSettings({ ...orgSettings, name: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium mb-1">Monthly Budget (kWh)</label>
                <input
                  type="number"
                  className="input-field"
                  value={orgSettings.monthly_budget_kwh}
                  onChange={(e) => setOrgSettings({ ...orgSettings, monthly_budget_kwh: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Monthly Cost Target ({orgSettings.currency})</label>
                <input
                  type="number"
                  className="input-field"
                  value={orgSettings.monthly_budget_cost}
                  onChange={(e) => setOrgSettings({ ...orgSettings, monthly_budget_cost: e.target.value })}
                />
              </div>
            </div>
            <button type="submit" className="btn-primary text-xs">
              <Save className="w-3.5 h-3.5" /> Save Budget Thresholds
            </button>
          </form>
        )}
      </div>

      {sysInfo && (
        <div className="card-surface p-6">
          <h2 className="text-base font-semibold mb-3">Platform Runtime &amp; AI Configuration</h2>
          <div className="grid sm:grid-cols-4 gap-4 text-xs">
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800">
              <p className="text-slate-500">LLM Provider</p>
              <p className="font-semibold mt-0.5 uppercase">{sysInfo.llm_provider}</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800">
              <p className="text-slate-500">Model</p>
              <p className="font-semibold mt-0.5">{sysInfo.llm_model}</p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800">
              <p className="text-slate-500">AI Mode</p>
              <p className="font-semibold mt-0.5">
                {sysInfo.llm_configured ? 'Live Groq LLM + LangGraph' : 'Deterministic Multi-Agent Fallback'}
              </p>
            </div>
            <div className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800">
              <p className="text-slate-500">Database Engine</p>
              <p className="font-semibold mt-0.5 uppercase">{sysInfo.database_dialect}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

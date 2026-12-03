import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Activity,
  AlertTriangle,
  Bot,
  Flame,
  Gauge,
  Leaf,
  Radio,
  Receipt,
  TrendingDown,
  Zap,
} from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../context/ToastContext'
import StatCard from '../components/StatCard'
import DataSourceBadge from '../components/DataSourceBadge'

export default function DashboardPage() {
  const { addToast } = useToast()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [simulating, setSimulating] = useState(false)
  const [rangeDays, setRangeDays] = useState(30)

  const fetchDashboard = async () => {
    try {
      const res = await api.getDashboard()
      setData(res)
    } catch (err) {
      addToast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDashboard()
  }, [])

  const handleSimulatePulse = async () => {
    setSimulating(true)
    try {
      const res = await api.simulatePulse()
      addToast(`Simulated ${res.inserted} live IoT sensor readings`, 'success')
      await fetchDashboard()
    } catch (err) {
      addToast(err.message, 'error')
    } finally {
      setSimulating(false)
    }
  }

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-10 bg-slate-200 dark:bg-slate-800 rounded-xl w-1/3" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(8)].map((_, i) => (
            <div key={i} className="h-28 bg-slate-200 dark:bg-slate-800 rounded-2xl" />
          ))}
        </div>
      </div>
    )
  }

  if (!data) return null

  const filteredTrend = (data.trend_series || []).slice(-rangeDays)
  const currencyPrefix = data.currency === 'INR' ? '₹' : `${data.currency} `

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3 flex-wrap">
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Smart Energy Dashboard</h1>
            <DataSourceBadge dataSource={data.data_source} />
          </div>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            {data.organization_name} ({data.organization_type}) — Centralized monitoring &amp; efficiency telemetry
          </p>
        </div>
        <div className="flex items-center gap-2.5 flex-wrap">
          <select
            value={rangeDays}
            onChange={(e) => setRangeDays(Number(e.target.value))}
            className="input-field w-auto py-2 text-xs"
          >
            <option value={7}>Last 7 Days</option>
            <option value={14}>Last 14 Days</option>
            <option value={30}>Last 30 Days</option>
          </select>
          <button onClick={handleSimulatePulse} disabled={simulating} className="btn-secondary text-xs py-2">
            <Radio className={`w-3.5 h-3.5 text-teal-500 ${simulating ? 'animate-pulse' : ''}`} />
            {simulating ? 'Sampling...' : 'Simulate Live Reading'}
          </button>
          <Link to="/assistant" className="btn-primary text-xs py-2">
            <Bot className="w-3.5 h-3.5" />
            AI Analysis
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Current Power Draw"
          value={`${data.current_power_kw} kW`}
          subtitle="Latest telemetry interval"
          icon={Zap}
          accent="teal"
        />
        <StatCard
          title="Daily / Weekly Usage"
          value={`${data.daily_usage_kwh} kWh`}
          subtitle={`Weekly: ${data.weekly_usage_kwh} kWh`}
          icon={Activity}
          accent="navy"
        />
        <StatCard
          title="Monthly Consumption"
          value={`${data.monthly_usage_kwh} kWh`}
          subtitle={`Budget: ${data.monthly_budget_kwh} kWh (${data.budget_utilization_percent}%)`}
          icon={Flame}
          accent="emerald"
        />
        <StatCard
          title="Estimated Monthly Bill"
          value={`${currencyPrefix}${data.estimated_bill}`}
          subtitle="Deterministic tariff estimate"
          icon={Receipt}
          accent="amber"
        />
        <StatCard
          title="Potential Monthly Savings"
          value={`${currencyPrefix}${data.estimated_savings_cost}`}
          subtitle={`~${data.estimated_savings_kwh} kWh savable`}
          icon={TrendingDown}
          accent="emerald"
        />
        <StatCard
          title="Carbon Footprint"
          value={`${data.carbon_emissions_kg} kg`}
          subtitle="Estimated CO2e this month"
          icon={Leaf}
          accent="teal"
        />
        <StatCard
          title="Energy Efficiency Score"
          value={`${data.efficiency_score} / 100`}
          subtitle="Budget, peak & equipment rating"
          icon={Gauge}
          accent="navy"
        />
        <StatCard
          title="Active Alerts"
          value={data.active_alerts_count}
          subtitle="Unresolved anomalies / thresholds"
          icon={AlertTriangle}
          accent={data.active_alerts_count > 0 ? 'rose' : 'emerald'}
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card-surface p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">Consumption Trend (kWh)</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Daily electricity usage over selected window</p>
            </div>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={filteredTrend}>
                <defs>
                  <linearGradient id="kwhGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.18} />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} stroke="#64748b" />
                <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #1e293b',
                    borderRadius: '12px',
                    color: '#f8fafc',
                  }}
                />
                <Area type="monotone" dataKey="kwh" name="Energy (kWh)" stroke="#10b981" strokeWidth={2.5} fill="url(#kwhGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">Top Consuming Appliances</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Estimated monthly kWh share</p>
            </div>
            <Link to="/appliances" className="text-xs font-medium text-teal-600 dark:text-teal-400 hover:underline">
              Manage
            </Link>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.top_appliances || []} layout="vertical" margin={{ left: 10, right: 15 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.18} />
                <XAxis type="number" tick={{ fontSize: 11 }} stroke="#64748b" />
                <YAxis type="category" dataKey="name" width={110} tick={{ fontSize: 11 }} stroke="#64748b" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #1e293b',
                    borderRadius: '12px',
                    color: '#f8fafc',
                  }}
                />
                <Bar dataKey="estimated_monthly_kwh" name="Monthly kWh" fill="#14b8a6" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  )
}

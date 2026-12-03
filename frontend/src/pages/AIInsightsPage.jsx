import { useEffect, useState } from 'react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, CheckCircle2, RefreshCw, Sparkles, TrendingUp } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../context/ToastContext'

export default function AIInsightsPage() {
  const { addToast } = useToast()
  const [insights, setInsights] = useState(null)
  const [loading, setLoading] = useState(true)

  const loadInsights = async () => {
    setLoading(true)
    try {
      const res = await api.getInsights()
      setInsights(res)
    } catch (err) {
      addToast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadInsights()
  }, [])

  const updateRecStatus = async (id, status) => {
    try {
      await api.updateRecommendationStatus(id, status)
      addToast(`Recommendation marked as ${status}`, 'success')
      loadInsights()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  if (loading) {
    return <div className="card-surface p-8 text-center text-sm text-slate-500">Running ML forecasting &amp; anomaly analysis...</div>
  }
  if (!insights) return null

  const { forecast, anomalies, recommendations, summary } = insights

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-emerald-500" />
            AI Energy Insights &amp; ML Forecasting
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Scikit-learn demand forecasting, IsolationForest anomaly detection, and prioritized savings actions
          </p>
        </div>
        <button onClick={loadInsights} className="btn-secondary text-xs">
          <RefreshCw className="w-3.5 h-3.5" />
          Re-run AI Analysis
        </button>
      </div>

      {/* Forecast Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card-surface p-5">
          <p className="text-xs uppercase text-slate-500 font-medium">Next 30-Day Forecast</p>
          <p className="text-2xl font-bold mt-1">{forecast.predicted_monthly_kwh} kWh</p>
          <p className="text-xs text-teal-600 dark:text-teal-400 mt-1 flex items-center gap-1">
            <TrendingUp className="w-3.5 h-3.5" /> Trend: {forecast.trend_direction}
          </p>
        </div>
        <div className="card-surface p-5">
          <p className="text-xs uppercase text-slate-500 font-medium">Predicted Next Bill</p>
          <p className="text-2xl font-bold mt-1 text-emerald-600 dark:text-emerald-400">
            {summary.currency === 'INR' ? '₹' : `${summary.currency} `}{forecast.predicted_monthly_bill}
          </p>
          <p className="text-xs text-slate-500 mt-1">
            90% Confidence Band: {forecast.uncertainty_low_kwh} – {forecast.uncertainty_high_kwh} kWh
          </p>
        </div>
        <div className="card-surface p-5">
          <p className="text-xs uppercase text-slate-500 font-medium">Detected Anomalies (30d)</p>
          <p className="text-2xl font-bold mt-1 text-amber-600 dark:text-amber-400">{anomalies.anomaly_count}</p>
          <p className="text-xs text-slate-500 mt-1">Baseline average draw: {anomalies.baseline_mean_kw} kW</p>
        </div>
      </div>

      {/* 14-day Forecast Chart */}
      <div className="card-surface p-6">
        <h2 className="text-base font-semibold mb-1">14-Day Demand Prediction with Uncertainty Bounds</h2>
        <p className="text-xs text-slate-500 mb-4">Expected daily kWh with 90% upper/lower prediction interval</p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={forecast.daily_forecast || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.18} />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="#64748b" />
              <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0f172a',
                  border: '1px solid #1e293b',
                  borderRadius: '12px',
                  color: '#f8fafc',
                }}
              />
              <Line type="monotone" dataKey="upper_kwh" name="Upper Bound (kWh)" stroke="#94a3b8" strokeDasharray="4 4" dot={false} />
              <Line type="monotone" dataKey="predicted_kwh" name="Predicted (kWh)" stroke="#10b981" strokeWidth={2.5} />
              <Line type="monotone" dataKey="lower_kwh" name="Lower Bound (kWh)" stroke="#94a3b8" strokeDasharray="4 4" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Anomalies & Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-6 space-y-4">
          <h3 className="font-semibold text-base flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-500" />
            ML Anomaly Detection Log
          </h3>
          {(anomalies.anomalies || []).length === 0 ? (
            <p className="text-sm text-slate-500">No unusual load spikes detected.</p>
          ) : (
            <div className="space-y-3">
              {anomalies.anomalies.map((a, idx) => (
                <div key={idx} className="p-3.5 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800">
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="font-semibold text-slate-900 dark:text-white">{a.appliance_name}</span>
                    <span className={`px-2 py-0.5 rounded-full font-semibold uppercase text-[10px] ${
                      a.severity === 'critical' ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300' : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                    }`}>
                      {a.severity}
                    </span>
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-400">{a.reason}</p>
                  <p className="text-[11px] text-slate-400 mt-1">{new Date(a.recorded_at).toLocaleString()}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card-surface p-6 space-y-4">
          <h3 className="font-semibold text-base flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
            Personalized Energy-Saving Recommendations
          </h3>
          <div className="space-y-3">
            {(recommendations || []).map((r) => (
              <div key={r.id} className="p-4 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-slate-900 dark:text-white">{r.title}</span>
                  <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                    r.priority === 'high' ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300' : 'bg-teal-100 text-teal-700 dark:bg-teal-950 dark:text-teal-300'
                  }`}>
                    {r.priority}
                  </span>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1.5">{r.description}</p>
                <div className="flex items-center justify-between mt-3 pt-2 border-t border-slate-200/70 dark:border-slate-800 text-xs">
                  <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                    Est. Save: {r.estimated_monthly_kwh_savings} kWh ({summary.currency === 'INR' ? '₹' : `${summary.currency} `}{r.estimated_monthly_cost_savings}/mo)
                  </span>
                  {r.status === 'active' ? (
                    <div className="flex gap-2">
                      <button
                        onClick={() => updateRecStatus(r.id, 'implemented')}
                        className="text-emerald-600 hover:underline font-medium"
                      >
                        Mark Done
                      </button>
                      <button
                        onClick={() => updateRecStatus(r.id, 'dismissed')}
                        className="text-slate-400 hover:underline"
                      >
                        Dismiss
                      </button>
                    </div>
                  ) : (
                    <span className="capitalize text-slate-500">{r.status}</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

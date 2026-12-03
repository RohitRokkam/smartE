import { useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Activity, Cpu, Plus, Radio } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../context/ToastContext'
import Modal from '../components/Modal'

const GRANULARITIES = [
  { key: 'hourly', label: 'Hourly' },
  { key: 'daily', label: 'Daily' },
  { key: 'weekly', label: 'Weekly' },
  { key: 'monthly', label: 'Monthly' },
  { key: 'yearly', label: 'Yearly' },
]

export default function MonitoringPage() {
  const { addToast } = useToast()
  const [granularity, setGranularity] = useState('daily')
  const [source, setSource] = useState('all')
  const [monitoring, setMonitoring] = useState(null)
  const [readings, setReadings] = useState([])
  const [appliances, setAppliances] = useState([])
  const [loading, setLoading] = useState(true)
  const [sensorModal, setSensorModal] = useState(false)
  const [sensorForm, setSensorForm] = useState({
    appliance_id: '',
    power_kw: 1.4,
    energy_kwh: 1.4,
    source_type: 'smart_meter',
    sensor_id: 'METER-001',
    is_simulated: false,
  })

  const loadMonitoring = async () => {
    setLoading(true)
    try {
      const [mon, rds, apps] = await Promise.all([
        api.getMonitoring(granularity, source),
        api.listReadings(`limit=25${source === 'simulated' ? '&is_simulated=true' : source === 'real' ? '&is_simulated=false' : ''}`),
        api.listAppliances(),
      ])
      setMonitoring(mon)
      setReadings(rds)
      setAppliances(apps)
    } catch (err) {
      addToast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadMonitoring()
  }, [granularity, source])

  const handleIngestSensor = async (e) => {
    e.preventDefault()
    try {
      await api.ingestReading({
        ...sensorForm,
        appliance_id: sensorForm.appliance_id ? Number(sensorForm.appliance_id) : null,
        power_kw: Number(sensorForm.power_kw),
        energy_kwh: Number(sensorForm.energy_kwh),
      })
      addToast('Smart meter reading ingested', 'success')
      setSensorModal(false)
      loadMonitoring()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Energy Monitoring</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Historical telemetry, peak demand windows, and simulated vs. smart-meter ingestion
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={source}
            onChange={(e) => setSource(e.target.value)}
            className="input-field w-auto py-2 text-xs"
          >
            <option value="all">All Sources (Simulated + Real)</option>
            <option value="simulated">Simulated IoT Only</option>
            <option value="real">Live Smart Meters Only</option>
          </select>
          <button onClick={() => setSensorModal(true)} className="btn-primary text-xs py-2">
            <Plus className="w-3.5 h-3.5" />
            Ingest Smart Meter Reading
          </button>
        </div>
      </div>

      {/* Granularity Tabs */}
      <div className="flex flex-wrap gap-2">
        {GRANULARITIES.map((g) => (
          <button
            key={g.key}
            onClick={() => setGranularity(g.key)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold transition ${
              granularity === g.key
                ? 'bg-emerald-600 text-white'
                : 'bg-white dark:bg-navy-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800'
            }`}
          >
            {g.label}
          </button>
        ))}
      </div>

      {monitoring && (
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
          <div className="card-surface p-4">
            <p className="text-xs text-slate-500 dark:text-slate-400">Total in Window</p>
            <p className="text-xl font-bold mt-1">{monitoring.total_kwh} kWh</p>
          </div>
          <div className="card-surface p-4">
            <p className="text-xs text-slate-500 dark:text-slate-400">Average / Period</p>
            <p className="text-xl font-bold mt-1">{monitoring.average_kwh} kWh</p>
          </div>
          <div className="card-surface p-4">
            <p className="text-xs text-slate-500 dark:text-slate-400">Peak Period</p>
            <p className="text-xl font-bold mt-1 text-amber-600 dark:text-amber-400">
              {monitoring.peak_period ? `${monitoring.peak_period.total_kwh} kWh` : '—'}
            </p>
            <p className="text-[11px] text-slate-400">{monitoring.peak_period?.label}</p>
          </div>
          <div className="card-surface p-4">
            <p className="text-xs text-slate-500 dark:text-slate-400">Telemetry Mix</p>
            <p className="text-sm font-semibold mt-1">
              {monitoring.simulated_points} Simulated / {monitoring.real_points} Real
            </p>
          </div>
        </div>
      )}

      <div className="card-surface p-6">
        <h2 className="text-base font-semibold mb-4 capitalize">{granularity} Energy Consumption (kWh)</h2>
        <div className="h-72">
          {loading ? (
            <div className="h-full flex items-center justify-center text-sm text-slate-500">Loading telemetry...</div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monitoring?.series || []}>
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
                <Bar dataKey="total_kwh" name="Consumption (kWh)" fill="#0d9488" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Recent Telemetry Log */}
      <div className="card-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <h3 className="font-semibold text-sm">Recent Telemetry Stream</h3>
          <span className="text-xs text-slate-500">Simulated vs. Actual Sensor Flagged</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 dark:bg-navy-950 text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Power (kW)</th>
                <th className="px-4 py-3">Energy (kWh)</th>
                <th className="px-4 py-3">Voltage / PF</th>
                <th className="px-4 py-3">Window</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {readings.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-2.5 font-mono">{new Date(r.recorded_at).toLocaleString()}</td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-medium ${
                        r.is_simulated
                          ? 'bg-teal-100 text-teal-800 dark:bg-teal-950 dark:text-teal-300'
                          : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                      }`}
                    >
                      {r.is_simulated ? <Cpu className="w-3 h-3" /> : <Radio className="w-3 h-3" />}
                      {r.is_simulated ? 'Simulated IoT' : r.source_type}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 font-semibold">{r.power_kw} kW</td>
                  <td className="px-4 py-2.5">{r.energy_kwh} kWh</td>
                  <td className="px-4 py-2.5">{r.voltage}V · PF {r.power_factor}</td>
                  <td className="px-4 py-2.5">
                    {r.is_peak_hour ? (
                      <span className="text-amber-600 dark:text-amber-400 font-semibold">Peak</span>
                    ) : (
                      <span className="text-slate-500">Off-Peak</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <Modal open={sensorModal} onClose={() => setSensorModal(false)} title="Ingest Smart Meter / IoT Reading">
        <form onSubmit={handleIngestSensor} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Appliance (Optional)</label>
            <select
              className="input-field"
              value={sensorForm.appliance_id}
              onChange={(e) => setSensorForm({ ...sensorForm, appliance_id: e.target.value })}
            >
              <option value="">Facility Aggregate Meter</option>
              {appliances.map((a) => (
                <option key={a.id} value={a.id}>{a.name}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Power (kW)</label>
              <input
                type="number"
                step="0.01"
                required
                className="input-field"
                value={sensorForm.power_kw}
                onChange={(e) => setSensorForm({ ...sensorForm, power_kw: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Energy (kWh)</label>
              <input
                type="number"
                step="0.01"
                required
                className="input-field"
                value={sensorForm.energy_kwh}
                onChange={(e) => setSensorForm({ ...sensorForm, energy_kwh: e.target.value })}
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Source Type</label>
              <select
                className="input-field"
                value={sensorForm.source_type}
                onChange={(e) =>
                  setSensorForm({
                    ...sensorForm,
                    source_type: e.target.value,
                    is_simulated: e.target.value === 'simulated_iot',
                  })
                }
              >
                <option value="smart_meter">Smart Meter (Live)</option>
                <option value="mqtt_sensor">MQTT Sensor (Live)</option>
                <option value="simulated_iot">Simulated IoT</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Sensor ID</label>
              <input
                type="text"
                className="input-field"
                value={sensorForm.sensor_id}
                onChange={(e) => setSensorForm({ ...sensorForm, sensor_id: e.target.value })}
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setSensorModal(false)} className="btn-secondary">Cancel</button>
            <button type="submit" className="btn-primary">Submit Reading</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

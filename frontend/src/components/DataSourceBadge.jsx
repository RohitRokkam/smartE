import { Activity, Cpu } from 'lucide-react'

export default function DataSourceBadge({ dataSource }) {
  const isSim = dataSource?.has_simulated ?? true
  const hasReal = dataSource?.has_real_sensors ?? false

  return (
    <span
      title="Clearly distinguishes simulated IoT telemetry from live hardware meters"
      className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium border ${
        hasReal && !isSim
          ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800'
          : 'bg-teal-50 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 border-teal-200 dark:border-teal-800'
      }`}
    >
      {hasReal && !isSim ? <Activity className="w-3.5 h-3.5" /> : <Cpu className="w-3.5 h-3.5" />}
      {dataSource?.label || 'Simulated IoT Telemetry'}
    </span>
  )
}

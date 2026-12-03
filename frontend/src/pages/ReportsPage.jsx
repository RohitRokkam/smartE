import { useEffect, useState } from 'react'
import { Download, FileBarChart2, FileSpreadsheet, Plus } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../context/ToastContext'

const REPORT_TYPES = [
  { value: 'daily', label: 'Daily Report' },
  { value: 'weekly', label: 'Weekly Report' },
  { value: 'monthly', label: 'Monthly Report' },
  { value: 'yearly', label: 'Yearly Report' },
  { value: 'appliance', label: 'Appliance Report' },
  { value: 'department', label: 'Department Report' },
  { value: 'company', label: 'Company Report' },
  { value: 'savings', label: 'Energy-Saving Report' },
]

export default function ReportsPage() {
  const { addToast } = useToast()
  const [reports, setReports] = useState([])
  const [reportType, setReportType] = useState('monthly')
  const [generating, setGenerating] = useState(false)

  const loadReports = async () => {
    try {
      setReports(await api.listReports())
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  useEffect(() => {
    loadReports()
  }, [])

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      await api.generateReport({ report_type: reportType })
      addToast(`Generated ${reportType} report`, 'success')
      loadReports()
    } catch (err) {
      addToast(err.message, 'error')
    } finally {
      setGenerating(false)
    }
  }

  const triggerDownload = (blob, filename) => {
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
  }

  const handleExport = async (id, fmt) => {
    try {
      const blob = fmt === 'csv' ? await api.downloadReportCsv(id) : await api.downloadReportPdf(id)
      triggerDownload(blob, `smart-energy-report-${id}.${fmt}`)
      addToast(`Exported ${fmt.toUpperCase()} report`, 'success')
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Reports &amp; Exports</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Generate daily, weekly, monthly, yearly, appliance, department, company, and savings reports
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={reportType}
            onChange={(e) => setReportType(e.target.value)}
            className="input-field w-auto py-2 text-xs"
          >
            {REPORT_TYPES.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
          <button onClick={handleGenerate} disabled={generating} className="btn-primary text-xs">
            <Plus className="w-4 h-4" />
            {generating ? 'Generating...' : 'Generate Report'}
          </button>
        </div>
      </div>

      <div className="grid gap-4">
        {reports.map((r) => {
          let parsed = {}
          try {
            parsed = JSON.parse(r.summary_json)
          } catch {
            parsed = {}
          }
          const metrics = parsed.metrics || parsed
          return (
            <div key={r.id} className="card-surface p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="flex items-start gap-3.5">
                <div className="w-10 h-10 rounded-xl bg-teal-500/10 text-teal-600 dark:text-teal-400 flex items-center justify-center shrink-0">
                  <FileBarChart2 className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-semibold text-sm text-slate-900 dark:text-white">{r.title}</h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    Type: <span className="uppercase font-medium">{r.report_type}</span> · Period: {r.period_label} · Created{' '}
                    {new Date(r.created_at).toLocaleString()}
                  </p>
                  <div className="flex flex-wrap gap-4 mt-2 text-xs text-slate-600 dark:text-slate-300">
                    <span>Monthly Usage: <strong>{metrics.monthly_usage_kwh ?? metrics.total_kwh ?? '—'} kWh</strong></span>
                    <span>Est. Bill: <strong>₹{metrics.estimated_bill ?? '—'}</strong></span>
                    <span>Efficiency: <strong>{metrics.efficiency_score ?? '—'}/100</strong></span>
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <button onClick={() => handleExport(r.id, 'csv')} className="btn-secondary text-xs py-2">
                  <FileSpreadsheet className="w-3.5 h-3.5" />
                  Export CSV
                </button>
                <button onClick={() => handleExport(r.id, 'pdf')} className="btn-primary text-xs py-2">
                  <Download className="w-3.5 h-3.5" />
                  Export PDF
                </button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

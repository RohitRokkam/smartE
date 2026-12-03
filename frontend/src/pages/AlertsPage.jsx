import { useEffect, useState } from 'react'
import { AlertTriangle, Bell, CheckCircle2, RefreshCw } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../context/ToastContext'

export default function AlertsPage() {
  const { addToast } = useToast()
  const [alerts, setAlerts] = useState([])
  const [notifications, setNotifications] = useState([])
  const [loading, setLoading] = useState(true)

  const loadData = async () => {
    setLoading(true)
    try {
      const [al, no] = await Promise.all([api.listAlerts(), api.listNotifications()])
      setAlerts(al)
      setNotifications(no)
    } catch (err) {
      addToast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleEvaluate = async () => {
    try {
      const created = await api.evaluateAlerts()
      addToast(`Scan complete: ${created.length} new alert(s) triggered`, 'info')
      loadData()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleResolve = async (id) => {
    try {
      await api.resolveAlert(id)
      addToast('Alert resolved', 'success')
      loadData()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleMarkAllRead = async () => {
    try {
      await api.markAllNotificationsRead()
      addToast('All notifications marked read', 'success')
      loadData()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Alerts &amp; Notifications</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Automated detection for anomalies, budget overruns, peak spikes, and high bills
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={handleEvaluate} className="btn-primary text-xs">
            <RefreshCw className="w-3.5 h-3.5" />
            Run Alert Scan
          </button>
          <button onClick={handleMarkAllRead} className="btn-secondary text-xs">
            Mark Notifications Read
          </button>
        </div>
      </div>

      {loading ? (
        <div className="card-surface p-8 text-center text-sm text-slate-500">Loading alerts...</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="card-surface p-6 space-y-4">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-500" />
              System Alerts ({alerts.length})
            </h2>
            <div className="space-y-3">
              {alerts.map((a) => (
                <div key={a.id} className="p-4 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-bold uppercase mb-1 ${
                        a.severity === 'critical'
                          ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                          : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                      }`}>
                        {a.severity} · {a.alert_type}
                      </span>
                      <h3 className="text-sm font-semibold">{a.title}</h3>
                    </div>
                    {a.is_resolved ? (
                      <span className="text-xs text-emerald-600 font-medium inline-flex items-center gap-1">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Resolved
                      </span>
                    ) : (
                      <button onClick={() => handleResolve(a.id)} className="btn-secondary text-xs py-1 px-2.5">
                        Resolve
                      </button>
                    )}
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-400 mt-1.5">{a.message}</p>
                  <p className="text-[11px] text-slate-400 mt-2">{new Date(a.created_at).toLocaleString()}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="card-surface p-6 space-y-4">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <Bell className="w-4 h-4 text-teal-500" />
              Notification Feed ({notifications.filter((n) => !n.is_read).length} unread)
            </h2>
            <div className="space-y-3">
              {notifications.map((n) => (
                <div
                  key={n.id}
                  onClick={() => !n.is_read && api.markNotificationRead(n.id).then(loadData)}
                  className={`p-4 rounded-xl border cursor-pointer transition ${
                    n.is_read
                      ? 'bg-white dark:bg-navy-900 border-slate-200 dark:border-slate-800 opacity-75'
                      : 'bg-teal-50/50 dark:bg-teal-950/30 border-teal-200 dark:border-teal-800'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold">{n.title}</h3>
                    {!n.is_read && <span className="w-2 h-2 rounded-full bg-teal-500" />}
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">{n.body}</p>
                  <p className="text-[11px] text-slate-400 mt-1.5">{new Date(n.created_at).toLocaleString()}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

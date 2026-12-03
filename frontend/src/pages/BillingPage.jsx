import { useEffect, useState } from 'react'
import { Calculator, CheckCircle2, Receipt, Save } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../context/ToastContext'

export default function BillingPage() {
  const { addToast } = useToast()
  const [tariff, setTariff] = useState(null)
  const [bills, setBills] = useState([])
  const [calcInput, setCalcInput] = useState({ total_kwh: 750, peak_kwh: 240, save_bill: false })
  const [calcResult, setCalcResult] = useState(null)
  const [loading, setLoading] = useState(true)

  const loadBilling = async () => {
    setLoading(true)
    try {
      const [t, b] = await Promise.all([api.getTariff(), api.listBills()])
      setTariff(t)
      setBills(b)
      const initialCalc = await api.calculateBill({ total_kwh: 750, peak_kwh: 240, save_bill: false })
      setCalcResult(initialCalc)
    } catch (err) {
      addToast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadBilling()
  }, [])

  const handleTariffSave = async (e) => {
    e.preventDefault()
    try {
      const updated = await api.updateTariff({
        name: tariff.name,
        rate_per_kwh: Number(tariff.rate_per_kwh),
        peak_rate_per_kwh: Number(tariff.peak_rate_per_kwh),
        fixed_monthly_charge: Number(tariff.fixed_monthly_charge),
        tax_percent: Number(tariff.tax_percent),
        additional_charges: Number(tariff.additional_charges),
        currency: tariff.currency,
      })
      setTariff(updated)
      addToast('Tariff configuration saved', 'success')
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleCalculate = async (save = false) => {
    try {
      const res = await api.calculateBill({
        total_kwh: Number(calcInput.total_kwh),
        peak_kwh: Number(calcInput.peak_kwh),
        save_bill: save,
      })
      setCalcResult(res)
      if (save) {
        addToast('Calculated bill saved to history', 'success')
        const b = await api.listBills()
        setBills(b)
      }
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleMarkPaid = async (id) => {
    try {
      await api.updateBillStatus(id, 'paid')
      addToast('Bill marked as paid', 'success')
      setBills(await api.listBills())
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  if (loading) return <div className="card-surface p-8 text-center text-sm text-slate-500">Loading billing engine...</div>

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Electricity Billing &amp; Tariff Calculator</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Deterministic bill calculation, time-of-use tariff settings, and billing period comparison
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Calculator */}
        <div className="card-surface p-6 space-y-4">
          <h2 className="text-base font-semibold flex items-center gap-2">
            <Calculator className="w-4 h-4 text-emerald-500" />
            Deterministic Bill Calculator
          </h2>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Total Units (kWh)</label>
              <input
                type="number"
                className="input-field"
                value={calcInput.total_kwh}
                onChange={(e) => setCalcInput({ ...calcInput, total_kwh: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Peak-Hour Units (kWh)</label>
              <input
                type="number"
                className="input-field"
                value={calcInput.peak_kwh}
                onChange={(e) => setCalcInput({ ...calcInput, peak_kwh: e.target.value })}
              />
            </div>
          </div>
          <div className="flex gap-2">
            <button onClick={() => handleCalculate(false)} className="btn-secondary text-xs">
              Calculate Preview
            </button>
            <button onClick={() => handleCalculate(true)} className="btn-primary text-xs">
              <Save className="w-3.5 h-3.5" />
              Calculate &amp; Save Bill
            </button>
          </div>

          {calcResult && (
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800 space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-500">Energy Charge ({calcResult.off_peak_kwh} off-peak / {calcResult.peak_kwh} peak kWh)</span>
                <span className="font-medium">{calcResult.currency === 'INR' ? '₹' : `${calcResult.currency} `}{calcResult.energy_charge}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Fixed Monthly Charge</span>
                <span className="font-medium">{calcResult.currency === 'INR' ? '₹' : `${calcResult.currency} `}{calcResult.fixed_charge}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Additional Charges</span>
                <span className="font-medium">{calcResult.currency === 'INR' ? '₹' : `${calcResult.currency} `}{calcResult.additional_charges}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Tax</span>
                <span className="font-medium">{calcResult.currency === 'INR' ? '₹' : `${calcResult.currency} `}{calcResult.tax_amount}</span>
              </div>
              <div className="flex justify-between pt-2 border-t border-slate-200 dark:border-slate-800 text-base font-bold text-emerald-600 dark:text-emerald-400">
                <span>Estimated Total</span>
                <span>{calcResult.currency === 'INR' ? '₹' : `${calcResult.currency} `}{calcResult.total_amount}</span>
              </div>
              {calcResult.delta_amount !== null && (
                <p className="text-xs text-slate-500">
                  vs. Previous Bill ({calcResult.currency === 'INR' ? '₹' : `${calcResult.currency} `}{calcResult.previous_bill_amount}):{' '}
                  <strong className={calcResult.delta_amount > 0 ? 'text-rose-500' : 'text-emerald-500'}>
                    {calcResult.delta_amount > 0 ? '+' : ''}{calcResult.delta_amount} ({calcResult.delta_percent}%)
                  </strong>
                </p>
              )}
            </div>
          )}
        </div>

        {/* Tariff Form */}
        {tariff && (
          <form onSubmit={handleTariffSave} className="card-surface p-6 space-y-4">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <Receipt className="w-4 h-4 text-teal-500" />
              Active Tariff Configuration
            </h2>
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <label className="block text-xs font-medium mb-1">Tariff Plan Name</label>
                <input
                  type="text"
                  className="input-field"
                  value={tariff.name}
                  onChange={(e) => setTariff({ ...tariff, name: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Standard Rate (/kWh)</label>
                <input
                  type="number"
                  step="0.001"
                  className="input-field"
                  value={tariff.rate_per_kwh}
                  onChange={(e) => setTariff({ ...tariff, rate_per_kwh: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Peak Rate (/kWh)</label>
                <input
                  type="number"
                  step="0.001"
                  className="input-field"
                  value={tariff.peak_rate_per_kwh}
                  onChange={(e) => setTariff({ ...tariff, peak_rate_per_kwh: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Fixed Charge</label>
                <input
                  type="number"
                  step="0.1"
                  className="input-field"
                  value={tariff.fixed_monthly_charge}
                  onChange={(e) => setTariff({ ...tariff, fixed_monthly_charge: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Additional Charges</label>
                <input
                  type="number"
                  step="0.1"
                  className="input-field"
                  value={tariff.additional_charges}
                  onChange={(e) => setTariff({ ...tariff, additional_charges: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Tax (%)</label>
                <input
                  type="number"
                  step="0.1"
                  className="input-field"
                  value={tariff.tax_percent}
                  onChange={(e) => setTariff({ ...tariff, tax_percent: e.target.value })}
                />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Currency</label>
                <input
                  type="text"
                  className="input-field"
                  value={tariff.currency}
                  onChange={(e) => setTariff({ ...tariff, currency: e.target.value })}
                />
              </div>
            </div>
            <button type="submit" className="btn-primary text-xs">
              Save Tariff Settings
            </button>
          </form>
        )}
      </div>

      {/* Bill History */}
      <div className="card-surface overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800">
          <h3 className="font-semibold text-sm">Billing History &amp; Estimates</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 dark:bg-navy-950 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-5 py-3">Month</th>
                <th className="px-5 py-3">Total kWh</th>
                <th className="px-5 py-3">Energy Charge</th>
                <th className="px-5 py-3">Fixed + Addl + Tax</th>
                <th className="px-5 py-3">Total Amount</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {bills.map((b) => (
                <tr key={b.id}>
                  <td className="px-5 py-3 font-mono font-medium">{b.billing_month}</td>
                  <td className="px-5 py-3">{b.total_kwh} kWh</td>
                  <td className="px-5 py-3">₹{b.energy_charge}</td>
                  <td className="px-5 py-3 text-xs text-slate-500">
                    ₹{(b.fixed_charge + b.additional_charges + b.tax_amount).toFixed(2)}
                  </td>
                  <td className="px-5 py-3 font-bold">₹{b.total_amount}</td>
                  <td className="px-5 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-semibold capitalize ${
                      b.status === 'paid'
                        ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                        : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                    }`}>
                      {b.status}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-right">
                    {b.status !== 'paid' && (
                      <button onClick={() => handleMarkPaid(b.id)} className="text-xs text-emerald-600 hover:underline inline-flex items-center gap-1">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Mark Paid
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

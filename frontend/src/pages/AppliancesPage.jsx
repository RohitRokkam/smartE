import { useEffect, useState } from 'react'
import { Cpu, Edit2, Plus, Trash2 } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../context/ToastContext'
import Modal from '../components/Modal'
import EmptyState from '../components/EmptyState'

const INITIAL_FORM = {
  name: '',
  category: 'Air conditioners',
  rated_power_watts: 1500,
  daily_operating_hours: 6,
  efficiency_rating: 'B',
  standby_watts: 3,
  is_active: true,
}

export default function AppliancesPage() {
  const { addToast } = useToast()
  const [appliances, setAppliances] = useState([])
  const [categories, setCategories] = useState([])
  const [selectedCategory, setSelectedCategory] = useState('')
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(INITIAL_FORM)

  const loadData = async (cat = selectedCategory) => {
    setLoading(true)
    try {
      const [apps, cats] = await Promise.all([
        api.listAppliances(cat),
        api.getApplianceCategories(),
      ])
      setAppliances(apps)
      setCategories(cats.categories || [])
    } catch (err) {
      addToast(err.message, 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [selectedCategory])

  const openAdd = () => {
    setEditingId(null)
    setForm(INITIAL_FORM)
    setModalOpen(true)
  }

  const openEdit = (app) => {
    setEditingId(app.id)
    setForm({
      name: app.name,
      category: app.category,
      rated_power_watts: app.rated_power_watts,
      daily_operating_hours: app.daily_operating_hours,
      efficiency_rating: app.efficiency_rating,
      standby_watts: app.standby_watts,
      is_active: app.is_active,
    })
    setModalOpen(true)
  }

  const handleSave = async (e) => {
    e.preventDefault()
    try {
      const payload = {
        ...form,
        rated_power_watts: Number(form.rated_power_watts),
        daily_operating_hours: Number(form.daily_operating_hours),
        standby_watts: Number(form.standby_watts),
      }
      if (editingId) {
        await api.updateAppliance(editingId, payload)
        addToast('Appliance updated', 'success')
      } else {
        await api.createAppliance(payload)
        addToast('Appliance added', 'success')
      }
      setModalOpen(false)
      loadData()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleDelete = async (id) => {
    try {
      await api.deleteAppliance(id)
      addToast('Appliance removed', 'success')
      loadData()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Appliance Management</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Configure rated power, operating hours, standby draw, and compare efficiency
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="input-field w-auto py-2 text-xs"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <button onClick={openAdd} className="btn-primary text-xs py-2.5">
            <Plus className="w-4 h-4" />
            Add Appliance
          </button>
        </div>
      </div>

      {loading ? (
        <div className="card-surface p-8 text-center text-sm text-slate-500">Loading appliances...</div>
      ) : appliances.length === 0 ? (
        <EmptyState
          icon={Cpu}
          title="No Appliances Found"
          description="Add your first appliance to start tracking power ratings, estimated kWh, and monthly electricity cost."
          action={<button onClick={openAdd} className="btn-primary">Add Appliance</button>}
        />
      ) : (
        <div className="card-surface overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 dark:bg-navy-950 text-xs uppercase text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="px-5 py-3.5">Appliance</th>
                  <th className="px-5 py-3.5">Category</th>
                  <th className="px-5 py-3.5">Rated Power</th>
                  <th className="px-5 py-3.5">Hours/Day</th>
                  <th className="px-5 py-3.5">Efficiency</th>
                  <th className="px-5 py-3.5">Est. Monthly</th>
                  <th className="px-5 py-3.5">Est. Cost</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {appliances.map((app) => (
                  <tr key={app.id} className="hover:bg-slate-50/70 dark:hover:bg-navy-800/40">
                    <td className="px-5 py-3.5 font-medium text-slate-900 dark:text-white">
                      {app.name}
                      {!app.is_active && (
                        <span className="ml-2 px-2 py-0.5 text-[10px] rounded-full bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                          Inactive
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 text-slate-600 dark:text-slate-300">{app.category}</td>
                    <td className="px-5 py-3.5 font-mono text-xs">{app.rated_power_watts} W</td>
                    <td className="px-5 py-3.5">{app.daily_operating_hours} h</td>
                    <td className="px-5 py-3.5">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                          app.efficiency_rating.startsWith('A')
                            ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                            : app.efficiency_rating === 'B'
                            ? 'bg-teal-100 text-teal-800 dark:bg-teal-950 dark:text-teal-300'
                            : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                        }`}
                      >
                        {app.efficiency_rating}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 font-medium">{app.estimated_monthly_kwh} kWh</td>
                    <td className="px-5 py-3.5 font-semibold text-emerald-600 dark:text-emerald-400">
                      ₹{app.estimated_monthly_cost}
                    </td>
                    <td className="px-5 py-3.5 text-right space-x-2">
                      <button
                        onClick={() => openEdit(app)}
                        className="p-1.5 rounded-lg text-slate-500 hover:text-teal-600 hover:bg-slate-100 dark:hover:bg-slate-800"
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(app.id)}
                        className="p-1.5 rounded-lg text-slate-500 hover:text-rose-600 hover:bg-slate-100 dark:hover:bg-slate-800"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editingId ? 'Edit Appliance' : 'Add Appliance'}>
        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Appliance Name</label>
            <input
              type="text"
              required
              className="input-field"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="e.g., Master Bedroom Inverter AC"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Category</label>
              <select
                className="input-field"
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
              >
                {categories.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Efficiency Rating</label>
              <select
                className="input-field"
                value={form.efficiency_rating}
                onChange={(e) => setForm({ ...form, efficiency_rating: e.target.value })}
              >
                {['A+', 'A', 'B', 'C', 'D'].map((g) => (
                  <option key={g} value={g}>{g}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Rated Watts (W)</label>
              <input
                type="number"
                required
                min="1"
                className="input-field"
                value={form.rated_power_watts}
                onChange={(e) => setForm({ ...form, rated_power_watts: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Hours / Day</label>
              <input
                type="number"
                required
                min="0"
                max="24"
                step="0.5"
                className="input-field"
                value={form.daily_operating_hours}
                onChange={(e) => setForm({ ...form, daily_operating_hours: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Standby (W)</label>
              <input
                type="number"
                min="0"
                step="0.5"
                className="input-field"
                value={form.standby_watts}
                onChange={(e) => setForm({ ...form, standby_watts: e.target.value })}
              />
            </div>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={form.is_active}
              onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
            />
            Appliance is currently active
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" className="btn-primary">{editingId ? 'Save Changes' : 'Add Appliance'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

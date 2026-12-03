import { useEffect, useState } from 'react'
import { Building2, Layers, Plus, Trash2 } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../services/api'
import { useToast } from '../context/ToastContext'
import Modal from '../components/Modal'

export default function CompanyPage() {
  const { addToast } = useToast()
  const [org, setOrg] = useState(null)
  const [analytics, setAnalytics] = useState({ buildings: [], departments: [] })
  const [buildings, setBuildings] = useState([])
  const [floors, setFloors] = useState([])
  const [departments, setDepartments] = useState([])
  const [rooms, setRooms] = useState([])

  const [bModal, setBModal] = useState(false)
  const [fModal, setFModal] = useState(false)
  const [dModal, setDModal] = useState(false)
  const [rModal, setRModal] = useState(false)
  const [bForm, setBForm] = useState({ name: '', code: '', area_sqft: 12000, energy_budget_kwh: 5000 })
  const [fForm, setFForm] = useState({ building_id: '', name: '', floor_number: 1 })
  const [dForm, setDForm] = useState({ name: '', building_id: '', monthly_budget_kwh: 2500, description: '' })
  const [rForm, setRForm] = useState({ floor_id: '', department_id: '', name: '', room_type: 'office' })
  const [newOrgModal, setNewOrgModal] = useState(false)
  const [orgForm, setOrgForm] = useState({ name: '', org_type: 'office', monthly_budget_kwh: 6000, monthly_budget_cost: 1100 })

  const loadAll = async () => {
    try {
      const [o, an, b, f, d, r] = await Promise.all([
        api.getCurrentOrg(),
        api.getOrgAnalytics(),
        api.listBuildings(),
        api.listFloors(),
        api.listDepartments(),
        api.listRooms(),
      ])
      setOrg(o)
      setAnalytics(an)
      setBuildings(b)
      setFloors(f)
      setDepartments(d)
      setRooms(r)
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  const handleCreateBuilding = async (e) => {
    e.preventDefault()
    try {
      await api.createBuilding({
        ...bForm,
        area_sqft: Number(bForm.area_sqft),
        energy_budget_kwh: Number(bForm.energy_budget_kwh),
      })
      addToast('Building added', 'success')
      setBModal(false)
      loadAll()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleCreateFloor = async (e) => {
    e.preventDefault()
    try {
      await api.createFloor({
        building_id: Number(fForm.building_id),
        name: fForm.name,
        floor_number: Number(fForm.floor_number),
      })
      addToast('Floor added', 'success')
      setFModal(false)
      loadAll()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleCreateRoom = async (e) => {
    e.preventDefault()
    try {
      await api.createRoom({
        floor_id: Number(rForm.floor_id),
        department_id: rForm.department_id ? Number(rForm.department_id) : null,
        name: rForm.name,
        room_type: rForm.room_type,
      })
      addToast('Room added', 'success')
      setRModal(false)
      loadAll()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleCreateDept = async (e) => {
    e.preventDefault()
    try {
      await api.createDepartment({
        ...dForm,
        building_id: dForm.building_id ? Number(dForm.building_id) : null,
        monthly_budget_kwh: Number(dForm.monthly_budget_kwh),
      })
      addToast('Department added', 'success')
      setDModal(false)
      loadAll()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleCreateOrg = async (e) => {
    e.preventDefault()
    try {
      await api.createOrg({
        ...orgForm,
        monthly_budget_kwh: Number(orgForm.monthly_budget_kwh),
        monthly_budget_cost: Number(orgForm.monthly_budget_cost),
      })
      addToast('New organization provisioned! Switch to it from the sidebar.', 'success')
      setNewOrgModal(false)
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Company &amp; Facility Management</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            {org?.name} · {org?.org_type} · Monthly Budget: {org?.monthly_budget_kwh} kWh (₹{org?.monthly_budget_cost})
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => setNewOrgModal(true)} className="btn-secondary text-xs">
            <Plus className="w-3.5 h-3.5" /> Register Organization
          </button>
          <button onClick={() => setBModal(true)} className="btn-secondary text-xs">
            <Building2 className="w-3.5 h-3.5" /> Add Building
          </button>
          <button onClick={() => setFModal(true)} className="btn-secondary text-xs">
            <Plus className="w-3.5 h-3.5" /> Add Floor
          </button>
          <button onClick={() => setRModal(true)} className="btn-secondary text-xs">
            <Plus className="w-3.5 h-3.5" /> Add Room
          </button>
          <button onClick={() => setDModal(true)} className="btn-primary text-xs">
            <Layers className="w-3.5 h-3.5" /> Add Department
          </button>
        </div>
      </div>

      {/* Department & Building Analytics Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-6">
          <h2 className="text-base font-semibold mb-4">Building-Wise Consumption vs. Budget</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.buildings}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.18} />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="#64748b" />
                <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderRadius: '12px', color: '#fff' }} />
                <Bar dataKey="monthly_kwh" name="Usage (kWh)" fill="#10b981" radius={[6, 6, 0, 0]} />
                <Bar dataKey="budget_kwh" name="Budget (kWh)" fill="#334155" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-6">
          <h2 className="text-base font-semibold mb-4">Department-Wise Consumption (kWh)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.departments}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.18} />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="#64748b" />
                <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderRadius: '12px', color: '#fff' }} />
                <Bar dataKey="monthly_kwh" name="Usage (kWh)" fill="#14b8a6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Hierarchy Lists */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="card-surface p-5 space-y-3">
          <h3 className="font-semibold text-sm">Buildings ({buildings.length}) · Floors ({floors.length}) · Rooms ({rooms.length})</h3>
          <div className="space-y-2">
            {buildings.map((b) => (
              <div key={b.id} className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
                <div>
                  <p className="font-semibold text-sm">{b.name} {b.code ? `(${b.code})` : ''}</p>
                  <p className="text-slate-500">Budget: {b.energy_budget_kwh} kWh · Area: {b.area_sqft || '—'} sq ft</p>
                </div>
                <button
                  onClick={() => api.deleteBuilding(b.id).then(loadAll).catch((e) => addToast(e.message, 'error'))}
                  className="text-slate-400 hover:text-rose-500"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="card-surface p-5 space-y-3">
          <h3 className="font-semibold text-sm">Departments ({departments.length})</h3>
          <div className="space-y-2">
            {departments.map((d) => (
              <div key={d.id} className="p-3 rounded-xl bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
                <div>
                  <p className="font-semibold text-sm">{d.name}</p>
                  <p className="text-slate-500">Monthly Budget: {d.monthly_budget_kwh} kWh</p>
                </div>
                <button
                  onClick={() => api.deleteDepartment(d.id).then(loadAll).catch((e) => addToast(e.message, 'error'))}
                  className="text-slate-400 hover:text-rose-500"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      <Modal open={bModal} onClose={() => setBModal(false)} title="Add Building">
        <form onSubmit={handleCreateBuilding} className="space-y-4">
          <input required className="input-field" placeholder="Building Name" value={bForm.name} onChange={(e) => setBForm({ ...bForm, name: e.target.value })} />
          <input className="input-field" placeholder="Code (e.g., BLD-2)" value={bForm.code} onChange={(e) => setBForm({ ...bForm, code: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <input type="number" className="input-field" placeholder="Area (sq ft)" value={bForm.area_sqft} onChange={(e) => setBForm({ ...bForm, area_sqft: e.target.value })} />
            <input type="number" className="input-field" placeholder="Budget (kWh)" value={bForm.energy_budget_kwh} onChange={(e) => setBForm({ ...bForm, energy_budget_kwh: e.target.value })} />
          </div>
          <button type="submit" className="btn-primary w-full">Save Building</button>
        </form>
      </Modal>

      <Modal open={fModal} onClose={() => setFModal(false)} title="Add Floor">
        <form onSubmit={handleCreateFloor} className="space-y-4">
          <select required className="input-field" value={fForm.building_id} onChange={(e) => setFForm({ ...fForm, building_id: e.target.value })}>
            <option value="">Select Building</option>
            {buildings.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
          </select>
          <input required className="input-field" placeholder="Floor Name (e.g., Level 3)" value={fForm.name} onChange={(e) => setFForm({ ...fForm, name: e.target.value })} />
          <input type="number" required className="input-field" placeholder="Floor Number" value={fForm.floor_number} onChange={(e) => setFForm({ ...fForm, floor_number: e.target.value })} />
          <button type="submit" className="btn-primary w-full">Save Floor</button>
        </form>
      </Modal>

      <Modal open={rModal} onClose={() => setRModal(false)} title="Add Room">
        <form onSubmit={handleCreateRoom} className="space-y-4">
          <select required className="input-field" value={rForm.floor_id} onChange={(e) => setRForm({ ...rForm, floor_id: e.target.value })}>
            <option value="">Select Floor</option>
            {floors.map((f) => <option key={f.id} value={f.id}>{f.name} (Floor {f.floor_number})</option>)}
          </select>
          <select className="input-field" value={rForm.department_id} onChange={(e) => setRForm({ ...rForm, department_id: e.target.value })}>
            <option value="">Assign Department (Optional)</option>
            {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
          <input required className="input-field" placeholder="Room Name (e.g., Suite 302)" value={rForm.name} onChange={(e) => setRForm({ ...rForm, name: e.target.value })} />
          <select className="input-field" value={rForm.room_type} onChange={(e) => setRForm({ ...rForm, room_type: e.target.value })}>
            <option value="office">Office</option>
            <option value="server_lab">Server Lab</option>
            <option value="industrial">Industrial Bay</option>
            <option value="residential">Residential Room</option>
          </select>
          <button type="submit" className="btn-primary w-full">Save Room</button>
        </form>
      </Modal>

      <Modal open={dModal} onClose={() => setDModal(false)} title="Add Department">
        <form onSubmit={handleCreateDept} className="space-y-4">
          <input required className="input-field" placeholder="Department Name" value={dForm.name} onChange={(e) => setDForm({ ...dForm, name: e.target.value })} />
          <select className="input-field" value={dForm.building_id} onChange={(e) => setDForm({ ...dForm, building_id: e.target.value })}>
            <option value="">Assign Building (Optional)</option>
            {buildings.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
          </select>
          <input type="number" className="input-field" placeholder="Monthly Budget (kWh)" value={dForm.monthly_budget_kwh} onChange={(e) => setDForm({ ...dForm, monthly_budget_kwh: e.target.value })} />
          <button type="submit" className="btn-primary w-full">Save Department</button>
        </form>
      </Modal>

      <Modal open={newOrgModal} onClose={() => setNewOrgModal(false)} title="Register New Company / Facility">
        <form onSubmit={handleCreateOrg} className="space-y-4">
          <input required className="input-field" placeholder="Organization Name" value={orgForm.name} onChange={(e) => setOrgForm({ ...orgForm, name: e.target.value })} />
          <select className="input-field" value={orgForm.org_type} onChange={(e) => setOrgForm({ ...orgForm, org_type: e.target.value })}>
            <option value="small_business">Small Business</option>
            <option value="office">Office</option>
            <option value="commercial">Commercial Building</option>
            <option value="enterprise">Large Company</option>
            <option value="industrial">Industrial Facility</option>
          </select>
          <div className="grid grid-cols-2 gap-3">
            <input type="number" className="input-field" placeholder="Monthly kWh Budget" value={orgForm.monthly_budget_kwh} onChange={(e) => setOrgForm({ ...orgForm, monthly_budget_kwh: e.target.value })} />
            <input type="number" className="input-field" placeholder="Monthly Cost Budget" value={orgForm.monthly_budget_cost} onChange={(e) => setOrgForm({ ...orgForm, monthly_budget_cost: e.target.value })} />
          </div>
          <button type="submit" className="btn-primary w-full">Register Organization</button>
        </form>
      </Modal>
    </div>
  )
}

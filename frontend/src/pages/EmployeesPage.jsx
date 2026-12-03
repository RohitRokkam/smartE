import { useEffect, useState } from 'react'
import { Trash2, UserPlus, Users } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import Modal from '../components/Modal'

export default function EmployeesPage() {
  const { user } = useAuth()
  const { addToast } = useToast()
  const [employees, setEmployees] = useState([])
  const [departments, setDepartments] = useState([])
  const [modalOpen, setModalOpen] = useState(false)
  const [form, setForm] = useState({
    email: '',
    full_name: '',
    password: 'EmployeePass123!',
    member_role: 'company_employee',
    department_id: '',
    job_title: '',
  })

  const canManage = ['company_admin', 'system_admin'].includes(user?.role_name)

  const loadData = async () => {
    try {
      const [emps, depts] = await Promise.all([api.listEmployees(), api.listDepartments()])
      setEmployees(emps)
      setDepartments(depts)
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleAdd = async (e) => {
    e.preventDefault()
    try {
      await api.addEmployee({
        ...form,
        department_id: form.department_id ? Number(form.department_id) : null,
      })
      addToast('Employee added to organization', 'success')
      setModalOpen(false)
      setForm({ email: '', full_name: '', password: 'EmployeePass123!', member_role: 'company_employee', department_id: '', job_title: '' })
      loadData()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleRemove = async (memberId) => {
    try {
      await api.removeEmployee(memberId)
      addToast('Employee removed', 'success')
      loadData()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Users className="w-6 h-6 text-teal-500" />
            Employee Management
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Role-based access control and department assignment for organization members
          </p>
        </div>
        {canManage && (
          <button onClick={() => setModalOpen(true)} className="btn-primary text-xs">
            <UserPlus className="w-4 h-4" />
            Add Employee
          </button>
        )}
      </div>

      <div className="card-surface overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-slate-50 dark:bg-navy-950 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-5 py-3">Name</th>
                <th className="px-5 py-3">Email</th>
                <th className="px-5 py-3">Role</th>
                <th className="px-5 py-3">Department</th>
                <th className="px-5 py-3">Job Title</th>
                {canManage && <th className="px-5 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {employees.map((emp) => (
                <tr key={emp.member_id}>
                  <td className="px-5 py-3 font-medium">{emp.full_name}</td>
                  <td className="px-5 py-3 text-slate-500">{emp.email}</td>
                  <td className="px-5 py-3">
                    <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-teal-100 text-teal-800 dark:bg-teal-950 dark:text-teal-300 capitalize">
                      {emp.member_role.replace('_', ' ')}
                    </span>
                  </td>
                  <td className="px-5 py-3">{emp.department_name || 'All Departments'}</td>
                  <td className="px-5 py-3 text-slate-500">{emp.job_title || '—'}</td>
                  {canManage && (
                    <td className="px-5 py-3 text-right">
                      {emp.user_id !== user?.id && (
                        <button onClick={() => handleRemove(emp.member_id)} className="text-slate-400 hover:text-rose-500">
                          <Trash2 className="w-4 h-4" />
                        </button>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Add Organization Member">
        <form onSubmit={handleAdd} className="space-y-4">
          <input required className="input-field" placeholder="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          <input required type="email" className="input-field" placeholder="Email Address" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <input required type="password" minLength={8} className="input-field" placeholder="Initial Password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <select className="input-field" value={form.member_role} onChange={(e) => setForm({ ...form, member_role: e.target.value })}>
              <option value="company_employee">Company Employee</option>
              <option value="company_admin">Company Admin</option>
            </select>
            <select className="input-field" value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })}>
              <option value="">All / Unassigned</option>
              {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </div>
          <input className="input-field" placeholder="Job Title" value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} />
          <button type="submit" className="btn-primary w-full">Add Member</button>
        </form>
      </Modal>
    </div>
  )
}

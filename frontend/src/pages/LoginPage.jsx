import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Zap } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { api } from '../services/api'
import Modal from '../components/Modal'

export default function LoginPage() {
  const { login } = useAuth()
  const { addToast } = useToast()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const [forgotOpen, setForgotOpen] = useState(false)
  const [resetEmail, setResetEmail] = useState('')
  const [resetToken, setResetToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [resetStep, setResetStep] = useState(1)

  const handleLogin = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(email, password)
      addToast('Signed in successfully', 'success')
      navigate('/dashboard')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const quickFillDemo = async (demoEmail) => {
    setEmail(demoEmail)
    setPassword('SmartEnergy123!')
    setError('')
    setSubmitting(true)
    try {
      await login(demoEmail, 'SmartEnergy123!')
      addToast(`Signed in as ${demoEmail}`, 'success')
      navigate('/dashboard')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const handleRequestReset = async (e) => {
    e.preventDefault()
    try {
      const res = await api.forgotPassword({ email: resetEmail })
      if (res.dev_reset_token) {
        setResetToken(res.dev_reset_token)
      }
      addToast(res.message, 'info')
      setResetStep(2)
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleConfirmReset = async (e) => {
    e.preventDefault()
    try {
      await api.resetPassword({ token: resetToken, new_password: newPassword })
      addToast('Password updated! You can now sign in.', 'success')
      setForgotOpen(false)
      setResetStep(1)
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-navy-950 p-4">
      <div className="w-full max-w-md card-surface p-8 shadow-xl">
        <div className="flex items-center gap-2.5 mb-6">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center">
            <Zap className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900 dark:text-white">Sign In to SmartE</h1>
            <p className="text-xs text-slate-500 dark:text-slate-400">Intelligent Energy Monitoring &amp; Optimization</p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">Email</label>
            <input
              type="email"
              required
              className="input-field"
              placeholder="you@organization.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300">Password</label>
              <button
                type="button"
                onClick={() => setForgotOpen(true)}
                className="text-xs text-teal-600 dark:text-teal-400 hover:underline"
              >
                Forgot password?
              </button>
            </div>
            <input
              type="password"
              required
              className="input-field"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
            {submitting ? 'Signing In...' : 'Sign In'}
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-slate-200 dark:border-slate-800">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400 mb-2.5">Quick Demo Accounts:</p>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => quickFillDemo('home@example.com')}
              className="btn-secondary text-xs py-2"
            >
              Household User
            </button>
            <button
              type="button"
              onClick={() => quickFillDemo('admin@apextech.example.com')}
              className="btn-secondary text-xs py-2"
            >
              Company Admin
            </button>
            <button
              type="button"
              onClick={() => quickFillDemo('employee@apextech.example.com')}
              className="btn-secondary text-xs py-2"
            >
              Company Employee
            </button>
            <button
              type="button"
              onClick={() => quickFillDemo('sysadmin@example.com')}
              className="btn-secondary text-xs py-2"
            >
              System Admin
            </button>
          </div>
        </div>

        <p className="mt-6 text-center text-sm text-slate-500 dark:text-slate-400">
          New to SmartE?{' '}
          <Link to="/register" className="text-emerald-600 dark:text-emerald-400 font-semibold hover:underline">
            Create an account
          </Link>
        </p>
      </div>

      <Modal open={forgotOpen} onClose={() => setForgotOpen(false)} title="Reset Password">
        {resetStep === 1 ? (
          <form onSubmit={handleRequestReset} className="space-y-4">
            <p className="text-sm text-slate-600 dark:text-slate-400">
              Enter your registered email to receive a password reset token.
            </p>
            <input
              type="email"
              required
              className="input-field"
              placeholder="you@example.com"
              value={resetEmail}
              onChange={(e) => setResetEmail(e.target.value)}
            />
            <button type="submit" className="btn-primary w-full">
              Request Reset Token
            </button>
          </form>
        ) : (
          <form onSubmit={handleConfirmReset} className="space-y-4">
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Paste your reset token and choose a new password.
            </p>
            <input
              type="text"
              required
              className="input-field font-mono text-xs"
              placeholder="Reset token"
              value={resetToken}
              onChange={(e) => setResetToken(e.target.value)}
            />
            <input
              type="password"
              required
              minLength={8}
              className="input-field"
              placeholder="New password (min 8 chars)"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
            />
            <button type="submit" className="btn-primary w-full">
              Update Password
            </button>
          </form>
        )}
      </Modal>
    </div>
  )
}

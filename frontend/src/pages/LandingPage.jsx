import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Activity,
  ArrowRight,
  Bot,
  Building2,
  CheckCircle2,
  Cpu,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  Zap,
} from 'lucide-react'
import { useTheme } from '../context/ThemeContext'

export default function LandingPage() {
  const { theme, toggleTheme } = useTheme()

  const features = [
    {
      icon: Activity,
      title: 'Real-Time & Simulated IoT Monitoring',
      desc: 'Track hourly, daily, weekly, monthly, and yearly electricity usage with transparent sensor labeling.',
    },
    {
      icon: Bot,
      title: '8-Agent LangGraph AI System',
      desc: 'Specialized analyst, anomaly detector, predictor, billing consultant, and company intelligence agents.',
    },
    {
      icon: TrendingDown,
      title: 'Deterministic Billing & Forecasting',
      desc: 'Accurate time-of-use tariff calculations paired with Scikit-learn bill and demand predictions.',
    },
    {
      icon: Building2,
      title: 'Household to Industrial Scale',
      desc: 'Manage residential homes, small businesses, offices, buildings, floors, departments, and rooms.',
    },
    {
      icon: Cpu,
      title: 'Appliance-Level Optimization',
      desc: 'Rank high-consuming equipment, spot standby phantom load, and receive prioritized savings plans.',
    },
    {
      icon: ShieldCheck,
      title: 'Multi-Tenant Security & Audit Logs',
      desc: 'JWT authentication, role-based access control, rate limiting, and strict organization isolation.',
    },
  ]

  return (
    <div className="min-h-screen bg-white dark:bg-navy-950 text-slate-900 dark:text-slate-100">
      <header className="border-b border-slate-200/80 dark:border-slate-800 sticky top-0 z-30 bg-white/90 dark:bg-navy-950/90 backdrop-blur">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center">
              <Zap className="w-5 h-5 text-white" />
            </div>
            <span className="font-bold text-lg tracking-tight">SmartE</span>
          </div>
          <div className="flex items-center gap-3">
            <button onClick={toggleTheme} className="btn-secondary px-3 py-2 text-xs">
              {theme === 'dark' ? 'Light Mode' : 'Dark Mode'}
            </button>
            <Link to="/login" className="btn-secondary text-sm">
              Sign In
            </Link>
            <Link to="/register" className="btn-primary text-sm">
              Get Started
            </Link>
          </div>
        </div>
      </header>

      <section className="max-w-7xl mx-auto px-4 sm:px-6 pt-16 pb-20 lg:pt-24 lg:pb-28">
        <div className="grid lg:grid-cols-2 gap-12 items-center">
          <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-50 dark:bg-emerald-950/70 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-xs font-semibold mb-6">
              <Sparkles className="w-3.5 h-3.5" />
              AI-Powered Energy Intelligence Platform
            </div>
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-navy-900 dark:text-white leading-[1.12]">
              Monitor, Predict &amp; Cut Electricity Costs Across Every Facility.
            </h1>
            <p className="mt-5 text-lg text-slate-600 dark:text-slate-300 leading-relaxed">
              SmartE unifies appliance telemetry, deterministic tariff billing, ML anomaly detection,
              and an 8-agent AI team for residential homes, offices, commercial buildings, and industrial plants.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/register" className="btn-primary px-6 py-3 text-base">
                Start Free Workspace
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link to="/login" className="btn-secondary px-6 py-3 text-base">
                Explore Live Demo
              </Link>
            </div>
            <div className="mt-8 grid grid-cols-3 gap-4 pt-6 border-t border-slate-200 dark:border-slate-800">
              <div>
                <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400">14–22%</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">Avg. Cost Reduction</p>
              </div>
              <div>
                <p className="text-2xl font-bold text-teal-600 dark:text-teal-400">8 Agents</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">LangGraph AI Team</p>
              </div>
              <div>
                <p className="text-2xl font-bold text-navy-700 dark:text-sky-300">PDF &amp; CSV</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">Audit-Ready Exports</p>
              </div>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.97 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.45 }}
            className="card-surface p-6 bg-navy-900 text-white border-slate-800 shadow-2xl"
          >
            <div className="flex items-center justify-between pb-4 border-b border-slate-800">
              <div>
                <p className="text-xs text-teal-400 font-semibold uppercase tracking-wider">Live Command Preview</p>
                <p className="text-lg font-bold mt-0.5">Apex Tech &amp; Manufacturing</p>
              </div>
              <span className="px-2.5 py-1 rounded-full text-xs bg-emerald-500/20 text-emerald-300 border border-emerald-500/30">
                Efficiency 84/100
              </span>
            </div>
            <div className="grid grid-cols-2 gap-4 my-5">
              <div className="p-4 rounded-xl bg-navy-950 border border-slate-800">
                <p className="text-xs text-slate-400">Monthly Usage</p>
                <p className="text-2xl font-bold mt-1">15,380 kWh</p>
                <p className="text-xs text-emerald-400 mt-1">14.5% within budget</p>
              </div>
              <div className="p-4 rounded-xl bg-navy-950 border border-slate-800">
                <p className="text-xs text-slate-400">Projected Bill</p>
                <p className="text-2xl font-bold mt-1">₹1,51,856</p>
                <p className="text-xs text-teal-400 mt-1">AI Forecast: -₹21,260 savable</p>
              </div>
            </div>
            <div className="space-y-2.5 text-xs text-slate-300">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>IsolationForest anomaly detection flagged peak motor spike</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>Department &amp; building sub-metering across HQ Tower &amp; Plant B</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                <span>Natural-language AI assistant backed by real database telemetry</span>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      <section className="bg-slate-50 dark:bg-navy-900/50 border-t border-slate-200 dark:border-slate-800 py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <h2 className="text-3xl font-bold text-navy-900 dark:text-white">
              Everything Required for Modern Energy Operations
            </h2>
            <p className="mt-3 text-slate-600 dark:text-slate-400">
              Designed for homeowners, facility directors, and energy analysts alike.
            </p>
          </div>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((f) => {
              const Icon = f.icon
              return (
                <div key={f.title} className="card-surface p-6 hover:shadow-md transition">
                  <div className="w-10 h-10 rounded-xl bg-teal-500/10 text-teal-600 dark:text-teal-400 flex items-center justify-center mb-4">
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="font-semibold text-base text-slate-900 dark:text-white">{f.title}</h3>
                  <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{f.desc}</p>
                </div>
              )
            })}
          </div>
        </div>
      </section>
    </div>
  )
}

import { useEffect, useState } from 'react'
import { Bot, MessageSquarePlus, Send, Sparkles, Trash2 } from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../context/ToastContext'

const SUGGESTED_PROMPTS = [
  'Why is my electricity bill increasing?',
  'Which appliance consumes the most electricity?',
  'How can I reduce my energy costs?',
  'Compare this month with last month.',
  "Predict next month's electricity consumption.",
  'Find unusual energy usage.',
  'Which department consumes the most electricity?',
  'Generate my monthly energy report.',
]

export default function AIAssistantPage() {
  const { addToast } = useToast()
  const [conversations, setConversations] = useState([])
  const [activeConvId, setActiveConvId] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)

  const loadConversations = async () => {
    try {
      const list = await api.listConversations()
      setConversations(list)
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    loadConversations()
  }, [])

  const selectConversation = async (id) => {
    setActiveConvId(id)
    try {
      const msgs = await api.getConversationMessages(id)
      setMessages(msgs)
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const handleNewChat = () => {
    setActiveConvId(null)
    setMessages([])
  }

  const handleDeleteConv = async (id, e) => {
    e.stopPropagation()
    try {
      await api.deleteConversation(id)
      if (activeConvId === id) handleNewChat()
      loadConversations()
    } catch (err) {
      addToast(err.message, 'error')
    }
  }

  const sendMessage = async (text) => {
    const clean = text.trim()
    if (!clean || sending) return
    setInput('')
    setSending(true)

    const optimisticUser = { id: Date.now(), sender: 'user', content: clean }
    setMessages((prev) => [...prev, optimisticUser])

    try {
      const res = await api.chatWithAgents({
        message: clean,
        conversation_id: activeConvId,
      })
      setActiveConvId(res.conversation_id)
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          sender: 'assistant',
          content: res.reply,
          agents_invoked: res.agents_invoked.join(', '),
          provider_mode: res.provider_mode,
        },
      ])
      loadConversations()
    } catch (err) {
      addToast(err.message, 'error')
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 h-[calc(100vh-8.5rem)]">
      {/* Sidebar Conversations */}
      <div className="card-surface p-4 flex flex-col gap-3 overflow-hidden">
        <button onClick={handleNewChat} className="btn-primary w-full text-xs">
          <MessageSquarePlus className="w-4 h-4" />
          New AI Session
        </button>
        <div className="flex-1 overflow-y-auto space-y-1.5">
          {conversations.map((c) => (
            <div
              key={c.id}
              onClick={() => selectConversation(c.id)}
              className={`group flex items-center justify-between gap-2 px-3 py-2 rounded-xl text-xs cursor-pointer transition ${
                activeConvId === c.id
                  ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 font-semibold'
                  : 'hover:bg-slate-100 dark:hover:bg-navy-800 text-slate-600 dark:text-slate-300'
              }`}
            >
              <span className="truncate">{c.title}</span>
              <button
                onClick={(e) => handleDeleteConv(c.id, e)}
                className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-rose-500"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Chat Canvas */}
      <div className="lg:col-span-3 card-surface flex flex-col overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-teal-500/15 text-teal-600 dark:text-teal-400 flex items-center justify-center">
              <Bot className="w-4 h-4" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-slate-900 dark:text-white">Multi-Agent Energy Assistant</h1>
              <p className="text-[11px] text-slate-500">
                LangGraph Orchestrator · Analyst · Anomaly · Predictor · Advisor · Billing · Company · Reports
              </p>
            </div>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-xl mx-auto gap-4">
              <div className="w-12 h-12 rounded-2xl bg-emerald-500/10 text-emerald-600 flex items-center justify-center">
                <Sparkles className="w-6 h-6" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
                  Ask Anything About Your Energy Data
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                  All responses are grounded in your authorized organization telemetry and billing records.
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-2">
                {SUGGESTED_PROMPTS.map((q) => (
                  <button
                    key={q}
                    onClick={() => sendMessage(q)}
                    className="px-3 py-1.5 rounded-full text-xs bg-slate-100 dark:bg-navy-800 hover:bg-emerald-50 dark:hover:bg-emerald-950/60 border border-slate-200 dark:border-slate-700 transition text-left"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m) => (
              <div
                key={m.id}
                className={`flex ${m.sender === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap ${
                    m.sender === 'user'
                      ? 'bg-emerald-600 text-white'
                      : 'bg-slate-100 dark:bg-navy-950 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100'
                  }`}
                >
                  {m.content}
                  {m.agents_invoked && (
                    <p className="mt-2 pt-2 border-t border-slate-200/60 dark:border-slate-800 text-[11px] text-teal-600 dark:text-teal-400 font-medium">
                      Agents: {m.agents_invoked}
                    </p>
                  )}
                </div>
              </div>
            ))
          )}
          {sending && (
            <div className="flex justify-start">
              <div className="px-4 py-2.5 rounded-2xl bg-slate-100 dark:bg-navy-950 text-xs text-slate-500 animate-pulse">
                Coordinating specialist energy agents...
              </div>
            </div>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault()
            sendMessage(input)
          }}
          className="p-4 border-t border-slate-200 dark:border-slate-800 flex gap-2"
        >
          <input
            type="text"
            className="input-field flex-1"
            placeholder="Ask about bills, peak usage, predictions, or generate a report..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" disabled={sending || !input.trim()} className="btn-primary px-5">
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  )
}

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Bot, Send, Loader2, Zap, RefreshCw, Calendar, Sparkles } from 'lucide-react'
import { ai } from '@/api'
import toast from 'react-hot-toast'
import { clsx } from 'clsx'
import type { AIChatMessage } from '@/types'
import { format } from 'date-fns'

const suggestedQuestions = [
  "What meetings do I have this week?",
  "When is my next meeting?",
  "What are my pending tasks?",
  "Are there any urgent announcements?",
  "Summarize my schedule for today",
]

export default function AIPage() {
  const [messages, setMessages] = useState<AIChatMessage[]>([
    {
      role: 'assistant',
      content: "Hello! I'm WorkSync AI, your intelligent workplace assistant. I can answer questions about your meetings, tasks, announcements, and schedule. How can I help you today?",
      timestamp: new Date(),
    }
  ])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [activeTab, setActiveTab] = useState<'chat' | 'schedule'>('chat')

  // AI Schedule
  const [durationMinutes, setDurationMinutes] = useState(60)
  const [scheduleDate, setScheduleDate] = useState('')

  const scheduleMut = useMutation({
    mutationFn: () => ai.schedule({
      duration_minutes: durationMinutes,
      preferred_date: scheduleDate || undefined,
    }),
    onError: () => toast.error('AI scheduling failed'),
  })

  const sendMessage = async () => {
    if (!input.trim() || isLoading) return
    const userMsg: AIChatMessage = { role: 'user', content: input, timestamp: new Date() }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setIsLoading(true)

    try {
      const response = await ai.chat(input)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: response.response,
        timestamp: new Date(),
      }])
    } catch (err: any) {
      const errMsg = err?.response?.data?.detail || 'Failed to get response'
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: `I'm sorry, I encountered an error: ${errMsg}`,
        timestamp: new Date(),
      }])
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="space-y-5 animate-fade-in max-w-3xl">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-brand-500 to-purple-600 flex items-center justify-center shadow-lg shadow-brand-500/30">
          <Zap className="w-6 h-6 text-white" />
        </div>
        <div>
          <h1 className="page-title">AI Assistant</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">Powered by Gemini · Scoped to your data</p>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 p-1 bg-gray-100 dark:bg-gray-800 rounded-xl w-fit">
        <button
          onClick={() => setActiveTab('chat')}
          className={clsx(
            'px-4 py-2 text-sm font-medium rounded-lg transition-all',
            activeTab === 'chat'
              ? 'bg-white dark:bg-gray-900 text-gray-900 dark:text-gray-100 shadow-sm'
              : 'text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'
          )}
        >
          <div className="flex items-center gap-2">
            <Bot className="w-4 h-4" /> Chat Assistant
          </div>
        </button>
        <button
          onClick={() => setActiveTab('schedule')}
          className={clsx(
            'px-4 py-2 text-sm font-medium rounded-lg transition-all',
            activeTab === 'schedule'
              ? 'bg-white dark:bg-gray-900 text-gray-900 dark:text-gray-100 shadow-sm'
              : 'text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'
          )}
        >
          <div className="flex items-center gap-2">
            <Calendar className="w-4 h-4" /> Smart Scheduler
          </div>
        </button>
      </div>

      {activeTab === 'chat' && (
        <div className="card flex flex-col h-[600px]">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((msg, i) => (
              <div key={i} className={clsx('flex gap-3', msg.role === 'user' && 'flex-row-reverse')}>
                {/* Avatar */}
                <div className={clsx(
                  'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 text-sm',
                  msg.role === 'assistant'
                    ? 'bg-gradient-to-br from-brand-500 to-purple-600 text-white'
                    : 'bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-400'
                )}>
                  {msg.role === 'assistant' ? <Zap className="w-4 h-4" /> : '👤'}
                </div>

                {/* Bubble */}
                <div className={clsx(
                  'max-w-[75%] rounded-2xl px-4 py-3 text-sm',
                  msg.role === 'assistant'
                    ? 'bg-gray-50 dark:bg-gray-800 text-gray-900 dark:text-gray-100'
                    : 'bg-brand-600 text-white'
                )}>
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                  <p className={clsx(
                    'text-xs mt-1',
                    msg.role === 'assistant' ? 'text-gray-400' : 'text-brand-200'
                  )}>
                    {format(msg.timestamp, 'h:mm a')}
                  </p>
                </div>
              </div>
            ))}

            {isLoading && (
              <div className="flex gap-3">
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-brand-500 to-purple-600 flex items-center justify-center">
                  <Zap className="w-4 h-4 text-white" />
                </div>
                <div className="bg-gray-50 dark:bg-gray-800 rounded-2xl px-4 py-3">
                  <div className="flex gap-1">
                    {[0,1,2].map(i => (
                      <div key={i} className="w-2 h-2 rounded-full bg-brand-400 animate-bounce" style={{ animationDelay: `${i * 150}ms` }} />
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Suggested questions */}
          {messages.length === 1 && (
            <div className="px-4 pb-2 flex flex-wrap gap-2">
              {suggestedQuestions.map(q => (
                <button
                  key={q}
                  onClick={() => { setInput(q); }}
                  className="text-xs px-3 py-1.5 rounded-full border border-brand-200 dark:border-brand-800 text-brand-600 dark:text-brand-400 hover:bg-brand-50 dark:hover:bg-brand-950/30 transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>
          )}

          {/* Input */}
          <div className="p-4 border-t border-gray-100 dark:border-gray-800 flex gap-2">
            <input
              className="input flex-1"
              placeholder="Ask anything about your schedule, tasks, or workplace..."
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
              disabled={isLoading}
            />
            <button
              onClick={sendMessage}
              disabled={!input.trim() || isLoading}
              className="btn-primary flex-shrink-0 disabled:opacity-50"
            >
              <Send className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {activeTab === 'schedule' && (
        <div className="space-y-5">
          <div className="card p-5 space-y-4">
            <div className="flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-brand-500" />
              <h2 className="section-title">AI Meeting Scheduler</h2>
            </div>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              Analyze employee availability and find optimal meeting times automatically.
            </p>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Duration (minutes)</label>
                <input
                  type="number"
                  value={durationMinutes}
                  onChange={e => setDurationMinutes(Number(e.target.value))}
                  min={15}
                  max={480}
                  step={15}
                  className="input"
                />
              </div>
              <div>
                <label className="label">Preferred Date (optional)</label>
                <input
                  type="date"
                  value={scheduleDate}
                  onChange={e => setScheduleDate(e.target.value)}
                  min={new Date().toISOString().split('T')[0]}
                  className="input"
                />
              </div>
            </div>

            <button
              onClick={() => scheduleMut.mutate()}
              disabled={scheduleMut.isPending}
              className="btn-primary"
            >
              {scheduleMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Zap className="w-4 h-4" />}
              Find Best Time Slots
            </button>
          </div>

          {scheduleMut.data && (
            <div className="space-y-4">
              <div className="card p-4 border-l-4 border-l-brand-500">
                <p className="text-sm text-gray-600 dark:text-gray-400">
                  <span className="font-medium text-gray-900 dark:text-gray-100">AI Analysis: </span>
                  {scheduleMut.data.analysis}
                </p>
              </div>

              <h3 className="section-title">Recommended Time Slots</h3>
              <div className="space-y-3">
                {scheduleMut.data.recommended_slots.map((slot: any, i: number) => (
                  <div key={i} className={clsx('card p-4 flex items-center gap-4', i === 0 && 'border-brand-300 dark:border-brand-700')}>
                    {i === 0 && (
                      <div className="px-2 py-0.5 rounded-full bg-brand-500 text-white text-xs font-bold">Best</div>
                    )}
                    <div className="flex-1">
                      <p className="font-medium text-gray-900 dark:text-gray-100">
                        {format(new Date(slot.date + 'T00:00:00'), 'EEEE, MMMM d')} · {slot.start_time.slice(0,5)} – {slot.end_time.slice(0,5)}
                      </p>
                      <p className="text-sm text-gray-500 dark:text-gray-400 mt-0.5">{slot.reason}</p>
                    </div>
                    <div className="text-right flex-shrink-0">
                      <p className={clsx(
                        'text-xl font-bold',
                        slot.availability_percentage >= 80 ? 'text-green-600' :
                        slot.availability_percentage >= 60 ? 'text-amber-600' : 'text-red-600'
                      )}>
                        {slot.availability_percentage}%
                      </p>
                      <p className="text-xs text-gray-500">available</p>
                    </div>
                  </div>
                ))}
              </div>

              <a
                href={`/app/meetings/new?date=${scheduleMut.data.recommended_slots[0]?.date}&start=${scheduleMut.data.recommended_slots[0]?.start_time.slice(0,5)}&end=${scheduleMut.data.recommended_slots[0]?.end_time.slice(0,5)}`}
                className="btn-primary w-full justify-center"
              >
                <CalendarDays className="w-4 h-4" /> Schedule Meeting at Best Slot
              </a>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

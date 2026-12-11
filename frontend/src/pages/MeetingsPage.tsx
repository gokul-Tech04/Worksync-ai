import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  Plus, CalendarDays, Filter, Search, Loader2, Clock, MapPin,
  Users, ArrowRight, Zap,
} from 'lucide-react'
import { meetings as meetingsApi } from '@/api'
import { clsx } from 'clsx'
import { format } from 'date-fns'
import { useAuthStore } from '@/store/authStore'
import type { Meeting } from '@/types'

const priorityColors: Record<string, string> = {
  emergency: 'bg-red-500',
  urgent: 'bg-red-400',
  high: 'bg-amber-400',
  normal: 'bg-brand-400',
  low: 'bg-gray-300',
}

const statusColors: Record<string, string> = {
  scheduled: 'badge-blue',
  in_progress: 'badge-green',
  completed: 'badge-gray',
  cancelled: 'badge-red',
  postponed: 'badge-yellow',
}

const meetingTypeIcons: Record<string, string> = {
  emergency: '🚨', safety: '⛑️', training: '🎓', general: '📋',
  staff: '👥', management: '💼', town_hall: '🏛️', review: '📊',
  department: '🏢', worker: '👷', maintenance: '🔧',
}

export default function MeetingsPage() {
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [page, setPage] = useState(1)
  const { user } = useAuthStore()

  const isEmployee = user?.role === 'employee'

  const { data, isLoading } = useQuery({
    queryKey: ['meetings', page, statusFilter, search, isEmployee],
    queryFn: () => isEmployee
      ? meetingsApi.myMeetings({ page, page_size: 20 })
      : meetingsApi.list({ page, page_size: 20, status: statusFilter || undefined }),
    placeholderData: prev => prev,
  })

  return (
    <div className="space-y-5 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-title">Meetings</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-0.5">
            {data?.total ?? 0} {isEmployee ? 'invited' : 'total'} meetings
          </p>
        </div>
        {!isEmployee && (
          <Link to="/app/meetings/new" className="btn-primary">
            <Plus className="w-4 h-4" /> Schedule Meeting
          </Link>
        )}
      </div>

      {/* Filters */}
      <div className="card p-4 flex items-center gap-3 flex-wrap">
        <div className="relative flex-1 min-w-48">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input className="input pl-10" placeholder="Search meetings..." value={search} onChange={e => setSearch(e.target.value)} />
        </div>
        <select
          className="input w-40"
          value={statusFilter}
          onChange={e => setStatusFilter(e.target.value)}
        >
          <option value="">All statuses</option>
          <option value="scheduled">Scheduled</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
          <option value="postponed">Postponed</option>
        </select>
        {!isEmployee && (
          <Link to="/app/ai" className="btn-secondary flex-shrink-0">
            <Zap className="w-4 h-4 text-brand-500" /> AI Schedule
          </Link>
        )}
      </div>

      {/* Meeting cards */}
      {isLoading ? (
        <div className="flex items-center justify-center h-48">
          <Loader2 className="w-6 h-6 animate-spin text-brand-500" />
        </div>
      ) : !data?.items.length ? (
        <div className="card text-center py-16">
          <CalendarDays className="w-12 h-12 text-gray-300 dark:text-gray-700 mx-auto mb-4" />
          <p className="text-gray-500 dark:text-gray-400">No meetings found</p>
          {!isEmployee && (
            <Link to="/app/meetings/new" className="btn-primary mt-4 inline-flex">
              <Plus className="w-4 h-4" /> Schedule First Meeting
            </Link>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          {data.items.map((m: Meeting) => (
            <Link
              key={m.id}
              to={`/app/meetings/${m.id}`}
              className="card-hover p-4 flex items-start gap-4 group"
            >
              {/* Priority bar */}
              <div className={clsx('w-1 self-stretch rounded-full flex-shrink-0', priorityColors[m.priority] || 'bg-gray-300')} />

              {/* Meeting type icon */}
              <div className="w-10 h-10 rounded-xl bg-gray-50 dark:bg-gray-800 flex items-center justify-center text-xl flex-shrink-0">
                {meetingTypeIcons[m.meeting_type] || '📋'}
              </div>

              {/* Content */}
              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <p className="font-semibold text-gray-900 dark:text-gray-100 truncate">{m.title}</p>
                      <span className={clsx(statusColors[m.status] || 'badge-gray', 'badge')}>
                        {m.status?.replace('_', ' ')}
                      </span>
                      {m.priority === 'emergency' || m.priority === 'urgent' ? (
                        <span className="badge-red badge">⚠ {m.priority}</span>
                      ) : null}
                    </div>
                    <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
                      {m.meeting_number} · {m.meeting_type?.replace('_', ' ')}
                      {m.organizer_name ? ` · by ${m.organizer_name}` : ''}
                    </p>
                  </div>
                  <ArrowRight className="w-4 h-4 text-gray-400 flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity mt-1" />
                </div>

                <div className="flex items-center gap-4 mt-2 text-xs text-gray-500 dark:text-gray-400 flex-wrap">
                  <span className="flex items-center gap-1.5">
                    <CalendarDays className="w-3.5 h-3.5" />
                    {format(new Date(m.date + 'T00:00:00'), 'MMM d, yyyy')}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5" />
                    {m.start_time?.slice(0, 5)} – {m.end_time?.slice(0, 5)}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Users className="w-3.5 h-3.5" />
                    {m.participant_count} participants
                  </span>
                  {m.location && (
                    <span className="flex items-center gap-1.5">
                      <MapPin className="w-3.5 h-3.5" />
                      {m.location.hall || m.location.room || m.location.building || 'Location set'}
                    </span>
                  )}
                </div>

                {/* Response stats */}
                {!isEmployee && (
                  <div className="flex items-center gap-3 mt-2">
                    <div className="flex items-center gap-1.5 text-xs">
                      <div className="w-2 h-2 rounded-full bg-green-500" />
                      <span className="text-gray-600 dark:text-gray-400">{m.accepted_count} accepted</span>
                    </div>
                    <div className="flex items-center gap-1.5 text-xs">
                      <div className="w-2 h-2 rounded-full bg-red-500" />
                      <span className="text-gray-600 dark:text-gray-400">{m.declined_count} declined</span>
                    </div>
                    <div className="flex items-center gap-1.5 text-xs">
                      <div className="w-2 h-2 rounded-full bg-gray-400" />
                      <span className="text-gray-600 dark:text-gray-400">{m.pending_count} pending</span>
                    </div>
                  </div>
                )}

                {/* Employee's own response */}
                {isEmployee && m.my_response && (
                  <div className="mt-2">
                    <span className={clsx(
                      'badge text-xs',
                      m.my_response === 'accepted' ? 'badge-green' :
                      m.my_response === 'declined' ? 'badge-red' : 'badge-yellow'
                    )}>
                      You: {m.my_response}
                    </span>
                  </div>
                )}
              </div>
            </Link>
          ))}
        </div>
      )}

      {/* Pagination */}
      {data && data.total_pages > 1 && (
        <div className="flex items-center justify-between">
          <p className="text-sm text-gray-500 dark:text-gray-400">Page {page} of {data.total_pages}</p>
          <div className="flex gap-2">
            <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary text-xs disabled:opacity-50">Previous</button>
            <button onClick={() => setPage(p => Math.min(data.total_pages, p + 1))} disabled={page === data.total_pages} className="btn-secondary text-xs disabled:opacity-50">Next</button>
          </div>
        </div>
      )}
    </div>
  )
}

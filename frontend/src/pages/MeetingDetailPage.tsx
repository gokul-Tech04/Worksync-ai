import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useParams, Link, useNavigate } from 'react-router-dom'
import {
  ArrowLeft, CalendarDays, Clock, MapPin, Users, QrCode, CheckCircle,
  XCircle, Loader2, RefreshCw, Ban, ClipboardList, Zap,
} from 'lucide-react'
import { meetings as meetingsApi } from '@/api'
import { useAuthStore } from '@/store/authStore'
import { clsx } from 'clsx'
import { format } from 'date-fns'
import toast from 'react-hot-toast'
import type { Meeting, MeetingParticipant } from '@/types'

const statusColors: Record<string, string> = {
  scheduled: 'badge-blue', in_progress: 'badge-green',
  completed: 'badge-gray', cancelled: 'badge-red', postponed: 'badge-yellow',
}

const responseColors: Record<string, string> = {
  accepted: 'badge-green', declined: 'badge-red',
  pending: 'badge-yellow', maybe: 'badge-gray',
}

export default function MeetingDetailPage() {
  const { id } = useParams<{ id: string }>()
  const { user } = useAuthStore()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const [activeTab, setActiveTab] = useState<'overview' | 'participants' | 'attendance' | 'qr'>('overview')

  const { data: meeting, isLoading } = useQuery<Meeting>({
    queryKey: ['meeting', id],
    queryFn: () => meetingsApi.get(id!),
    enabled: !!id,
  })

  const { data: participants } = useQuery<MeetingParticipant[]>({
    queryKey: ['meeting-participants', id],
    queryFn: () => meetingsApi.getParticipants(id!),
    enabled: !!id && activeTab === 'participants',
  })

  const { data: qrData, refetch: fetchQr, isFetching: qrLoading } = useQuery({
    queryKey: ['meeting-qr', id],
    queryFn: () => meetingsApi.generateQr(id!),
    enabled: false,
  })

  const { data: attendanceData } = useQuery({
    queryKey: ['meeting-attendance', id],
    queryFn: () => meetingsApi.getAttendance(id!),
    enabled: !!id && activeTab === 'attendance',
  })

  const respondMut = useMutation({
    mutationFn: (response: string) => meetingsApi.respond(id!, response),
    onSuccess: (data) => {
      toast.success(`Response: ${data.response}`)
      qc.invalidateQueries({ queryKey: ['meeting', id] })
    },
    onError: () => toast.error('Failed to submit response'),
  })

  const cancelMut = useMutation({
    mutationFn: (reason: string) => meetingsApi.cancel(id!, reason),
    onSuccess: () => {
      toast.success('Meeting cancelled')
      qc.invalidateQueries({ queryKey: ['meeting', id] })
    },
    onError: () => toast.error('Failed to cancel meeting'),
  })

  if (isLoading) return (
    <div className="flex items-center justify-center h-48">
      <Loader2 className="w-6 h-6 animate-spin text-brand-500" />
    </div>
  )
  if (!meeting) return <div className="text-center py-16 text-gray-500">Meeting not found</div>

  const isEmployee = user?.role === 'employee'
  const canManage = !isEmployee

  const tabs = [
    { key: 'overview', label: 'Overview' },
    { key: 'participants', label: `Participants (${meeting.participant_count})` },
    { key: 'attendance', label: 'Attendance' },
    { key: 'qr', label: 'QR Code' },
  ]

  return (
    <div className="space-y-5 animate-fade-in max-w-4xl">
      {/* Back */}
      <Link to="/app/meetings" className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700 dark:hover:text-gray-300">
        <ArrowLeft className="w-4 h-4" /> Back to Meetings
      </Link>

      {/* Header */}
      <div className="card p-5">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap mb-2">
              <span className="text-xs text-gray-500 dark:text-gray-400 font-medium">{meeting.meeting_number}</span>
              <span className={clsx(statusColors[meeting.status] || 'badge-gray', 'badge')}>{meeting.status?.replace('_', ' ')}</span>
              <span className="badge badge-purple">{meeting.meeting_type?.replace('_', ' ')}</span>
              {(meeting.priority === 'emergency' || meeting.priority === 'urgent') && (
                <span className="badge-red badge font-bold">⚠ {meeting.priority.toUpperCase()}</span>
              )}
            </div>
            <h1 className="text-xl font-bold text-gray-900 dark:text-gray-100">{meeting.title}</h1>
            {meeting.description && (
              <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">{meeting.description}</p>
            )}
          </div>
        </div>

        {/* Meta info */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-4 pt-4 border-t border-gray-100 dark:border-gray-800">
          <div className="flex flex-col gap-1">
            <span className="text-xs text-gray-500 dark:text-gray-400">Date</span>
            <span className="text-sm font-medium flex items-center gap-1.5">
              <CalendarDays className="w-3.5 h-3.5 text-brand-500" />
              {format(new Date(meeting.date + 'T00:00:00'), 'MMM d, yyyy')}
            </span>
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-xs text-gray-500 dark:text-gray-400">Time</span>
            <span className="text-sm font-medium flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-brand-500" />
              {meeting.start_time?.slice(0,5)} – {meeting.end_time?.slice(0,5)}
            </span>
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-xs text-gray-500 dark:text-gray-400">Participants</span>
            <span className="text-sm font-medium flex items-center gap-1.5">
              <Users className="w-3.5 h-3.5 text-brand-500" />
              {meeting.participant_count}
            </span>
          </div>
          {meeting.location && (
            <div className="flex flex-col gap-1">
              <span className="text-xs text-gray-500 dark:text-gray-400">Location</span>
              <span className="text-sm font-medium flex items-center gap-1.5 truncate">
                <MapPin className="w-3.5 h-3.5 text-brand-500 flex-shrink-0" />
                {meeting.location.hall || meeting.location.room || meeting.location.building || 'See details'}
              </span>
            </div>
          )}
        </div>

        {/* Response buttons (employees only) */}
        {isEmployee && meeting.status === 'scheduled' && (
          <div className="flex items-center gap-3 mt-4 pt-4 border-t border-gray-100 dark:border-gray-800">
            <span className="text-sm text-gray-600 dark:text-gray-400">Your response:</span>
            {meeting.my_response && (
              <span className={clsx(responseColors[meeting.my_response] || 'badge-gray', 'badge')}>
                {meeting.my_response}
              </span>
            )}
            <div className="flex gap-2 ml-auto">
              <button
                onClick={() => respondMut.mutate('accepted')}
                disabled={respondMut.isPending || meeting.my_response === 'accepted'}
                className="btn-secondary text-xs border-green-300 text-green-700 hover:bg-green-50 disabled:opacity-50"
              >
                <CheckCircle className="w-3.5 h-3.5" /> Accept
              </button>
              <button
                onClick={() => respondMut.mutate('declined')}
                disabled={respondMut.isPending || meeting.my_response === 'declined'}
                className="btn-secondary text-xs border-red-300 text-red-700 hover:bg-red-50 disabled:opacity-50"
              >
                <XCircle className="w-3.5 h-3.5" /> Decline
              </button>
            </div>
          </div>
        )}

        {/* Admin actions */}
        {canManage && meeting.status === 'scheduled' && (
          <div className="flex items-center gap-3 mt-4 pt-4 border-t border-gray-100 dark:border-gray-800">
            <button
              onClick={() => {
                const reason = prompt('Cancellation reason (optional):') ?? ''
                cancelMut.mutate(reason)
              }}
              disabled={cancelMut.isPending}
              className="btn-secondary text-xs border-red-300 text-red-700 hover:bg-red-50"
            >
              <Ban className="w-3.5 h-3.5" /> Cancel Meeting
            </button>
            <Link to={`/app/meetings/${id}/attendance`} className="btn-secondary text-xs ml-auto">
              <ClipboardList className="w-3.5 h-3.5" /> Manage Attendance
            </Link>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200 dark:border-gray-800">
        <div className="flex gap-1">
          {tabs.map(tab => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key as any)}
              className={clsx(
                'px-4 py-2.5 text-sm font-medium border-b-2 transition-colors',
                activeTab === tab.key
                  ? 'border-brand-500 text-brand-600 dark:text-brand-400'
                  : 'border-transparent text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200'
              )}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab content */}
      {activeTab === 'overview' && (
        <div className="space-y-4">
          {meeting.agenda && (
            <div className="card p-5">
              <h3 className="section-title mb-3">Agenda</h3>
              <p className="text-sm text-gray-600 dark:text-gray-400 whitespace-pre-wrap">{meeting.agenda}</p>
            </div>
          )}
          {/* Response summary */}
          <div className="card p-5">
            <h3 className="section-title mb-4">Response Summary</h3>
            <div className="grid grid-cols-3 gap-4">
              {[
                { label: 'Accepted', value: meeting.accepted_count, color: 'text-green-600' },
                { label: 'Declined', value: meeting.declined_count, color: 'text-red-600' },
                { label: 'Pending', value: meeting.pending_count, color: 'text-amber-600' },
              ].map(item => (
                <div key={item.label} className="text-center p-3 rounded-xl bg-gray-50 dark:bg-gray-800">
                  <p className={clsx('text-2xl font-bold', item.color)}>{item.value}</p>
                  <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">{item.label}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'participants' && (
        <div className="card overflow-hidden">
          {!participants ? (
            <div className="flex items-center justify-center h-32">
              <Loader2 className="w-5 h-5 animate-spin text-brand-500" />
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100 dark:border-gray-800">
                  <th className="text-left px-5 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Name</th>
                  <th className="text-left px-5 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider hidden md:table-cell">Department</th>
                  <th className="text-left px-5 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Response</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50 dark:divide-gray-800/50">
                {participants.map((p: MeetingParticipant) => (
                  <tr key={p.employee_id} className="hover:bg-gray-50 dark:hover:bg-gray-800/50">
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-8 h-8 rounded-full bg-brand-100 dark:bg-brand-900/30 flex items-center justify-center text-xs font-bold text-brand-700 dark:text-brand-300">
                          {p.full_name?.[0]}
                        </div>
                        <div>
                          <p className="font-medium text-gray-900 dark:text-gray-100">{p.full_name}</p>
                          <p className="text-xs text-gray-500">{p.employee_number}</p>
                        </div>
                        {p.is_organizer && <span className="badge badge-purple text-xs">Organizer</span>}
                      </div>
                    </td>
                    <td className="px-5 py-3 hidden md:table-cell text-gray-600 dark:text-gray-400">{p.department_name || '—'}</td>
                    <td className="px-5 py-3">
                      <span className={clsx(responseColors[p.response] || 'badge-gray', 'badge')}>
                        {p.response}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {activeTab === 'attendance' && (
        <div className="space-y-4">
          {!attendanceData ? (
            <div className="card flex items-center justify-center h-32">
              <Loader2 className="w-5 h-5 animate-spin text-brand-500" />
            </div>
          ) : (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                {[
                  { label: 'Present', value: attendanceData.present, color: 'bg-green-500' },
                  { label: 'Late', value: attendanceData.late, color: 'bg-yellow-500' },
                  { label: 'Absent', value: attendanceData.absent, color: 'bg-red-500' },
                  { label: 'Excused', value: attendanceData.excused, color: 'bg-gray-400' },
                ].map(item => (
                  <div key={item.label} className="card p-4 text-center">
                    <div className={clsx('w-2 h-2 rounded-full mx-auto mb-2', item.color)} />
                    <p className="text-2xl font-bold text-gray-900 dark:text-white">{item.value}</p>
                    <p className="text-xs text-gray-500">{item.label}</p>
                  </div>
                ))}
              </div>
              <div className="card p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="section-title">Attendance Rate</h3>
                  <span className="text-2xl font-bold text-brand-600 dark:text-brand-400">
                    {attendanceData.attendance_percentage}%
                  </span>
                </div>
                <div className="w-full h-2 bg-gray-100 dark:bg-gray-800 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-brand-500 rounded-full transition-all duration-700"
                    style={{ width: `${attendanceData.attendance_percentage}%` }}
                  />
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {activeTab === 'qr' && (
        <div className="card p-6 text-center">
          <h3 className="section-title mb-2">Meeting Attendance QR</h3>
          <p className="text-sm text-gray-500 dark:text-gray-400 mb-5">
            Display this QR code for employees to scan and check in
          </p>
          {!qrData ? (
            <button onClick={() => fetchQr()} disabled={qrLoading} className="btn-primary">
              {qrLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <QrCode className="w-4 h-4" />}
              Generate QR Code
            </button>
          ) : (
            <div className="flex flex-col items-center gap-4">
              <img src={qrData.qr_code_data} alt="Meeting QR" className="w-64 h-64 rounded-2xl border-4 border-gray-100 dark:border-gray-800" />
              <p className="text-xs text-gray-500">
                Expires: {qrData.expires_at ? format(new Date(qrData.expires_at), 'PPp') : 'End of meeting'}
              </p>
              <div className="flex gap-2">
                <button onClick={() => fetchQr()} className="btn-secondary text-sm">
                  <RefreshCw className="w-4 h-4" /> Refresh
                </button>
                <button
                  onClick={() => {
                    const a = document.createElement('a')
                    a.href = qrData.qr_code_data
                    a.download = `meeting-qr-${id}.png`
                    a.click()
                  }}
                  className="btn-primary text-sm"
                >
                  <QrCode className="w-4 h-4" /> Download
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

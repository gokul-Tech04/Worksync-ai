import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  Users, CalendarDays, Building2, Clock, TrendingUp, AlertTriangle,
  CheckCircle2, Bell, FileText, ArrowRight, Loader2, Zap,
  CalendarCheck, UserCheck,
} from 'lucide-react'
import { dashboard } from '@/api'
import { useAuthStore } from '@/store/authStore'
import { clsx } from 'clsx'
import { format } from 'date-fns'
import type { AdminDashboard, EmployeeDashboard } from '@/types'

// ─── Priority badge colors ───────────────────────────────────────────────────
const priorityColors: Record<string, string> = {
  emergency: 'badge-red',
  urgent: 'badge-red',
  high: 'badge-yellow',
  normal: 'badge-blue',
  low: 'badge-gray',
}

const statusColors: Record<string, string> = {
  scheduled: 'badge-blue',
  in_progress: 'badge-green',
  completed: 'badge-gray',
  cancelled: 'badge-red',
  postponed: 'badge-yellow',
}

// ─── Stat Card ────────────────────────────────────────────────────────────────
function StatCard({
  label, value, icon: Icon, trend, color,
}: {
  label: string; value: string | number; icon: React.ElementType; trend?: string; color: string
}) {
  return (
    <div className="stat-card">
      <div className="flex items-center justify-between">
        <div className={clsx('p-2.5 rounded-xl', color)}>
          <Icon className="w-4 h-4 text-white" />
        </div>
        {trend && (
          <span className={clsx('text-xs font-medium', trend.startsWith('+') ? 'text-green-600' : 'text-red-600')}>
            {trend}
          </span>
        )}
      </div>
      <div>
        <p className="text-2xl font-bold text-gray-900 dark:text-white">{value}</p>
        <p className="text-sm text-gray-500 dark:text-gray-400">{label}</p>
      </div>
    </div>
  )
}

// ─── Admin Dashboard ─────────────────────────────────────────────────────────
function AdminDashboardView() {
  const { data, isLoading } = useQuery<AdminDashboard>({
    queryKey: ['dashboard', 'admin'],
    queryFn: dashboard.admin,
    refetchInterval: 60000,
  })

  if (isLoading) return <LoadingSkeleton />

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            {format(new Date(), "EEEE, MMMM d, yyyy")}
          </p>
        </div>
        <Link to="/app/meetings/new" className="btn-primary">
          <CalendarDays className="w-4 h-4" />
          Schedule Meeting
        </Link>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Employees" value={data?.total_employees ?? 0} icon={Users} color="bg-brand-500" />
        <StatCard label="Active Employees" value={data?.active_employees ?? 0} icon={UserCheck} color="bg-green-500" />
        <StatCard label="Today's Meetings" value={data?.todays_meetings ?? 0} icon={CalendarCheck} color="bg-orange-500" />
        <StatCard label="Upcoming Meetings" value={data?.upcoming_meetings ?? 0} icon={CalendarDays} color="bg-purple-500" />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Departments" value={data?.total_departments ?? 0} icon={Building2} color="bg-cyan-500" />
        <StatCard label="Shifts" value={data?.total_shifts ?? 0} icon={Clock} color="bg-teal-500" />
        <StatCard label="Pending Tasks" value={data?.pending_tasks ?? 0} icon={FileText} color="bg-amber-500" />
        <StatCard label="Announcements" value={data?.active_announcements ?? 0} icon={Bell} color="bg-pink-500" />
      </div>

      {/* Recent meetings */}
      <div className="card p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="section-title">Recent Meetings</h2>
          <Link to="/app/meetings" className="text-sm text-brand-600 dark:text-brand-400 hover:underline flex items-center gap-1">
            View all <ArrowRight className="w-3 h-3" />
          </Link>
        </div>

        {data?.recent_meetings.length === 0 ? (
          <p className="text-sm text-gray-500 dark:text-gray-400 text-center py-8">No meetings yet. Schedule your first meeting!</p>
        ) : (
          <div className="space-y-2">
            {data?.recent_meetings.map(m => (
              <Link
                key={m.id}
                to={`/app/meetings/${m.id}`}
                className="flex items-center gap-4 p-3 rounded-xl hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors group"
              >
                <div className="w-10 h-10 rounded-xl bg-brand-50 dark:bg-brand-950/30 flex items-center justify-center flex-shrink-0">
                  <CalendarDays className="w-4 h-4 text-brand-600 dark:text-brand-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">{m.title}</p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {m.date} · {m.start_time?.slice(0, 5)} · {m.meeting_number}
                  </p>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  <span className={clsx(statusColors[m.status ?? ''] || 'badge-gray', 'badge')}>
                    {m.status?.replace('_', ' ')}
                  </span>
                  <span className={clsx(priorityColors[m.priority ?? ''] || 'badge-gray', 'badge')}>
                    {m.priority}
                  </span>
                </div>
                <ArrowRight className="w-4 h-4 text-gray-400 group-hover:text-brand-500 opacity-0 group-hover:opacity-100 transition-all" />
              </Link>
            ))}
          </div>
        )}
      </div>

      {/* Quick links */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {[
          { to: '/app/employees/new', label: 'Add Employee', desc: 'Onboard new team members', icon: Users, color: 'from-brand-500 to-brand-600' },
          { to: '/app/announcements', label: 'Post Announcement', desc: 'Broadcast org-wide messages', icon: Bell, color: 'from-orange-500 to-orange-600' },
          { to: '/app/ai', label: 'AI Assistant', desc: 'Get intelligent insights', icon: Zap, color: 'from-purple-500 to-purple-600' },
        ].map(item => (
          <Link key={item.to} to={item.to} className="card-hover p-5 flex items-center gap-4">
            <div className={clsx('p-2.5 rounded-xl bg-gradient-to-br', item.color)}>
              <item.icon className="w-5 h-5 text-white" />
            </div>
            <div>
              <p className="font-medium text-gray-900 dark:text-gray-100">{item.label}</p>
              <p className="text-xs text-gray-500 dark:text-gray-400">{item.desc}</p>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}

// ─── Employee Dashboard ───────────────────────────────────────────────────────
function EmployeeDashboardView() {
  const { user } = useAuthStore()
  const { data, isLoading } = useQuery<EmployeeDashboard>({
    queryKey: ['dashboard', 'employee'],
    queryFn: dashboard.employee,
    refetchInterval: 60000,
  })

  if (isLoading) return <LoadingSkeleton />

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="page-title">
          Good {new Date().getHours() < 12 ? 'morning' : new Date().getHours() < 17 ? 'afternoon' : 'evening'},{' '}
          {data?.full_name?.split(' ')[0] ?? 'there'}!
        </h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
          {format(new Date(), "EEEE, MMMM d, yyyy")} · Employee #{data?.employee_number}
        </p>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Today's Meetings" value={data?.todays_meetings.length ?? 0} icon={CalendarCheck} color="bg-brand-500" />
        <StatCard label="Unread Notifications" value={data?.unread_notifications ?? 0} icon={Bell} color="bg-orange-500" />
        <StatCard label="Active Tasks" value={data?.active_tasks ?? 0} icon={CheckCircle2} color="bg-green-500" />
        <StatCard label="Next Meeting" value={data?.next_meeting ? 'Scheduled' : 'None'} icon={CalendarDays} color="bg-purple-500" />
      </div>

      {/* Next meeting */}
      {data?.next_meeting && (
        <div className="card p-5 border-l-4 border-l-brand-500">
          <p className="text-xs font-semibold text-brand-600 dark:text-brand-400 uppercase tracking-wider mb-2">Next Meeting</p>
          <h3 className="font-semibold text-gray-900 dark:text-gray-100">{data.next_meeting.title}</h3>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            {data.next_meeting.date} at {data.next_meeting.start_time?.slice(0, 5)}
          </p>
          <Link to={`/app/meetings/${data.next_meeting.id}`} className="btn-primary mt-3 text-xs">
            View Details <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      )}

      {/* Today's meetings */}
      <div className="card p-5">
        <h2 className="section-title mb-4">Today's Meetings</h2>
        {data?.todays_meetings.length === 0 ? (
          <p className="text-sm text-gray-500 dark:text-gray-400 text-center py-6">No meetings today</p>
        ) : (
          <div className="space-y-2">
            {data?.todays_meetings.map(m => (
              <Link key={m.id} to={`/app/meetings/${m.id}`} className="flex items-center gap-4 p-3 rounded-xl hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors">
                <div className="w-10 h-10 rounded-xl bg-brand-50 dark:bg-brand-950/30 flex items-center justify-center">
                  <CalendarDays className="w-4 h-4 text-brand-600 dark:text-brand-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 dark:text-gray-100 truncate">{m.title}</p>
                  <p className="text-xs text-gray-500">{m.start_time?.slice(0,5)} - {m.end_time?.slice(0,5)}</p>
                </div>
                <span className={clsx(statusColors[m.status ?? ''] || 'badge-gray', 'badge')}>{m.status}</span>
              </Link>
            ))}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Link to="/app/meetings" className="card-hover p-5 flex items-center gap-4">
          <div className="p-2.5 rounded-xl bg-brand-100 dark:bg-brand-900/30">
            <CalendarDays className="w-5 h-5 text-brand-600 dark:text-brand-400" />
          </div>
          <div>
            <p className="font-medium text-gray-900 dark:text-gray-100">My Meetings</p>
            <p className="text-xs text-gray-500">View all scheduled meetings</p>
          </div>
        </Link>
        <Link to="/app/ai" className="card-hover p-5 flex items-center gap-4">
          <div className="p-2.5 rounded-xl bg-purple-100 dark:bg-purple-900/30">
            <Zap className="w-5 h-5 text-purple-600 dark:text-purple-400" />
          </div>
          <div>
            <p className="font-medium text-gray-900 dark:text-gray-100">AI Assistant</p>
            <p className="text-xs text-gray-500">Ask questions about your schedule</p>
          </div>
        </Link>
      </div>
    </div>
  )
}

function LoadingSkeleton() {
  return (
    <div className="space-y-6 animate-fade-in">
      <div className="h-8 w-48 skeleton rounded-lg" />
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[1,2,3,4].map(i => <div key={i} className="h-28 skeleton rounded-xl" />)}
      </div>
      <div className="h-64 skeleton rounded-xl" />
    </div>
  )
}

export default function DashboardPage() {
  const { user } = useAuthStore()
  const isAdmin = ['super_admin', 'company_admin', 'hr', 'supervisor'].includes(user?.role ?? '')

  return isAdmin ? <AdminDashboardView /> : <EmployeeDashboardView />
}

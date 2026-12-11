import { useQuery } from '@tanstack/react-query'
import { useParams, Link } from 'react-router-dom'
import { ArrowLeft, QrCode, Mail, Phone, Building2, Clock, Calendar, Loader2, RefreshCw } from 'lucide-react'
import { employees as empApi } from '@/api'
import { clsx } from 'clsx'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import toast from 'react-hot-toast'

const statusColors: Record<string, string> = {
  active: 'badge-green', inactive: 'badge-gray',
  on_leave: 'badge-yellow', suspended: 'badge-red', resigned: 'badge-gray',
}

export default function EmployeeDetailPage() {
  const { id } = useParams<{ id: string }>()
  const qc = useQueryClient()

  const { data: emp, isLoading } = useQuery({
    queryKey: ['employee', id],
    queryFn: () => empApi.get(id!),
    enabled: !!id,
  })

  const qrMut = useMutation({
    mutationFn: () => empApi.regenerateQr(id!),
    onSuccess: () => { toast.success('QR code regenerated'); qc.invalidateQueries({ queryKey: ['employee', id] }) },
    onError: () => toast.error('Failed to regenerate QR'),
  })

  if (isLoading) return (
    <div className="flex items-center justify-center h-48">
      <Loader2 className="w-6 h-6 animate-spin text-brand-500" />
    </div>
  )

  if (!emp) return <div className="text-center py-16 text-gray-500">Employee not found</div>

  return (
    <div className="space-y-5 animate-fade-in max-w-4xl">
      {/* Back */}
      <Link to="/app/employees" className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700 dark:hover:text-gray-300">
        <ArrowLeft className="w-4 h-4" /> Back to Employees
      </Link>

      {/* Header card */}
      <div className="card p-6 flex items-start gap-5">
        <div className="w-20 h-20 rounded-2xl bg-brand-100 dark:bg-brand-900/30 flex items-center justify-center text-2xl font-bold text-brand-700 dark:text-brand-300 flex-shrink-0">
          {emp.first_name?.[0]}{emp.last_name?.[0]}
        </div>
        <div className="flex-1">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-xl font-bold text-gray-900 dark:text-gray-100">
                {emp.first_name} {emp.last_name}
              </h1>
              <p className="text-brand-600 dark:text-brand-400 font-medium text-sm mt-0.5">
                {emp.designation || 'No designation'}
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-400">#{emp.employee_number}</p>
            </div>
            <span className={clsx(statusColors[emp.status] || 'badge-gray', 'badge text-sm')}>
              {emp.status?.replace('_', ' ')}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3 mt-4">
            {emp.email && (
              <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                <Mail className="w-4 h-4 flex-shrink-0" /> {emp.email}
              </div>
            )}
            {emp.phone && (
              <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                <Phone className="w-4 h-4 flex-shrink-0" /> {emp.phone}
              </div>
            )}
            {emp.department_name && (
              <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                <Building2 className="w-4 h-4 flex-shrink-0" /> {emp.department_name}
              </div>
            )}
            {emp.shift_name && (
              <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                <Clock className="w-4 h-4 flex-shrink-0" /> {emp.shift_name}
              </div>
            )}
            {emp.joining_date && (
              <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                <Calendar className="w-4 h-4 flex-shrink-0" /> Joined {emp.joining_date}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* QR Code card */}
      <div className="card p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="section-title">Employee QR Code</h2>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-0.5">
              Used for meeting attendance check-in
            </p>
          </div>
          <button
            onClick={() => qrMut.mutate()}
            disabled={qrMut.isPending}
            className="btn-secondary text-sm"
          >
            {qrMut.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
            Regenerate
          </button>
        </div>

        {emp.qr_code_data ? (
          <div className="flex flex-col sm:flex-row items-center gap-6">
            <img
              src={emp.qr_code_data}
              alt="Employee QR Code"
              className="w-48 h-48 rounded-xl border-4 border-gray-100 dark:border-gray-800"
            />
            <div className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
              <p>Scan this QR code at meeting check-in kiosks or have a supervisor scan it.</p>
              <p className="font-medium text-gray-900 dark:text-gray-100">
                Employee: {emp.first_name} {emp.last_name}
              </p>
              <p>{emp.employee_number}</p>
              <button
                onClick={() => {
                  const a = document.createElement('a')
                  a.href = emp.qr_code_data!
                  a.download = `qr-${emp.employee_number}.png`
                  a.click()
                }}
                className="btn-primary text-xs mt-2"
              >
                <QrCode className="w-3.5 h-3.5" /> Download QR
              </button>
            </div>
          </div>
        ) : (
          <div className="flex items-center justify-center h-32 bg-gray-50 dark:bg-gray-800 rounded-xl">
            <p className="text-gray-500">No QR code generated yet</p>
          </div>
        )}
      </div>

      {/* Emergency contact */}
      {emp.emergency_contact_name && (
        <div className="card p-5">
          <h2 className="section-title mb-3">Emergency Contact</h2>
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
              <Phone className="w-4 h-4 text-red-600 dark:text-red-400" />
            </div>
            <div>
              <p className="font-medium text-gray-900 dark:text-gray-100">{emp.emergency_contact_name}</p>
              <p className="text-sm text-gray-500 dark:text-gray-400">{emp.emergency_contact_phone || 'No phone'}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

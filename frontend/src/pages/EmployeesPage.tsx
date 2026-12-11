import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { Search, Plus, Filter, QrCode, MoreVertical, UserCheck, UserX, Loader2 } from 'lucide-react'
import { employees as empApi } from '@/api'
import { clsx } from 'clsx'
import toast from 'react-hot-toast'
import type { Employee } from '@/types'

const statusColors: Record<string, string> = {
  active: 'badge-green', inactive: 'badge-gray',
  on_leave: 'badge-yellow', suspended: 'badge-red', resigned: 'badge-gray',
}

export default function EmployeesPage() {
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const qc = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['employees', page, search],
    queryFn: () => empApi.list({ page, page_size: 20, q: search || undefined }),
    placeholderData: prev => prev,
  })

  const deleteMut = useMutation({
    mutationFn: empApi.delete,
    onSuccess: () => { toast.success('Employee removed'); qc.invalidateQueries({ queryKey: ['employees'] }) },
    onError: () => toast.error('Failed to remove employee'),
  })

  return (
    <div className="space-y-5 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-title">Employees</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-0.5">
            {data?.total ?? 0} total employees
          </p>
        </div>
        <Link to="/app/employees/new" className="btn-primary">
          <Plus className="w-4 h-4" /> Add Employee
        </Link>
      </div>

      {/* Search / Filter bar */}
      <div className="card p-4 flex items-center gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            className="input pl-10"
            placeholder="Search by name, email, employee number..."
            value={search}
            onChange={e => { setSearch(e.target.value); setPage(1) }}
          />
        </div>
        <button className="btn-secondary flex-shrink-0">
          <Filter className="w-4 h-4" /> Filter
        </button>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        {isLoading ? (
          <div className="flex items-center justify-center h-48">
            <Loader2 className="w-6 h-6 animate-spin text-brand-500" />
          </div>
        ) : !data?.items.length ? (
          <div className="text-center py-16">
            <UserCheck className="w-12 h-12 text-gray-300 dark:text-gray-700 mx-auto mb-4" />
            <p className="text-gray-500 dark:text-gray-400">No employees found</p>
            <Link to="/app/employees/new" className="btn-primary mt-4 inline-flex">
              <Plus className="w-4 h-4" /> Add First Employee
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100 dark:border-gray-800">
                  <th className="text-left px-5 py-3.5 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Employee</th>
                  <th className="text-left px-5 py-3.5 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider hidden md:table-cell">Department</th>
                  <th className="text-left px-5 py-3.5 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider hidden lg:table-cell">Designation</th>
                  <th className="text-left px-5 py-3.5 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">Status</th>
                  <th className="px-5 py-3.5" />
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50 dark:divide-gray-800/50">
                {data.items.map((emp: Employee) => (
                  <tr key={emp.id} className="hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors group">
                    <td className="px-5 py-3.5">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-full bg-brand-100 dark:bg-brand-900/30 flex items-center justify-center flex-shrink-0 text-sm font-semibold text-brand-700 dark:text-brand-300">
                          {emp.first_name?.[0]}{emp.last_name?.[0]}
                        </div>
                        <div>
                          <Link
                            to={`/app/employees/${emp.id}`}
                            className="font-medium text-gray-900 dark:text-gray-100 hover:text-brand-600 dark:hover:text-brand-400"
                          >
                            {emp.first_name} {emp.last_name}
                          </Link>
                          <p className="text-xs text-gray-500 dark:text-gray-400">{emp.employee_number} · {emp.email || emp.phone || '—'}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-5 py-3.5 hidden md:table-cell text-gray-600 dark:text-gray-400">
                      {emp.department_name || '—'}
                    </td>
                    <td className="px-5 py-3.5 hidden lg:table-cell text-gray-600 dark:text-gray-400">
                      {emp.designation || '—'}
                    </td>
                    <td className="px-5 py-3.5">
                      <span className={clsx(statusColors[emp.status] || 'badge-gray', 'badge')}>
                        {emp.status?.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="flex items-center gap-1 justify-end opacity-0 group-hover:opacity-100 transition-opacity">
                        <Link
                          to={`/app/employees/${emp.id}`}
                          className="p-1.5 rounded-lg text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-700 hover:text-brand-600"
                          title="View details"
                        >
                          <QrCode className="w-4 h-4" />
                        </Link>
                        <button
                          onClick={() => {
                            if (confirm(`Remove ${emp.first_name} ${emp.last_name}?`)) {
                              deleteMut.mutate(emp.id)
                            }
                          }}
                          className="p-1.5 rounded-lg text-gray-500 hover:bg-red-50 dark:hover:bg-red-950/30 hover:text-red-600"
                          title="Delete"
                        >
                          <UserX className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        {data && data.total_pages > 1 && (
          <div className="flex items-center justify-between px-5 py-3 border-t border-gray-100 dark:border-gray-800">
            <p className="text-sm text-gray-500 dark:text-gray-400">
              Page {page} of {data.total_pages}
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                className="btn-secondary text-xs px-3 py-1.5 disabled:opacity-50"
              >
                Previous
              </button>
              <button
                onClick={() => setPage(p => Math.min(data.total_pages, p + 1))}
                disabled={page === data.total_pages}
                className="btn-secondary text-xs px-3 py-1.5 disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

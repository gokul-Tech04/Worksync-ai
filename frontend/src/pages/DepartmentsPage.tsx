import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Plus, Building2, Users, Pencil, Trash2, Loader2 } from 'lucide-react'
import { departments as deptApi } from '@/api'
import toast from 'react-hot-toast'
import type { Department } from '@/types'

export default function DepartmentsPage() {
  const [showModal, setShowModal] = useState(false)
  const [editItem, setEditItem] = useState<Department | null>(null)
  const [name, setName] = useState(''), [desc, setDesc] = useState(''), [code, setCode] = useState('')
  const qc = useQueryClient()

  const { data: depts, isLoading } = useQuery({ queryKey: ['departments'], queryFn: deptApi.list })

  const createMut = useMutation({
    mutationFn: () => deptApi.create({ name, description: desc, department_code: code }),
    onSuccess: () => { toast.success('Department created'); qc.invalidateQueries({ queryKey: ['departments'] }); setShowModal(false); resetForm() },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'Failed'),
  })

  const updateMut = useMutation({
    mutationFn: () => deptApi.update(editItem!.id, { name, description: desc, department_code: code }),
    onSuccess: () => { toast.success('Department updated'); qc.invalidateQueries({ queryKey: ['departments'] }); setShowModal(false); resetForm() },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'Failed'),
  })

  const deleteMut = useMutation({
    mutationFn: deptApi.delete,
    onSuccess: () => { toast.success('Department deleted'); qc.invalidateQueries({ queryKey: ['departments'] }) },
    onError: () => toast.error('Failed to delete'),
  })

  const resetForm = () => { setName(''); setDesc(''); setCode(''); setEditItem(null) }

  const openEdit = (d: Department) => {
    setEditItem(d); setName(d.name); setDesc(d.description || ''); setCode(d.department_code || ''); setShowModal(true)
  }

  return (
    <div className="space-y-5 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="page-title">Departments</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">{depts?.length ?? 0} departments</p>
        </div>
        <button className="btn-primary" onClick={() => { resetForm(); setShowModal(true) }}>
          <Plus className="w-4 h-4" /> New Department
        </button>
      </div>

      {isLoading ? (
        <div className="flex justify-center h-32 items-center"><Loader2 className="w-5 h-5 animate-spin text-brand-500" /></div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {depts?.map((d: Department) => (
            <div key={d.id} className="card-hover p-5 flex flex-col gap-3">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-brand-100 dark:bg-brand-900/30 flex items-center justify-center">
                  <Building2 className="w-5 h-5 text-brand-600 dark:text-brand-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="font-semibold text-gray-900 dark:text-gray-100 truncate">{d.name}</p>
                  {d.department_code && <p className="text-xs text-gray-500">{d.department_code}</p>}
                </div>
              </div>
              {d.description && <p className="text-sm text-gray-500 dark:text-gray-400 line-clamp-2">{d.description}</p>}
              <div className="flex items-center justify-between pt-2 border-t border-gray-100 dark:border-gray-800">
                <div className="flex items-center gap-1.5 text-sm text-gray-600 dark:text-gray-400">
                  <Users className="w-3.5 h-3.5" /> {d.employee_count} employees
                </div>
                <div className="flex gap-1">
                  <button onClick={() => openEdit(d)} className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-500 hover:text-brand-600">
                    <Pencil className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => { if (confirm(`Delete ${d.name}?`)) deleteMut.mutate(d.id) }}
                    className="p-1.5 rounded-lg hover:bg-red-50 dark:hover:bg-red-950/30 text-gray-500 hover:text-red-600"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
          {!depts?.length && (
            <div className="col-span-3 text-center py-16">
              <Building2 className="w-12 h-12 text-gray-300 dark:text-gray-700 mx-auto mb-4" />
              <p className="text-gray-500">No departments yet. Create one to get started.</p>
            </div>
          )}
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4" onClick={() => setShowModal(false)}>
          <div className="bg-white dark:bg-gray-900 rounded-2xl p-6 w-full max-w-md shadow-2xl" onClick={e => e.stopPropagation()}>
            <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100 mb-4">
              {editItem ? 'Edit Department' : 'New Department'}
            </h2>
            <div className="space-y-3">
              <div>
                <label className="label">Name *</label>
                <input value={name} onChange={e => setName(e.target.value)} className="input" placeholder="Production" />
              </div>
              <div>
                <label className="label">Code</label>
                <input value={code} onChange={e => setCode(e.target.value)} className="input" placeholder="PROD" />
              </div>
              <div>
                <label className="label">Description</label>
                <textarea value={desc} onChange={e => setDesc(e.target.value)} className="input min-h-[80px]" placeholder="Department description..." />
              </div>
            </div>
            <div className="flex gap-3 mt-5">
              <button
                onClick={() => (editItem ? updateMut : createMut).mutate()}
                disabled={!name || createMut.isPending || updateMut.isPending}
                className="btn-primary flex-1"
              >
                {(createMut.isPending || updateMut.isPending) && <Loader2 className="w-4 h-4 animate-spin" />}
                {editItem ? 'Update' : 'Create'}
              </button>
              <button onClick={() => { setShowModal(false); resetForm() }} className="btn-secondary flex-1">Cancel</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

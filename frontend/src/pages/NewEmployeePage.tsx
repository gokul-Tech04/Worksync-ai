import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { ArrowLeft, Loader2, UserPlus } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { employees as empApi, departments, shifts } from '@/api'
import toast from 'react-hot-toast'

const schema = z.object({
  first_name: z.string().min(1, 'Required'),
  last_name: z.string().min(1, 'Required'),
  email: z.string().email('Invalid email').optional().or(z.literal('')),
  phone: z.string().optional(),
  department_id: z.string().optional(),
  shift_id: z.string().optional(),
  designation: z.string().optional(),
  branch_location: z.string().optional(),
  joining_date: z.string().optional(),
  emergency_contact_name: z.string().optional(),
  emergency_contact_phone: z.string().optional(),
  create_user_account: z.boolean().default(false),
  initial_password: z.string().optional(),
})

type FormData = z.infer<typeof schema>

export default function NewEmployeePage() {
  const navigate = useNavigate()
  const qc = useQueryClient()

  const { data: depts } = useQuery({ queryKey: ['departments'], queryFn: departments.list })
  const { data: shiftsData } = useQuery({ queryKey: ['shifts'], queryFn: shifts.list })

  const { register, handleSubmit, watch, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { create_user_account: false },
  })

  const createUserAccount = watch('create_user_account')

  const createMut = useMutation({
    mutationFn: (data: FormData) => empApi.create({
      ...data,
      email: data.email || undefined,
    }),
    onSuccess: (emp) => {
      toast.success(`Employee ${emp.employee_number} created!`)
      qc.invalidateQueries({ queryKey: ['employees'] })
      navigate(`/app/employees/${emp.id}`)
    },
    onError: (err: any) => {
      toast.error(err?.response?.data?.detail || 'Failed to create employee')
    },
  })

  return (
    <div className="max-w-2xl space-y-5 animate-fade-in">
      <Link to="/app/employees" className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700 dark:hover:text-gray-300">
        <ArrowLeft className="w-4 h-4" /> Back to Employees
      </Link>

      <div>
        <h1 className="page-title flex items-center gap-3">
          <UserPlus className="w-7 h-7 text-brand-500" />
          Add New Employee
        </h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
          Employee ID and QR code will be auto-generated
        </p>
      </div>

      <form onSubmit={handleSubmit(d => createMut.mutate(d))} className="space-y-5">
        {/* Personal Info */}
        <div className="card p-5 space-y-4">
          <h2 className="section-title">Personal Information</h2>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">First Name *</label>
              <input {...register('first_name')} className="input" placeholder="John" />
              {errors.first_name && <p className="text-red-500 text-xs mt-1">{errors.first_name.message}</p>}
            </div>
            <div>
              <label className="label">Last Name *</label>
              <input {...register('last_name')} className="input" placeholder="Smith" />
              {errors.last_name && <p className="text-red-500 text-xs mt-1">{errors.last_name.message}</p>}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Email</label>
              <input {...register('email')} type="email" className="input" placeholder="john@company.com" />
              {errors.email && <p className="text-red-500 text-xs mt-1">{errors.email.message}</p>}
            </div>
            <div>
              <label className="label">Phone</label>
              <input {...register('phone')} className="input" placeholder="+91 9876543210" />
            </div>
          </div>
        </div>

        {/* Work Info */}
        <div className="card p-5 space-y-4">
          <h2 className="section-title">Work Information</h2>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Department</label>
              <select {...register('department_id')} className="input">
                <option value="">Select department</option>
                {depts?.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Shift</label>
              <select {...register('shift_id')} className="input">
                <option value="">Select shift</option>
                {shiftsData?.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Designation / Role</label>
              <input {...register('designation')} className="input" placeholder="Machine Operator" />
            </div>
            <div>
              <label className="label">Branch / Location</label>
              <input {...register('branch_location')} className="input" placeholder="Chennai Plant A" />
            </div>
          </div>
          <div>
            <label className="label">Joining Date</label>
            <input {...register('joining_date')} type="date" className="input" />
          </div>
        </div>

        {/* Emergency Contact */}
        <div className="card p-5 space-y-4">
          <h2 className="section-title">Emergency Contact</h2>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Contact Name</label>
              <input {...register('emergency_contact_name')} className="input" placeholder="Jane Smith" />
            </div>
            <div>
              <label className="label">Contact Phone</label>
              <input {...register('emergency_contact_phone')} className="input" placeholder="+91 9876543210" />
            </div>
          </div>
        </div>

        {/* User Account */}
        <div className="card p-5 space-y-4">
          <div className="flex items-center gap-3">
            <input
              {...register('create_user_account')}
              type="checkbox"
              id="create_user_account"
              className="w-4 h-4 rounded accent-brand-600"
            />
            <label htmlFor="create_user_account" className="text-sm font-medium text-gray-700 dark:text-gray-300 cursor-pointer">
              Create login account for this employee
            </label>
          </div>
          {createUserAccount && (
            <div>
              <label className="label">Initial Password *</label>
              <input {...register('initial_password')} type="password" className="input" placeholder="Temporary password" />
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-3">
          <button type="submit" disabled={isSubmitting} className="btn-primary">
            {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <UserPlus className="w-4 h-4" />}
            Create Employee
          </button>
          <Link to="/app/employees" className="btn-secondary">Cancel</Link>
        </div>
      </form>
    </div>
  )
}

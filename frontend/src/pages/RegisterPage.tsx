import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Zap, Eye, EyeOff, Loader2, Building2 } from 'lucide-react'
import { auth } from '@/api'
import { useAuthStore } from '@/store/authStore'
import toast from 'react-hot-toast'

const schema = z.object({
  org_name: z.string().min(2, 'Organization name is required'),
  industry: z.string().optional(),
  admin_first_name: z.string().min(1, 'First name is required'),
  admin_last_name: z.string().min(1, 'Last name is required'),
  admin_email: z.string().email('Enter a valid email'),
  admin_password: z.string().min(8, 'Password must be at least 8 characters'),
  confirm_password: z.string(),
}).refine(d => d.admin_password === d.confirm_password, {
  message: "Passwords don't match",
  path: ['confirm_password'],
})

type FormData = z.infer<typeof schema>

const industries = [
  'Manufacturing', 'Construction', 'Logistics & Warehousing',
  'Healthcare & Hospitals', 'Mining', 'Agriculture', 'Oil & Gas',
  'Automotive', 'Textile', 'Food Processing', 'Other',
]

export default function RegisterPage() {
  const [showPass, setShowPass] = useState(false)
  const navigate = useNavigate()
  const { setAccessToken, setUser } = useAuthStore()

  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
  })

  const onSubmit = async (data: FormData) => {
    try {
      const response = await auth.register(data)
      setAccessToken(response.access_token)
      setUser(response.user)
      toast.success('Organization created! Welcome to WorkSync AI.')
      navigate('/app/dashboard')
    } catch (err: any) {
      const msg = err?.response?.data?.detail || 'Registration failed. Please try again.'
      toast.error(msg)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-brand-950 via-brand-900 to-slate-900 flex items-center justify-center p-4">
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-96 h-96 bg-brand-500/20 rounded-full blur-3xl" />
        <div className="absolute -bottom-40 -left-40 w-96 h-96 bg-indigo-500/20 rounded-full blur-3xl" />
      </div>

      <div className="relative w-full max-w-lg">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-brand-500 shadow-lg shadow-brand-500/30 mb-4">
            <Zap className="w-7 h-7 text-white" />
          </div>
          <h1 className="text-2xl font-bold text-white">WorkSync AI</h1>
          <p className="text-brand-300 text-sm mt-1">Register your organization</p>
        </div>

        <div className="bg-white/10 backdrop-blur-xl border border-white/20 rounded-2xl p-8 shadow-2xl">
          <h2 className="text-xl font-semibold text-white mb-6 flex items-center gap-2">
            <Building2 className="w-5 h-5 text-brand-300" />
            Create Organization Account
          </h2>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            {/* Org info */}
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2">
                <label className="block text-xs font-medium text-white/70 mb-1">Organization Name *</label>
                <input
                  {...register('org_name')}
                  placeholder="ACME Manufacturing Ltd."
                  className="w-full px-3 py-2.5 rounded-lg bg-white/10 border border-white/20 text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-brand-400 text-sm"
                />
                {errors.org_name && <p className="text-red-400 text-xs mt-1">{errors.org_name.message}</p>}
              </div>
              <div className="col-span-2">
                <label className="block text-xs font-medium text-white/70 mb-1">Industry</label>
                <select
                  {...register('industry')}
                  className="w-full px-3 py-2.5 rounded-lg bg-white/10 border border-white/20 text-white focus:outline-none focus:ring-2 focus:ring-brand-400 text-sm"
                >
                  <option value="" className="bg-gray-900">Select industry</option>
                  {industries.map(i => (
                    <option key={i} value={i} className="bg-gray-900">{i}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="border-t border-white/10 pt-4">
              <p className="text-xs font-medium text-white/50 mb-3 uppercase tracking-wider">Admin Account</p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-white/70 mb-1">First Name *</label>
                  <input
                    {...register('admin_first_name')}
                    placeholder="John"
                    className="w-full px-3 py-2.5 rounded-lg bg-white/10 border border-white/20 text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-brand-400 text-sm"
                  />
                  {errors.admin_first_name && <p className="text-red-400 text-xs mt-1">{errors.admin_first_name.message}</p>}
                </div>
                <div>
                  <label className="block text-xs font-medium text-white/70 mb-1">Last Name *</label>
                  <input
                    {...register('admin_last_name')}
                    placeholder="Smith"
                    className="w-full px-3 py-2.5 rounded-lg bg-white/10 border border-white/20 text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-brand-400 text-sm"
                  />
                  {errors.admin_last_name && <p className="text-red-400 text-xs mt-1">{errors.admin_last_name.message}</p>}
                </div>
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-white/70 mb-1">Email *</label>
              <input
                {...register('admin_email')}
                type="email"
                placeholder="admin@company.com"
                className="w-full px-3 py-2.5 rounded-lg bg-white/10 border border-white/20 text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-brand-400 text-sm"
              />
              {errors.admin_email && <p className="text-red-400 text-xs mt-1">{errors.admin_email.message}</p>}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-white/70 mb-1">Password *</label>
                <div className="relative">
                  <input
                    {...register('admin_password')}
                    type={showPass ? 'text' : 'password'}
                    placeholder="••••••••"
                    className="w-full px-3 py-2.5 pr-10 rounded-lg bg-white/10 border border-white/20 text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-brand-400 text-sm"
                  />
                  <button type="button" onClick={() => setShowPass(!showPass)} className="absolute right-3 top-1/2 -translate-y-1/2 text-white/40">
                    {showPass ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
                {errors.admin_password && <p className="text-red-400 text-xs mt-1">{errors.admin_password.message}</p>}
              </div>
              <div>
                <label className="block text-xs font-medium text-white/70 mb-1">Confirm *</label>
                <input
                  {...register('confirm_password')}
                  type="password"
                  placeholder="••••••••"
                  className="w-full px-3 py-2.5 rounded-lg bg-white/10 border border-white/20 text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-brand-400 text-sm"
                />
                {errors.confirm_password && <p className="text-red-400 text-xs mt-1">{errors.confirm_password.message}</p>}
              </div>
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full flex items-center justify-center gap-2 py-3 px-4 bg-brand-500 hover:bg-brand-400 disabled:opacity-70 text-white font-semibold rounded-xl transition-all mt-2 shadow-lg shadow-brand-500/30"
            >
              {isSubmitting && <Loader2 className="w-4 h-4 animate-spin" />}
              Create Organization
            </button>
          </form>

          <p className="text-center text-white/50 text-sm mt-5">
            Already have an account?{' '}
            <Link to="/login" className="text-brand-300 hover:text-brand-200 font-medium">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  )
}

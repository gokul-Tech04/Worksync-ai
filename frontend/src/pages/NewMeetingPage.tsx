import { useState } from 'react'
import { useForm, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { ArrowLeft, CalendarDays, Loader2 } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { meetings as meetingsApi, departments, shifts } from '@/api'
import toast from 'react-hot-toast'

const schema = z.object({
  title: z.string().min(3, 'Title must be at least 3 characters'),
  description: z.string().optional(),
  agenda: z.string().optional(),
  meeting_type: z.string().min(1, 'Required'),
  priority: z.string().min(1, 'Required'),
  date: z.string().min(1, 'Required'),
  start_time: z.string().min(1, 'Required'),
  end_time: z.string().min(1, 'Required'),
  participant_mode: z.enum(['organization', 'department', 'shift', 'individual']),
  department_ids: z.array(z.string()).optional(),
  shift_ids: z.array(z.string()).optional(),
  location_building: z.string().optional(),
  location_hall: z.string().optional(),
  location_floor: z.string().optional(),
})

type FormData = z.infer<typeof schema>

const meetingTypes = [
  { value: 'general', label: '📋 General' },
  { value: 'staff', label: '👥 Staff' },
  { value: 'worker', label: '👷 Worker' },
  { value: 'department', label: '🏢 Department' },
  { value: 'safety', label: '⛑️ Safety' },
  { value: 'training', label: '🎓 Training' },
  { value: 'emergency', label: '🚨 Emergency' },
  { value: 'management', label: '💼 Management' },
  { value: 'review', label: '📊 Review' },
  { value: 'town_hall', label: '🏛️ Town Hall' },
]

const priorities = [
  { value: 'low', label: 'Low' },
  { value: 'normal', label: 'Normal' },
  { value: 'high', label: 'High' },
  { value: 'urgent', label: 'Urgent' },
  { value: 'emergency', label: '🚨 Emergency' },
]

export default function NewMeetingPage() {
  const navigate = useNavigate()
  const qc = useQueryClient()

  const { data: depts } = useQuery({ queryKey: ['departments'], queryFn: departments.list })
  const { data: shiftsData } = useQuery({ queryKey: ['shifts'], queryFn: shifts.list })

  const { register, handleSubmit, watch, formState: { errors, isSubmitting } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { priority: 'normal', meeting_type: 'general', participant_mode: 'organization' },
  })

  const participantMode = watch('participant_mode')

  const createMut = useMutation({
    mutationFn: (data: FormData) => meetingsApi.create({
      title: data.title,
      description: data.description,
      agenda: data.agenda,
      meeting_type: data.meeting_type as any,
      priority: data.priority as any,
      date: data.date,
      start_time: data.start_time,
      end_time: data.end_time,
      location: data.location_building || data.location_hall
        ? {
            building: data.location_building,
            hall: data.location_hall,
            floor: data.location_floor,
          }
        : undefined,
      participants: {
        mode: data.participant_mode === 'organization' ? 'organization'
          : data.participant_mode === 'department' ? 'department'
          : data.participant_mode === 'shift' ? 'shift'
          : 'individual',
        department_ids: data.participant_mode === 'department' ? data.department_ids : undefined,
        shift_ids: data.participant_mode === 'shift' ? data.shift_ids : undefined,
      },
    }),
    onSuccess: (m) => {
      toast.success(`Meeting ${m.meeting_number} created!`)
      qc.invalidateQueries({ queryKey: ['meetings'] })
      navigate(`/app/meetings/${m.id}`)
    },
    onError: (err: any) => {
      toast.error(err?.response?.data?.detail || 'Failed to create meeting')
    },
  })

  return (
    <div className="max-w-2xl space-y-5 animate-fade-in">
      <Link to="/app/meetings" className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700 dark:hover:text-gray-300">
        <ArrowLeft className="w-4 h-4" /> Back to Meetings
      </Link>

      <div>
        <h1 className="page-title flex items-center gap-3">
          <CalendarDays className="w-7 h-7 text-brand-500" />
          Schedule New Meeting
        </h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
          Meeting ID and notifications will be auto-generated
        </p>
      </div>

      <form onSubmit={handleSubmit(d => createMut.mutate(d))} className="space-y-5">
        {/* Basic Info */}
        <div className="card p-5 space-y-4">
          <h2 className="section-title">Meeting Details</h2>

          <div>
            <label className="label">Meeting Title *</label>
            <input {...register('title')} className="input" placeholder="Q3 Safety Briefing" />
            {errors.title && <p className="text-red-500 text-xs mt-1">{errors.title.message}</p>}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Type *</label>
              <select {...register('meeting_type')} className="input">
                {meetingTypes.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Priority *</label>
              <select {...register('priority')} className="input">
                {priorities.map(p => <option key={p.value} value={p.value}>{p.label}</option>)}
              </select>
            </div>
          </div>

          <div>
            <label className="label">Description</label>
            <textarea {...register('description')} className="input min-h-[80px]" placeholder="Brief description..." />
          </div>

          <div>
            <label className="label">Agenda</label>
            <textarea {...register('agenda')} className="input min-h-[100px]" placeholder="1. Introduction&#10;2. Main discussion&#10;3. Q&A" />
          </div>
        </div>

        {/* Date & Time */}
        <div className="card p-5 space-y-4">
          <h2 className="section-title">Date & Time</h2>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="label">Date *</label>
              <input {...register('date')} type="date" className="input"
                min={new Date().toISOString().split('T')[0]}
              />
              {errors.date && <p className="text-red-500 text-xs mt-1">{errors.date.message}</p>}
            </div>
            <div>
              <label className="label">Start Time *</label>
              <input {...register('start_time')} type="time" className="input" />
              {errors.start_time && <p className="text-red-500 text-xs mt-1">{errors.start_time.message}</p>}
            </div>
            <div>
              <label className="label">End Time *</label>
              <input {...register('end_time')} type="time" className="input" />
              {errors.end_time && <p className="text-red-500 text-xs mt-1">{errors.end_time.message}</p>}
            </div>
          </div>
        </div>

        {/* Location */}
        <div className="card p-5 space-y-4">
          <h2 className="section-title">Location (Optional)</h2>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="label">Building</label>
              <input {...register('location_building')} className="input" placeholder="Factory A" />
            </div>
            <div>
              <label className="label">Hall / Room</label>
              <input {...register('location_hall')} className="input" placeholder="Hall 2" />
            </div>
            <div>
              <label className="label">Floor</label>
              <input {...register('location_floor')} className="input" placeholder="2nd Floor" />
            </div>
          </div>
        </div>

        {/* Participants */}
        <div className="card p-5 space-y-4">
          <h2 className="section-title">Participants</h2>

          <div>
            <label className="label">Who to invite?</label>
            <select {...register('participant_mode')} className="input">
              <option value="organization">Entire Organization</option>
              <option value="department">By Department</option>
              <option value="shift">By Shift</option>
              <option value="individual">Individual Employees</option>
            </select>
          </div>

          {participantMode === 'department' && (
            <div>
              <label className="label">Select Departments</label>
              <div className="grid grid-cols-2 gap-2 max-h-48 overflow-y-auto p-2 border border-gray-200 dark:border-gray-700 rounded-lg">
                {depts?.map(dept => (
                  <label key={dept.id} className="flex items-center gap-2 p-2 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 cursor-pointer">
                    <input
                      type="checkbox"
                      value={dept.id}
                      {...register('department_ids')}
                      className="accent-brand-600"
                    />
                    <span className="text-sm">{dept.name}</span>
                    <span className="text-xs text-gray-400">({dept.employee_count})</span>
                  </label>
                ))}
              </div>
            </div>
          )}

          {participantMode === 'shift' && (
            <div>
              <label className="label">Select Shifts</label>
              <div className="grid grid-cols-2 gap-2 max-h-48 overflow-y-auto p-2 border border-gray-200 dark:border-gray-700 rounded-lg">
                {shiftsData?.map(shift => (
                  <label key={shift.id} className="flex items-center gap-2 p-2 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 cursor-pointer">
                    <input
                      type="checkbox"
                      value={shift.id}
                      {...register('shift_ids')}
                      className="accent-brand-600"
                    />
                    <span className="text-sm">{shift.name}</span>
                    <span className="text-xs text-gray-400">({shift.employee_count})</span>
                  </label>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-3">
          <button type="submit" disabled={isSubmitting} className="btn-primary">
            {isSubmitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <CalendarDays className="w-4 h-4" />}
            Schedule Meeting
          </button>
          <Link to="/app/meetings" className="btn-secondary">Cancel</Link>
        </div>
      </form>
    </div>
  )
}

// WorkSync AI — TypeScript type definitions

export type UserRole = 'super_admin' | 'company_admin' | 'hr' | 'supervisor' | 'employee'

export type EmployeeStatus = 'active' | 'inactive' | 'on_leave' | 'suspended' | 'resigned'

export type MeetingType =
  | 'general' | 'staff' | 'worker' | 'department' | 'safety'
  | 'training' | 'emergency' | 'management' | 'review' | 'maintenance' | 'town_hall'

export type MeetingPriority = 'low' | 'normal' | 'high' | 'urgent' | 'emergency'

export type MeetingStatus = 'scheduled' | 'in_progress' | 'completed' | 'cancelled' | 'postponed'

export type ResponseStatus = 'pending' | 'accepted' | 'declined' | 'maybe'

export type AttendanceStatus = 'present' | 'late' | 'absent' | 'excused'

export type TaskStatus = 'todo' | 'in_progress' | 'completed' | 'overdue'

export type TaskPriority = 'low' | 'medium' | 'high' | 'urgent'

export type NotificationType =
  | 'meeting_invitation' | 'meeting_reminder' | 'meeting_cancelled' | 'meeting_updated'
  | 'meeting_started' | 'announcement' | 'task_assigned' | 'task_due'
  | 'leave_approved' | 'leave_rejected' | 'emergency' | 'general'

export type LeaveType = 'sick' | 'casual' | 'annual' | 'emergency' | 'maternity' | 'paternity' | 'unpaid' | 'other'
export type LeaveStatus = 'pending' | 'approved' | 'rejected' | 'cancelled'

// ─── User ────────────────────────────────────────────────────────────────────

export interface User {
  id: string
  email: string
  role: UserRole
  organization_id: string | null
  is_active: boolean
  employee?: EmployeeBrief | null
}

export interface EmployeeBrief {
  id: string
  employee_number: string
  first_name: string
  last_name: string
  designation: string | null
  department_id: string | null
  status: EmployeeStatus
}

// ─── Organization ─────────────────────────────────────────────────────────

export interface Organization {
  id: string
  name: string
  slug: string
  industry: string | null
  address: string | null
  phone: string | null
  email: string | null
  timezone: string
  logo_url: string | null
  is_active: boolean
  created_at: string
}

// ─── Department ───────────────────────────────────────────────────────────

export interface Department {
  id: string
  organization_id: string
  name: string
  description: string | null
  department_code: string | null
  manager_id: string | null
  is_active: boolean
  employee_count: number
  created_at: string
}

export interface DepartmentCreate {
  name: string
  description?: string
  department_code?: string
  manager_id?: string
}

// ─── Shift ────────────────────────────────────────────────────────────────

export interface Shift {
  id: string
  organization_id: string
  name: string
  description: string | null
  start_time: string // "HH:MM:SS"
  end_time: string
  working_days: string[] | null
  supervisor_id: string | null
  is_overnight: boolean
  is_active: boolean
  employee_count: number
  created_at: string
}

export interface ShiftCreate {
  name: string
  description?: string
  start_time: string
  end_time: string
  working_days?: string[]
  supervisor_id?: string
  is_overnight?: boolean
}

// ─── Employee ─────────────────────────────────────────────────────────────

export interface Employee {
  id: string
  organization_id: string
  user_id: string | null
  employee_number: string
  first_name: string
  last_name: string
  email: string | null
  phone: string | null
  department_id: string | null
  department_name: string | null
  shift_id: string | null
  shift_name: string | null
  designation: string | null
  supervisor_id: string | null
  branch_location: string | null
  joining_date: string | null
  status: EmployeeStatus
  photo_url: string | null
  qr_code_data: string | null
  emergency_contact_name: string | null
  emergency_contact_phone: string | null
  created_at: string
}

export interface EmployeeCreate {
  first_name: string
  last_name: string
  email?: string
  phone?: string
  department_id?: string
  shift_id?: string
  designation?: string
  supervisor_id?: string
  branch_location?: string
  joining_date?: string
  status?: EmployeeStatus
  emergency_contact_name?: string
  emergency_contact_phone?: string
  create_user_account?: boolean
  initial_password?: string
}

// ─── Meeting ──────────────────────────────────────────────────────────────

export interface MeetingLocation {
  building?: string
  block?: string
  floor?: string
  room?: string
  hall?: string
  outdoor_location?: string
  gps_lat?: number
  gps_lng?: number
  maps_link?: string
  description?: string
}

export interface ParticipantSelection {
  mode: 'individual' | 'department' | 'shift' | 'department_shift' | 'organization' | 'custom'
  employee_ids?: string[]
  department_ids?: string[]
  shift_ids?: string[]
  exclude_employee_ids?: string[]
}

export interface MeetingCreate {
  title: string
  description?: string
  agenda?: string
  meeting_type: MeetingType
  priority: MeetingPriority
  date: string
  start_time: string
  end_time: string
  location?: MeetingLocation
  department_id?: string
  participants: ParticipantSelection
  is_recurring?: boolean
  allow_gps_attendance?: boolean
}

export interface Meeting {
  id: string
  organization_id: string
  meeting_number: string
  title: string
  description: string | null
  agenda: string | null
  meeting_type: MeetingType
  priority: MeetingPriority
  status: MeetingStatus
  date: string
  start_time: string
  end_time: string
  location: MeetingLocation | null
  organizer_id: string
  organizer_name: string | null
  department_id: string | null
  is_recurring: boolean
  meeting_notes: string | null
  ai_summary: string | null
  qr_code_token: string | null
  qr_expires_at: string | null
  participant_count: number
  accepted_count: number
  declined_count: number
  pending_count: number
  my_response?: ResponseStatus | null
  created_at: string
}

export interface MeetingParticipant {
  employee_id: string
  employee_number: string | null
  full_name: string | null
  department_name: string | null
  response: ResponseStatus
  response_reason: string | null
  responded_at: string | null
  is_organizer: boolean
}

// ─── Attendance ───────────────────────────────────────────────────────────

export interface AttendanceDashboard {
  meeting_id: string
  total_participants: number
  accepted: number
  declined: number
  pending: number
  present: number
  late: number
  absent: number
  excused: number
  attendance_percentage: number
  attendances: AttendanceRecord[]
}

export interface AttendanceRecord {
  id: string
  meeting_id: string
  employee_id: string
  employee_number?: string
  employee_name?: string
  status: AttendanceStatus
  method: string
  checked_in_at: string | null
}

// ─── Announcement ─────────────────────────────────────────────────────────

export interface Announcement {
  id: string
  title: string
  body: string
  priority: string
  target_type: string
  is_pinned: boolean
  publish_at: string | null
  expires_at: string | null
  created_by: string
  created_at: string
}

// ─── Task ─────────────────────────────────────────────────────────────────

export interface Task {
  id: string
  title: string
  description: string | null
  assigned_to: string | null
  assignee_name?: string | null
  due_date: string | null
  priority: TaskPriority
  status: TaskStatus
  meeting_id: string | null
  completion_notes: string | null
  completed_at: string | null
  created_at: string
}

// ─── Notification ─────────────────────────────────────────────────────────

export interface Notification {
  id: string
  type: NotificationType
  channel: string
  title: string
  body: string
  status: string
  payload: Record<string, any> | null
  sent_at: string | null
  read_at: string | null
  created_at: string
}

// ─── Auth ─────────────────────────────────────────────────────────────────

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  org_name: string
  industry?: string
  admin_email: string
  admin_password: string
  admin_first_name: string
  admin_last_name: string
}

// ─── Pagination ───────────────────────────────────────────────────────────

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

// ─── Dashboard ────────────────────────────────────────────────────────────

export interface AdminDashboard {
  total_employees: number
  active_employees: number
  total_departments: number
  total_shifts: number
  todays_meetings: number
  upcoming_meetings: number
  attendance_rate_7d: number
  pending_responses: number
  active_announcements: number
  pending_tasks: number
  emergency_alerts: number
  recent_meetings: Partial<Meeting>[]
}

export interface EmployeeDashboard {
  employee_id: string
  employee_number: string
  full_name: string
  designation: string | null
  todays_meetings: Partial<Meeting>[]
  next_meeting: Partial<Meeting> | null
  unread_notifications: number
  active_tasks: number
}

// ─── AI ───────────────────────────────────────────────────────────────────

export interface AIChatMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

export interface AIScheduleSlot {
  date: string
  start_time: string
  end_time: string
  available_count: number
  total_participants: number
  availability_percentage: number
  conflicts: number
  reason: string
}

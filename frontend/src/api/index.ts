import apiClient from './client'
import type {
  TokenResponse, LoginRequest, RegisterRequest, User,
  Employee, EmployeeCreate, PaginatedResponse,
  Department, DepartmentCreate,
  Shift, ShiftCreate,
  Meeting, MeetingCreate, MeetingParticipant, AttendanceDashboard,
  Announcement, Task, Notification,
  AdminDashboard, EmployeeDashboard,
  AIScheduleSlot,
} from '@/types'

// ─── Auth ─────────────────────────────────────────────────────────────────────

export const auth = {
  register: (data: RegisterRequest) =>
    apiClient.post<TokenResponse>('/auth/register', data).then(r => r.data),

  login: (data: LoginRequest) =>
    apiClient.post<TokenResponse>('/auth/login', data).then(r => r.data),

  logout: () =>
    apiClient.post('/auth/logout').then(r => r.data),

  me: () =>
    apiClient.get<User>('/auth/me').then(r => r.data),

  refresh: () =>
    apiClient.post<{ access_token: string; expires_in: number }>('/auth/refresh').then(r => r.data),
}

// ─── Employees ────────────────────────────────────────────────────────────────

export const employees = {
  list: (params?: Record<string, any>) =>
    apiClient.get<PaginatedResponse<Employee>>('/employees', { params }).then(r => r.data),

  get: (id: string) =>
    apiClient.get<Employee>(`/employees/${id}`).then(r => r.data),

  create: (data: EmployeeCreate) =>
    apiClient.post<Employee>('/employees', data).then(r => r.data),

  update: (id: string, data: Partial<EmployeeCreate>) =>
    apiClient.put<Employee>(`/employees/${id}`, data).then(r => r.data),

  delete: (id: string) =>
    apiClient.delete(`/employees/${id}`).then(r => r.data),

  regenerateQr: (id: string) =>
    apiClient.post<Employee>(`/employees/${id}/regenerate-qr`).then(r => r.data),
}

// ─── Departments ──────────────────────────────────────────────────────────────

export const departments = {
  list: () =>
    apiClient.get<Department[]>('/departments').then(r => r.data),

  get: (id: string) =>
    apiClient.get<Department>(`/departments/${id}`).then(r => r.data),

  create: (data: DepartmentCreate) =>
    apiClient.post<Department>('/departments', data).then(r => r.data),

  update: (id: string, data: Partial<DepartmentCreate>) =>
    apiClient.put<Department>(`/departments/${id}`, data).then(r => r.data),

  delete: (id: string) =>
    apiClient.delete(`/departments/${id}`).then(r => r.data),
}

// ─── Shifts ───────────────────────────────────────────────────────────────────

export const shifts = {
  list: () =>
    apiClient.get<Shift[]>('/shifts').then(r => r.data),

  get: (id: string) =>
    apiClient.get<Shift>(`/shifts/${id}`).then(r => r.data),

  create: (data: ShiftCreate) =>
    apiClient.post<Shift>('/shifts', data).then(r => r.data),

  update: (id: string, data: Partial<ShiftCreate>) =>
    apiClient.put<Shift>(`/shifts/${id}`, data).then(r => r.data),

  delete: (id: string) =>
    apiClient.delete(`/shifts/${id}`).then(r => r.data),
}

// ─── Meetings ─────────────────────────────────────────────────────────────────

export const meetings = {
  list: (params?: Record<string, any>) =>
    apiClient.get<PaginatedResponse<Meeting>>('/meetings', { params }).then(r => r.data),

  myMeetings: (params?: Record<string, any>) =>
    apiClient.get<PaginatedResponse<Meeting>>('/meetings/my', { params }).then(r => r.data),

  get: (id: string) =>
    apiClient.get<Meeting>(`/meetings/${id}`).then(r => r.data),

  create: (data: MeetingCreate) =>
    apiClient.post<Meeting>('/meetings', data).then(r => r.data),

  update: (id: string, data: Partial<MeetingCreate>) =>
    apiClient.put<Meeting>(`/meetings/${id}`, data).then(r => r.data),

  cancel: (id: string, reason?: string) =>
    apiClient.post(`/meetings/${id}/cancel`, null, { params: { reason } }).then(r => r.data),

  respond: (id: string, response: string, reason?: string) =>
    apiClient.post(`/meetings/${id}/respond`, { response, reason }).then(r => r.data),

  getParticipants: (id: string) =>
    apiClient.get<MeetingParticipant[]>(`/meetings/${id}/participants`).then(r => r.data),

  getAttendance: (id: string) =>
    apiClient.get<AttendanceDashboard>(`/meetings/${id}/attendance`).then(r => r.data),

  generateQr: (id: string) =>
    apiClient.post<{ qr_token: string; qr_code_data: string; expires_at: string }>(
      `/meetings/${id}/qr-code`
    ).then(r => r.data),

  qrCheckin: (data: { qr_token: string; employee_qr_token: string; gps_lat?: number; gps_lng?: number }) =>
    apiClient.post('/meetings/attendance/qr-checkin', data).then(r => r.data),
}

// ─── Notifications ────────────────────────────────────────────────────────────

export const notifications = {
  list: (params?: { unread_only?: boolean }) =>
    apiClient.get<Notification[]>('/notifications', { params }).then(r => r.data),

  markRead: (id: string) =>
    apiClient.post(`/notifications/${id}/read`).then(r => r.data),

  markAllRead: () =>
    apiClient.post('/notifications/mark-all-read').then(r => r.data),
}

// ─── Announcements ────────────────────────────────────────────────────────────

export const announcements = {
  list: (params?: { pinned_only?: boolean }) =>
    apiClient.get<Announcement[]>('/announcements', { params }).then(r => r.data),

  create: (data: any) =>
    apiClient.post('/announcements', data).then(r => r.data),

  update: (id: string, data: any) =>
    apiClient.put(`/announcements/${id}`, data).then(r => r.data),

  delete: (id: string) =>
    apiClient.delete(`/announcements/${id}`).then(r => r.data),
}

// ─── Tasks ────────────────────────────────────────────────────────────────────

export const tasks = {
  list: (params?: Record<string, any>) =>
    apiClient.get<Task[]>('/tasks', { params }).then(r => r.data),

  create: (data: any) =>
    apiClient.post('/tasks', data).then(r => r.data),

  update: (id: string, data: any) =>
    apiClient.put(`/tasks/${id}`, data).then(r => r.data),
}

// ─── Dashboard ────────────────────────────────────────────────────────────────

export const dashboard = {
  admin: () =>
    apiClient.get<AdminDashboard>('/dashboard/admin').then(r => r.data),

  employee: () =>
    apiClient.get<EmployeeDashboard>('/dashboard/employee').then(r => r.data),
}

// ─── AI ───────────────────────────────────────────────────────────────────────

export const ai = {
  chat: (message: string) =>
    apiClient.post<{ response: string; interaction_id: string }>('/ai/chat', { message }).then(r => r.data),

  schedule: (data: any) =>
    apiClient.post<{ recommended_slots: AIScheduleSlot[]; analysis: string }>(
      '/ai/schedule', data
    ).then(r => r.data),

  summarize: (data: { meeting_id: string; notes_or_transcript: string }) =>
    apiClient.post('/ai/summarize', data).then(r => r.data),
}

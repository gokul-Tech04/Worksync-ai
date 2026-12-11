"""
Pydantic v2 schemas for WorkSync AI
Organized by domain: auth, org, employee, meeting, notification, etc.
"""

from __future__ import annotations
import uuid
from datetime import datetime, date, time
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.models import (
    UserRole, EmployeeStatus, MeetingType, MeetingPriority, MeetingStatus,
    ResponseStatus, AttendanceStatus, AttendanceMethod, NotificationType,
    NotificationChannel, NotificationStatus, AnnouncementPriority,
    AnnouncementTargetType, TaskStatus, TaskPriority, LeaveStatus, LeaveType,
    SubscriptionPlan, RecurrenceFrequency,
)


# ─────────────────────────────────────────────
# Common
# ─────────────────────────────────────────────

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


class MessageResponse(BaseModel):
    message: str


class ErrorResponse(BaseModel):
    detail: str
    code: Optional[str] = None


# ─────────────────────────────────────────────
# Auth Schemas
# ─────────────────────────────────────────────

class RegisterOrganizationRequest(BaseModel):
    org_name: str = Field(..., min_length=2, max_length=255)
    org_slug: Optional[str] = Field(None, min_length=2, max_length=100)
    industry: Optional[str] = None
    admin_email: EmailStr
    admin_password: str = Field(..., min_length=8, max_length=128)
    admin_first_name: str = Field(..., min_length=1, max_length=100)
    admin_last_name: str = Field(..., min_length=1, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserProfileResponse"


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)


# ─────────────────────────────────────────────
# User Schemas
# ─────────────────────────────────────────────

class UserProfileResponse(BaseModel):
    id: uuid.UUID
    email: str
    role: UserRole
    organization_id: Optional[uuid.UUID]
    is_active: bool
    employee: Optional["EmployeeBriefResponse"] = None

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    id: uuid.UUID
    email: str
    role: UserRole
    is_active: bool
    last_login: Optional[datetime]

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Organization Schemas
# ─────────────────────────────────────────────

class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    slug: Optional[str] = None
    industry: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    website: Optional[str] = None
    timezone: str = "UTC"


class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    industry: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    website: Optional[str] = None
    timezone: Optional[str] = None
    settings: Optional[dict] = None


class OrganizationResponse(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    industry: Optional[str]
    address: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    website: Optional[str]
    timezone: str
    logo_url: Optional[str]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Department Schemas
# ─────────────────────────────────────────────

class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    department_code: Optional[str] = None
    manager_id: Optional[uuid.UUID] = None


class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    department_code: Optional[str] = None
    manager_id: Optional[uuid.UUID] = None
    is_active: Optional[bool] = None


class DepartmentResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    description: Optional[str]
    department_code: Optional[str]
    manager_id: Optional[uuid.UUID]
    is_active: bool
    employee_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Shift Schemas
# ─────────────────────────────────────────────

class ShiftCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    start_time: time
    end_time: time
    working_days: List[str] = Field(default=["mon", "tue", "wed", "thu", "fri"])
    supervisor_id: Optional[uuid.UUID] = None
    is_overnight: bool = False


class ShiftUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    working_days: Optional[List[str]] = None
    supervisor_id: Optional[uuid.UUID] = None
    is_overnight: Optional[bool] = None
    is_active: Optional[bool] = None


class ShiftResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    description: Optional[str]
    start_time: time
    end_time: time
    working_days: Optional[List[str]]
    supervisor_id: Optional[uuid.UUID]
    is_overnight: bool
    is_active: bool
    employee_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Employee Schemas
# ─────────────────────────────────────────────

class EmployeeBriefResponse(BaseModel):
    id: uuid.UUID
    employee_number: str
    first_name: str
    last_name: str
    designation: Optional[str]
    department_id: Optional[uuid.UUID]
    status: EmployeeStatus

    model_config = {"from_attributes": True}

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class EmployeeCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    department_id: Optional[uuid.UUID] = None
    shift_id: Optional[uuid.UUID] = None
    designation: Optional[str] = None
    supervisor_id: Optional[uuid.UUID] = None
    branch_location: Optional[str] = None
    joining_date: Optional[date] = None
    status: EmployeeStatus = EmployeeStatus.ACTIVE
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    notes: Optional[str] = None
    create_user_account: bool = True
    initial_password: Optional[str] = Field(None, min_length=8)


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    department_id: Optional[uuid.UUID] = None
    shift_id: Optional[uuid.UUID] = None
    designation: Optional[str] = None
    supervisor_id: Optional[uuid.UUID] = None
    branch_location: Optional[str] = None
    joining_date: Optional[date] = None
    status: Optional[EmployeeStatus] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    notes: Optional[str] = None


class EmployeeResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    user_id: Optional[uuid.UUID]
    employee_number: str
    first_name: str
    last_name: str
    email: Optional[str]
    phone: Optional[str]
    department_id: Optional[uuid.UUID]
    department_name: Optional[str] = None
    shift_id: Optional[uuid.UUID]
    shift_name: Optional[str] = None
    designation: Optional[str]
    supervisor_id: Optional[uuid.UUID]
    branch_location: Optional[str]
    joining_date: Optional[date]
    status: EmployeeStatus
    photo_url: Optional[str]
    qr_code_data: Optional[str]
    emergency_contact_name: Optional[str]
    emergency_contact_phone: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class EmployeeSearchFilters(BaseModel):
    q: Optional[str] = None  # name or employee_number
    department_id: Optional[uuid.UUID] = None
    shift_id: Optional[uuid.UUID] = None
    status: Optional[EmployeeStatus] = None
    designation: Optional[str] = None
    page: int = 1
    page_size: int = 20


# ─────────────────────────────────────────────
# Meeting Schemas
# ─────────────────────────────────────────────

class MeetingLocation(BaseModel):
    building: Optional[str] = None
    block: Optional[str] = None
    floor: Optional[str] = None
    room: Optional[str] = None
    hall: Optional[str] = None
    outdoor_location: Optional[str] = None
    gps_lat: Optional[float] = None
    gps_lng: Optional[float] = None
    maps_link: Optional[str] = None
    description: Optional[str] = None

    @property
    def display_string(self) -> str:
        parts = [self.hall or self.room, self.floor, self.block, self.building, self.outdoor_location]
        return ", ".join(p for p in parts if p)


class MeetingRecurrence(BaseModel):
    frequency: RecurrenceFrequency
    interval: int = 1
    end_date: Optional[date] = None
    days_of_week: Optional[List[str]] = None  # for weekly
    occurrences: Optional[int] = None


class ParticipantSelection(BaseModel):
    """Flexible participant selection for meetings."""
    mode: str = Field(..., description="individual|department|department_shift|shift|organization|custom")
    employee_ids: Optional[List[uuid.UUID]] = None
    department_ids: Optional[List[uuid.UUID]] = None
    shift_ids: Optional[List[uuid.UUID]] = None
    exclude_employee_ids: Optional[List[uuid.UUID]] = None


class MeetingCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    agenda: Optional[str] = None
    meeting_type: MeetingType = MeetingType.GENERAL
    priority: MeetingPriority = MeetingPriority.NORMAL
    date: date
    start_time: time
    end_time: time
    location: Optional[MeetingLocation] = None
    department_id: Optional[uuid.UUID] = None
    participants: ParticipantSelection
    is_recurring: bool = False
    recurrence: Optional[MeetingRecurrence] = None
    allow_gps_attendance: bool = False
    reminder_config: Optional[Dict[str, Any]] = None

    @model_validator(mode="after")
    def validate_times(self) -> "MeetingCreate":
        if self.end_time <= self.start_time and not (
            self.start_time.hour >= 22 and self.end_time.hour <= 6
        ):
            raise ValueError("end_time must be after start_time")
        return self


class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    agenda: Optional[str] = None
    meeting_type: Optional[MeetingType] = None
    priority: Optional[MeetingPriority] = None
    status: Optional[MeetingStatus] = None
    date: Optional[date] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    location: Optional[MeetingLocation] = None
    department_id: Optional[uuid.UUID] = None
    cancelled_reason: Optional[str] = None


class MeetingBriefResponse(BaseModel):
    id: uuid.UUID
    meeting_number: str
    title: str
    meeting_type: MeetingType
    priority: MeetingPriority
    status: MeetingStatus
    date: date
    start_time: time
    end_time: time
    organizer_name: Optional[str] = None
    participant_count: int = 0

    model_config = {"from_attributes": True}


class MeetingResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    meeting_number: str
    title: str
    description: Optional[str]
    agenda: Optional[str]
    meeting_type: MeetingType
    priority: MeetingPriority
    status: MeetingStatus
    date: date
    start_time: time
    end_time: time
    location: Optional[dict]
    organizer_id: uuid.UUID
    organizer_name: Optional[str] = None
    department_id: Optional[uuid.UUID]
    is_recurring: bool
    recurrence: Optional[dict]
    meeting_notes: Optional[str]
    ai_summary: Optional[str]
    qr_code_token: Optional[str]
    qr_expires_at: Optional[datetime]
    participant_count: int = 0
    accepted_count: int = 0
    declined_count: int = 0
    pending_count: int = 0
    my_response: Optional[ResponseStatus] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConflictWarning(BaseModel):
    conflicting_employee_count: int
    conflicting_employees: List[EmployeeBriefResponse]
    message: str


class MeetingConflictCheck(BaseModel):
    has_conflicts: bool
    warnings: List[ConflictWarning]


# ─────────────────────────────────────────────
# Meeting Response Schemas
# ─────────────────────────────────────────────

class MeetingResponseRequest(BaseModel):
    response: ResponseStatus
    reason: Optional[str] = None


class ParticipantResponse(BaseModel):
    employee_id: uuid.UUID
    employee_number: str
    full_name: str
    department_name: Optional[str]
    shift_name: Optional[str]
    response: ResponseStatus
    response_reason: Optional[str]
    responded_at: Optional[datetime]

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Attendance Schemas
# ─────────────────────────────────────────────

class QRCheckInRequest(BaseModel):
    qr_token: str
    employee_qr_token: str
    gps_lat: Optional[float] = None
    gps_lng: Optional[float] = None


class ManualAttendanceRequest(BaseModel):
    employee_id: uuid.UUID
    status: AttendanceStatus
    notes: Optional[str] = None


class AttendanceResponse(BaseModel):
    id: uuid.UUID
    meeting_id: uuid.UUID
    employee_id: uuid.UUID
    employee_number: Optional[str] = None
    employee_name: Optional[str] = None
    status: AttendanceStatus
    method: AttendanceMethod
    checked_in_at: Optional[datetime]

    model_config = {"from_attributes": True}


class AttendanceDashboard(BaseModel):
    meeting_id: uuid.UUID
    total_participants: int
    accepted: int
    declined: int
    pending: int
    present: int
    late: int
    absent: int
    excused: int
    attendance_percentage: float
    attendances: List[AttendanceResponse]


# ─────────────────────────────────────────────
# Announcement Schemas
# ─────────────────────────────────────────────

class AnnouncementCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    body: str = Field(..., min_length=10)
    priority: AnnouncementPriority = AnnouncementPriority.NORMAL
    target_type: AnnouncementTargetType = AnnouncementTargetType.ALL
    target_ids: Optional[List[uuid.UUID]] = None
    is_pinned: bool = False
    publish_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class AnnouncementUpdate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    priority: Optional[AnnouncementPriority] = None
    is_pinned: Optional[bool] = None
    publish_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None


class AnnouncementResponse(BaseModel):
    id: uuid.UUID
    title: str
    body: str
    priority: AnnouncementPriority
    target_type: AnnouncementTargetType
    is_pinned: bool
    publish_at: Optional[datetime]
    expires_at: Optional[datetime]
    created_by: uuid.UUID
    creator_name: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Notification Schemas
# ─────────────────────────────────────────────

class NotificationResponse(BaseModel):
    id: uuid.UUID
    type: NotificationType
    channel: NotificationChannel
    title: str
    body: str
    status: NotificationStatus
    payload: Optional[dict]
    sent_at: Optional[datetime]
    read_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationPreferenceUpdate(BaseModel):
    email_enabled: Optional[bool] = None
    push_enabled: Optional[bool] = None
    in_app_enabled: Optional[bool] = None
    meeting_reminders: Optional[bool] = None
    announcement_alerts: Optional[bool] = None
    task_alerts: Optional[bool] = None
    reminder_minutes: Optional[List[int]] = None
    push_subscription: Optional[dict] = None


# ─────────────────────────────────────────────
# Task Schemas
# ─────────────────────────────────────────────

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    assigned_to: Optional[uuid.UUID] = None
    due_date: Optional[date] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    meeting_id: Optional[uuid.UUID] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assigned_to: Optional[uuid.UUID] = None
    due_date: Optional[date] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    completion_notes: Optional[str] = None


class TaskResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: Optional[str]
    assigned_to: Optional[uuid.UUID]
    assignee_name: Optional[str] = None
    due_date: Optional[date]
    priority: TaskPriority
    status: TaskStatus
    meeting_id: Optional[uuid.UUID]
    completion_notes: Optional[str]
    completed_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Leave Schemas
# ─────────────────────────────────────────────

class LeaveRequestCreate(BaseModel):
    leave_type: LeaveType = LeaveType.CASUAL
    start_date: date
    end_date: date
    reason: str = Field(..., min_length=10)

    @model_validator(mode="after")
    def validate_dates(self) -> "LeaveRequestCreate":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class LeaveReviewRequest(BaseModel):
    status: LeaveStatus
    review_notes: Optional[str] = None


class LeaveRequestResponse(BaseModel):
    id: uuid.UUID
    employee_id: uuid.UUID
    employee_name: Optional[str] = None
    leave_type: LeaveType
    start_date: date
    end_date: date
    reason: str
    status: LeaveStatus
    review_notes: Optional[str]
    reviewed_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# AI Schemas
# ─────────────────────────────────────────────

class AIChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    context: Optional[dict] = None


class AIChatResponse(BaseModel):
    response: str
    sources: Optional[List[dict]] = None  # what DB records were used
    interaction_id: Optional[uuid.UUID] = None


class AIScheduleRequest(BaseModel):
    description: str = Field(..., min_length=10)
    preferred_date: Optional[date] = None
    duration_minutes: int = Field(default=60, ge=15, le=480)
    department_ids: Optional[List[uuid.UUID]] = None
    employee_ids: Optional[List[uuid.UUID]] = None


class AIScheduleSlot(BaseModel):
    date: date
    start_time: time
    end_time: time
    available_count: int
    total_participants: int
    availability_percentage: float
    conflicts: int
    reason: str


class AIScheduleResponse(BaseModel):
    recommended_slots: List[AIScheduleSlot]
    analysis: str


class AISummarizeRequest(BaseModel):
    meeting_id: uuid.UUID
    notes_or_transcript: str = Field(..., min_length=50)


class AISummarizeResponse(BaseModel):
    summary: str
    key_points: List[str]
    decisions: List[str]
    action_items: List[dict]  # [{title, description, assignee_hint, due_date_hint}]
    meeting_id: uuid.UUID


# ─────────────────────────────────────────────
# Dashboard Schemas
# ─────────────────────────────────────────────

class AdminDashboard(BaseModel):
    total_employees: int
    active_employees: int
    total_departments: int
    total_shifts: int
    todays_meetings: int
    upcoming_meetings: int
    attendance_rate_7d: float
    pending_responses: int
    active_announcements: int
    pending_tasks: int
    emergency_alerts: int
    recent_meetings: List[MeetingBriefResponse]


class EmployeeDashboard(BaseModel):
    employee: EmployeeResponse
    todays_meetings: List[MeetingBriefResponse]
    next_meeting: Optional[MeetingBriefResponse]
    pending_responses: int
    active_tasks: int
    recent_announcements: List[AnnouncementResponse]
    unread_notifications: int


# Forward ref resolution
UserProfileResponse.model_rebuild()

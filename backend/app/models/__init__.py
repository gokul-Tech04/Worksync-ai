"""
WorkSync AI — SQLAlchemy ORM Models
All tenant-scoped tables include organization_id for multi-tenancy isolation.
"""

import uuid
from datetime import datetime, date, time
from typing import Optional, List
from enum import Enum as PyEnum

from sqlalchemy import (
    String, Text, Boolean, Integer, Float, DateTime, Date, Time,
    ForeignKey, Enum, JSON, BigInteger, Index, UniqueConstraint,
    func, event
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


# ─────────────────────────────────────────────
# Enums
# ─────────────────────────────────────────────

class UserRole(str, PyEnum):
    SUPER_ADMIN = "super_admin"
    COMPANY_ADMIN = "company_admin"
    HR = "hr"
    SUPERVISOR = "supervisor"
    EMPLOYEE = "employee"


class EmployeeStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"
    SUSPENDED = "suspended"
    RESIGNED = "resigned"


class MeetingType(str, PyEnum):
    GENERAL = "general"
    STAFF = "staff"
    WORKER = "worker"
    DEPARTMENT = "department"
    SAFETY = "safety"
    TRAINING = "training"
    EMERGENCY = "emergency"
    MANAGEMENT = "management"
    REVIEW = "review"
    MAINTENANCE = "maintenance"
    TOWN_HALL = "town_hall"


class MeetingPriority(str, PyEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"
    EMERGENCY = "emergency"


class MeetingStatus(str, PyEnum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    POSTPONED = "postponed"


class ResponseStatus(str, PyEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    MAYBE = "maybe"


class AttendanceStatus(str, PyEnum):
    PRESENT = "present"
    LATE = "late"
    ABSENT = "absent"
    EXCUSED = "excused"


class AttendanceMethod(str, PyEnum):
    QR = "qr"
    GPS = "gps"
    MANUAL = "manual"
    FACE = "face"


class NotificationChannel(str, PyEnum):
    IN_APP = "in_app"
    EMAIL = "email"
    PUSH = "push"
    SMS = "sms"


class NotificationStatus(str, PyEnum):
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class NotificationType(str, PyEnum):
    MEETING_INVITATION = "meeting_invitation"
    MEETING_REMINDER = "meeting_reminder"
    MEETING_CANCELLED = "meeting_cancelled"
    MEETING_UPDATED = "meeting_updated"
    MEETING_STARTED = "meeting_started"
    ANNOUNCEMENT = "announcement"
    TASK_ASSIGNED = "task_assigned"
    TASK_DUE = "task_due"
    LEAVE_APPROVED = "leave_approved"
    LEAVE_REJECTED = "leave_rejected"
    EMERGENCY = "emergency"
    GENERAL = "general"


class AnnouncementPriority(str, PyEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class AnnouncementTargetType(str, PyEnum):
    ALL = "all"
    DEPARTMENT = "department"
    SHIFT = "shift"
    EMPLOYEE = "employee"


class TaskStatus(str, PyEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    OVERDUE = "overdue"


class TaskPriority(str, PyEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class LeaveStatus(str, PyEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class LeaveType(str, PyEnum):
    SICK = "sick"
    CASUAL = "casual"
    ANNUAL = "annual"
    EMERGENCY = "emergency"
    MATERNITY = "maternity"
    PATERNITY = "paternity"
    UNPAID = "unpaid"
    OTHER = "other"


class SubscriptionPlan(str, PyEnum):
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class RecurrenceFrequency(str, PyEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"


# ─────────────────────────────────────────────
# Mixin
# ─────────────────────────────────────────────

class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UUIDMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


# ─────────────────────────────────────────────
# Organization / Subscription
# ─────────────────────────────────────────────

class Organization(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500))
    industry: Mapped[Optional[str]] = mapped_column(String(100))
    address: Mapped[Optional[str]] = mapped_column(Text)
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    email: Mapped[Optional[str]] = mapped_column(String(255))
    website: Mapped[Optional[str]] = mapped_column(String(255))
    timezone: Mapped[str] = mapped_column(String(50), default="UTC")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    settings: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)  # org-level config

    # Relationships
    users: Mapped[List["User"]] = relationship("User", back_populates="organization")
    departments: Mapped[List["Department"]] = relationship("Department", back_populates="organization")
    shifts: Mapped[List["Shift"]] = relationship("Shift", back_populates="organization")
    employees: Mapped[List["Employee"]] = relationship("Employee", back_populates="organization")
    meetings: Mapped[List["Meeting"]] = relationship("Meeting", back_populates="organization")
    announcements: Mapped[List["Announcement"]] = relationship("Announcement", back_populates="organization")
    subscription: Mapped[Optional["Subscription"]] = relationship("Subscription", back_populates="organization", uselist=False)


class Subscription(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "subscriptions"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), unique=True
    )
    plan: Mapped[SubscriptionPlan] = mapped_column(
        Enum(SubscriptionPlan), default=SubscriptionPlan.FREE
    )
    max_employees: Mapped[int] = mapped_column(Integer, default=50)
    max_meetings_per_month: Mapped[int] = mapped_column(Integer, default=100)
    starts_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="subscription")


# ─────────────────────────────────────────────
# Users
# ─────────────────────────────────────────────

class User(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "users"

    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.EMPLOYEE)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    refresh_token_hash: Mapped[Optional[str]] = mapped_column(String(255))

    # Relationships
    organization: Mapped[Optional["Organization"]] = relationship("Organization", back_populates="users")
    employee: Mapped[Optional["Employee"]] = relationship("Employee", back_populates="user", uselist=False)
    notifications: Mapped[List["Notification"]] = relationship("Notification", back_populates="user")
    audit_logs: Mapped[List["AuditLog"]] = relationship("AuditLog", back_populates="user")
    ai_interactions: Mapped[List["AIInteraction"]] = relationship("AIInteraction", back_populates="user")

    __table_args__ = (
        Index("ix_users_org_id", "organization_id"),
    )


# ─────────────────────────────────────────────
# Department
# ─────────────────────────────────────────────

class Department(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "departments"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    department_code: Mapped[Optional[str]] = mapped_column(String(20))
    manager_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="departments")
    manager: Mapped[Optional["Employee"]] = relationship("Employee", foreign_keys=[manager_id])
    employees: Mapped[List["Employee"]] = relationship("Employee", back_populates="department", foreign_keys="Employee.department_id")
    meetings: Mapped[List["Meeting"]] = relationship("Meeting", back_populates="department")

    __table_args__ = (
        UniqueConstraint("organization_id", "name", name="uq_dept_org_name"),
        Index("ix_departments_org_id", "organization_id"),
    )


# ─────────────────────────────────────────────
# Shift
# ─────────────────────────────────────────────

class Shift(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "shifts"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    working_days: Mapped[Optional[dict]] = mapped_column(JSON, default=list)  # ["mon","tue"...]
    supervisor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    is_overnight: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="shifts")
    supervisor: Mapped[Optional["Employee"]] = relationship("Employee", foreign_keys=[supervisor_id])
    employees: Mapped[List["Employee"]] = relationship("Employee", back_populates="shift", foreign_keys="Employee.shift_id")

    __table_args__ = (
        UniqueConstraint("organization_id", "name", name="uq_shift_org_name"),
        Index("ix_shifts_org_id", "organization_id"),
    )


# ─────────────────────────────────────────────
# Employee
# ─────────────────────────────────────────────

class Employee(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "employees"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    employee_number: Mapped[str] = mapped_column(String(20), nullable=False)  # EMP-000001
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255))
    phone: Mapped[Optional[str]] = mapped_column(String(30))
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    shift_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("shifts.id", ondelete="SET NULL"), nullable=True
    )
    designation: Mapped[Optional[str]] = mapped_column(String(100))
    supervisor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    branch_location: Mapped[Optional[str]] = mapped_column(String(255))
    joining_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[EmployeeStatus] = mapped_column(
        Enum(EmployeeStatus), default=EmployeeStatus.ACTIVE
    )
    photo_url: Mapped[Optional[str]] = mapped_column(String(500))
    qr_code_data: Mapped[Optional[str]] = mapped_column(Text)  # base64 encoded QR image
    qr_code_token: Mapped[Optional[str]] = mapped_column(String(100), unique=True)
    emergency_contact_name: Mapped[Optional[str]] = mapped_column(String(200))
    emergency_contact_phone: Mapped[Optional[str]] = mapped_column(String(30))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    organization: Mapped["Organization"] = relationship("Organization", back_populates="employees")
    user: Mapped[Optional["User"]] = relationship("User", back_populates="employee")
    department: Mapped[Optional["Department"]] = relationship(
        "Department", back_populates="employees", foreign_keys=[department_id]
    )
    shift: Mapped[Optional["Shift"]] = relationship(
        "Shift", back_populates="employees", foreign_keys=[shift_id]
    )
    supervisor: Mapped[Optional["Employee"]] = relationship(
        "Employee", remote_side="Employee.id", foreign_keys=[supervisor_id]
    )
    meeting_participants: Mapped[List["MeetingParticipant"]] = relationship(
        "MeetingParticipant", back_populates="employee"
    )
    attendances: Mapped[List["Attendance"]] = relationship("Attendance", back_populates="employee")
    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="assigned_to_employee", foreign_keys="Task.assigned_to")
    leave_requests: Mapped[List["LeaveRequest"]] = relationship("LeaveRequest", back_populates="employee")

    __table_args__ = (
        UniqueConstraint("organization_id", "employee_number", name="uq_emp_number_org"),
        Index("ix_employees_org_id", "organization_id"),
        Index("ix_employees_dept_id", "department_id"),
        Index("ix_employees_shift_id", "shift_id"),
        Index("ix_employees_status", "status"),
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


# ─────────────────────────────────────────────
# Meeting
# ─────────────────────────────────────────────

class Meeting(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "meetings"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    meeting_number: Mapped[str] = mapped_column(String(30), nullable=False)  # MTG-000001
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    agenda: Mapped[Optional[str]] = mapped_column(Text)
    meeting_type: Mapped[MeetingType] = mapped_column(Enum(MeetingType), default=MeetingType.GENERAL)
    priority: Mapped[MeetingPriority] = mapped_column(Enum(MeetingPriority), default=MeetingPriority.NORMAL)
    status: Mapped[MeetingStatus] = mapped_column(Enum(MeetingStatus), default=MeetingStatus.SCHEDULED)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    # Location JSON: {building, block, floor, room, hall, outdoor_location, gps_lat, gps_lng, maps_link}
    location: Mapped[Optional[dict]] = mapped_column(JSON)
    organizer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False
    )
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True
    )
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False)
    recurrence: Mapped[Optional[dict]] = mapped_column(JSON)  # {frequency, interval, end_date, days}
    parent_meeting_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True
    )
    meeting_notes: Mapped[Optional[str]] = mapped_column(Text)
    ai_summary: Mapped[Optional[str]] = mapped_column(Text)
    ai_action_items: Mapped[Optional[dict]] = mapped_column(JSON)
    qr_code_token: Mapped[Optional[str]] = mapped_column(String(100), unique=True)
    qr_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    allow_gps_attendance: Mapped[bool] = mapped_column(Boolean, default=False)
    reminder_config: Mapped[Optional[dict]] = mapped_column(JSON)  # custom reminders
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    cancelled_reason: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    organization: Mapped["Organization"] = relationship("Organization", back_populates="meetings")
    organizer: Mapped["Employee"] = relationship("Employee", foreign_keys=[organizer_id])
    department: Mapped[Optional["Department"]] = relationship("Department", back_populates="meetings")
    participants: Mapped[List["MeetingParticipant"]] = relationship(
        "MeetingParticipant", back_populates="meeting", cascade="all, delete-orphan"
    )
    attendances: Mapped[List["Attendance"]] = relationship(
        "Attendance", back_populates="meeting", cascade="all, delete-orphan"
    )
    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="meeting")
    files: Mapped[List["File"]] = relationship("File", back_populates="meeting")

    __table_args__ = (
        UniqueConstraint("organization_id", "meeting_number", name="uq_meeting_number_org"),
        Index("ix_meetings_org_id", "organization_id"),
        Index("ix_meetings_date", "date"),
        Index("ix_meetings_status", "status"),
        Index("ix_meetings_organizer", "organizer_id"),
    )


class MeetingParticipant(TimestampMixin, Base):
    __tablename__ = "meeting_participants"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), primary_key=True
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), primary_key=True
    )
    response: Mapped[ResponseStatus] = mapped_column(
        Enum(ResponseStatus), default=ResponseStatus.PENDING
    )
    response_reason: Mapped[Optional[str]] = mapped_column(String(255))
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    is_organizer: Mapped[bool] = mapped_column(Boolean, default=False)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="participants")
    employee: Mapped["Employee"] = relationship("Employee", back_populates="meeting_participants")


class Attendance(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "attendances"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[AttendanceStatus] = mapped_column(Enum(AttendanceStatus), default=AttendanceStatus.ABSENT)
    method: Mapped[AttendanceMethod] = mapped_column(Enum(AttendanceMethod), default=AttendanceMethod.QR)
    checked_in_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    gps_lat: Mapped[Optional[float]] = mapped_column(Float)
    gps_lng: Mapped[Optional[float]] = mapped_column(Float)
    device_info: Mapped[Optional[str]] = mapped_column(String(255))
    marked_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))  # for manual
    notes: Mapped[Optional[str]] = mapped_column(Text)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="attendances")
    employee: Mapped["Employee"] = relationship("Employee", back_populates="attendances")

    __table_args__ = (
        UniqueConstraint("meeting_id", "employee_id", name="uq_attendance_meeting_employee"),
        Index("ix_attendance_meeting_id", "meeting_id"),
        Index("ix_attendance_employee_id", "employee_id"),
    )


# ─────────────────────────────────────────────
# Announcement
# ─────────────────────────────────────────────

class Announcement(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "announcements"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[AnnouncementPriority] = mapped_column(
        Enum(AnnouncementPriority), default=AnnouncementPriority.NORMAL
    )
    target_type: Mapped[AnnouncementTargetType] = mapped_column(
        Enum(AnnouncementTargetType), default=AnnouncementTargetType.ALL
    )
    target_ids: Mapped[Optional[dict]] = mapped_column(JSON)  # list of dept/shift/employee IDs
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    publish_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    attachments: Mapped[Optional[dict]] = mapped_column(JSON)  # list of file IDs

    organization: Mapped["Organization"] = relationship("Organization", back_populates="announcements")
    creator: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("ix_announcements_org_id", "organization_id"),
        Index("ix_announcements_publish_at", "publish_at"),
    )


# ─────────────────────────────────────────────
# Notification
# ─────────────────────────────────────────────

class Notification(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "notifications"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[NotificationType] = mapped_column(Enum(NotificationType))
    channel: Mapped[NotificationChannel] = mapped_column(Enum(NotificationChannel), default=NotificationChannel.IN_APP)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[NotificationStatus] = mapped_column(Enum(NotificationStatus), default=NotificationStatus.PENDING)
    payload: Mapped[Optional[dict]] = mapped_column(JSON)  # extra context: meeting_id, etc.
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text)

    user: Mapped["User"] = relationship("User", back_populates="notifications")

    __table_args__ = (
        Index("ix_notifications_user_id", "user_id"),
        Index("ix_notifications_status", "status"),
        Index("ix_notifications_org_id", "organization_id"),
    )


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    push_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    meeting_reminders: Mapped[bool] = mapped_column(Boolean, default=True)
    announcement_alerts: Mapped[bool] = mapped_column(Boolean, default=True)
    task_alerts: Mapped[bool] = mapped_column(Boolean, default=True)
    reminder_minutes: Mapped[Optional[dict]] = mapped_column(JSON, default=lambda: [1440, 60, 15])
    push_subscription: Mapped[Optional[dict]] = mapped_column(JSON)  # WebPush subscription object

    user: Mapped["User"] = relationship("User")


# ─────────────────────────────────────────────
# Task
# ─────────────────────────────────────────────

class Task(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "tasks"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    meeting_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    assigned_to: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True
    )
    assigned_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    priority: Mapped[TaskPriority] = mapped_column(Enum(TaskPriority), default=TaskPriority.MEDIUM)
    status: Mapped[TaskStatus] = mapped_column(Enum(TaskStatus), default=TaskStatus.TODO)
    completion_notes: Mapped[Optional[str]] = mapped_column(Text)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    organization: Mapped["Organization"] = relationship("Organization")
    meeting: Mapped[Optional["Meeting"]] = relationship("Meeting", back_populates="tasks")
    assigned_to_employee: Mapped[Optional["Employee"]] = relationship("Employee", back_populates="tasks", foreign_keys=[assigned_to])
    assigner: Mapped["User"] = relationship("User")

    __table_args__ = (
        Index("ix_tasks_org_id", "organization_id"),
        Index("ix_tasks_assigned_to", "assigned_to"),
        Index("ix_tasks_status", "status"),
    )


# ─────────────────────────────────────────────
# Leave
# ─────────────────────────────────────────────

class LeaveRequest(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "leave_requests"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    leave_type: Mapped[LeaveType] = mapped_column(Enum(LeaveType), default=LeaveType.CASUAL)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[LeaveStatus] = mapped_column(Enum(LeaveStatus), default=LeaveStatus.PENDING)
    reviewed_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    review_notes: Mapped[Optional[str]] = mapped_column(Text)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    document_url: Mapped[Optional[str]] = mapped_column(String(500))

    organization: Mapped["Organization"] = relationship("Organization")
    employee: Mapped["Employee"] = relationship("Employee", back_populates="leave_requests")
    reviewer: Mapped[Optional["User"]] = relationship("User")

    __table_args__ = (
        Index("ix_leave_org_id", "organization_id"),
        Index("ix_leave_employee_id", "employee_id"),
        Index("ix_leave_status", "status"),
    )


# ─────────────────────────────────────────────
# File
# ─────────────────────────────────────────────

class File(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "files"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)  # S3 object key
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    meeting_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True
    )
    announcement_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("announcements.id", ondelete="SET NULL"), nullable=True
    )
    task_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True
    )

    organization: Mapped["Organization"] = relationship("Organization")
    uploader: Mapped["User"] = relationship("User")
    meeting: Mapped[Optional["Meeting"]] = relationship("Meeting", back_populates="files")

    __table_args__ = (
        Index("ix_files_org_id", "organization_id"),
    )


# ─────────────────────────────────────────────
# Audit Log
# ─────────────────────────────────────────────

class AuditLog(UUIDMixin, Base):
    __tablename__ = "audit_logs"

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource: Mapped[Optional[str]] = mapped_column(String(100))
    resource_id: Mapped[Optional[str]] = mapped_column(String(100))
    result: Mapped[str] = mapped_column(String(20), default="success")  # success / failure
    ip_address: Mapped[Optional[str]] = mapped_column(String(50))
    user_agent: Mapped[Optional[str]] = mapped_column(String(500))
    details: Mapped[Optional[dict]] = mapped_column(JSON)

    user: Mapped[Optional["User"]] = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("ix_audit_logs_org_id", "organization_id"),
        Index("ix_audit_logs_user_id", "user_id"),
        Index("ix_audit_logs_action", "action"),
        Index("ix_audit_logs_created_at", "created_at"),
    )


# ─────────────────────────────────────────────
# AI Interaction
# ─────────────────────────────────────────────

class AIInteraction(UUIDMixin, Base):
    __tablename__ = "ai_interactions"

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    interaction_type: Mapped[str] = mapped_column(String(50))  # chat, schedule, summarize, analytics
    query: Mapped[str] = mapped_column(Text, nullable=False)
    response: Mapped[Optional[str]] = mapped_column(Text)
    context_snapshot: Mapped[Optional[dict]] = mapped_column(JSON)
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer)
    latency_ms: Mapped[Optional[int]] = mapped_column(Integer)

    user: Mapped["User"] = relationship("User", back_populates="ai_interactions")

    __table_args__ = (
        Index("ix_ai_interactions_user_id", "user_id"),
        Index("ix_ai_interactions_org_id", "organization_id"),
    )


# ─────────────────────────────────────────────
# Employee Sequence Counter (for EMP-XXXXXX)
# ─────────────────────────────────────────────

class EmployeeSequence(Base):
    __tablename__ = "employee_sequences"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True
    )
    last_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class MeetingSequence(Base):
    __tablename__ = "meeting_sequences"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True
    )
    last_number: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

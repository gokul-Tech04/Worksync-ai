"""Notifications, Announcements, Tasks, Dashboard endpoints."""
from uuid import UUID
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.core.database import get_db
from app.api.deps import get_current_user, require_hr_or_above
from app.models import (
    User, Notification, NotificationStatus, NotificationPreference,
    Announcement, Task, TaskStatus, Employee,
)
from app.schemas import (
    AnnouncementCreate, AnnouncementUpdate, AnnouncementResponse,
    TaskCreate, TaskUpdate, TaskResponse,
    NotificationResponse, NotificationPreferenceUpdate,
    MessageResponse, AdminDashboard, EmployeeDashboard,
)

notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])
announcements_router = APIRouter(prefix="/announcements", tags=["Announcements"])
tasks_router = APIRouter(prefix="/tasks", tags=["Tasks"])
dashboard_router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


# ─── Notifications ──────────────────────────────────────────────────────────

@notifications_router.get("", response_model=list)
async def list_notifications(
    unread_only: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    filters = [
        Notification.user_id == current_user.id,
        Notification.organization_id == current_user.organization_id,
    ]
    if unread_only:
        filters.append(Notification.read_at.is_(None))

    stmt = select(Notification).where(and_(*filters)).order_by(Notification.created_at.desc()).limit(50)
    result = await db.execute(stmt)
    notifs = result.scalars().all()

    return [
        {
            "id": n.id, "type": n.type, "channel": n.channel,
            "title": n.title, "body": n.body, "status": n.status,
            "payload": n.payload, "sent_at": n.sent_at,
            "read_at": n.read_at, "created_at": n.created_at,
        }
        for n in notifs
    ]


@notifications_router.post("/{notification_id}/read", response_model=MessageResponse)
async def mark_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Notification).where(
        Notification.id == notification_id, Notification.user_id == current_user.id
    )
    result = await db.execute(stmt)
    notif = result.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.read_at = datetime.now(timezone.utc)
    notif.status = NotificationStatus.READ
    return MessageResponse(message="Marked as read")


@notifications_router.post("/mark-all-read", response_model=MessageResponse)
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    stmt = select(Notification).where(
        Notification.user_id == current_user.id,
        Notification.read_at.is_(None),
    )
    result = await db.execute(stmt)
    for n in result.scalars().all():
        n.read_at = now
        n.status = NotificationStatus.READ
    return MessageResponse(message="All notifications marked as read")


# ─── Announcements ──────────────────────────────────────────────────────────

@announcements_router.get("", response_model=list)
async def list_announcements(
    pinned_only: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    filters = [
        Announcement.organization_id == current_user.organization_id,
        # Published (either no publish_at or publish_at in the past)
        (Announcement.publish_at.is_(None) | (Announcement.publish_at <= now)),
        # Not expired
        (Announcement.expires_at.is_(None) | (Announcement.expires_at > now)),
    ]
    if pinned_only:
        filters.append(Announcement.is_pinned == True)

    stmt = (
        select(Announcement)
        .where(and_(*filters))
        .order_by(Announcement.is_pinned.desc(), Announcement.created_at.desc())
        .limit(50)
    )
    result = await db.execute(stmt)
    announcements = result.scalars().all()
    return [
        {
            "id": a.id, "title": a.title, "body": a.body,
            "priority": a.priority, "target_type": a.target_type,
            "is_pinned": a.is_pinned, "publish_at": a.publish_at,
            "expires_at": a.expires_at, "created_by": a.created_by,
            "created_at": a.created_at,
        }
        for a in announcements
    ]


@announcements_router.post("", status_code=status.HTTP_201_CREATED)
async def create_announcement(
    data: AnnouncementCreate,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    ann = Announcement(
        organization_id=current_user.organization_id,
        title=data.title, body=data.body,
        priority=data.priority, target_type=data.target_type,
        target_ids={"ids": [str(id) for id in data.target_ids]} if data.target_ids else None,
        is_pinned=data.is_pinned,
        publish_at=data.publish_at,
        expires_at=data.expires_at,
        created_by=current_user.id,
    )
    db.add(ann)
    await db.flush()
    await db.refresh(ann)
    return {"id": ann.id, "title": ann.title, "message": "Announcement created"}


@announcements_router.put("/{ann_id}", response_model=MessageResponse)
async def update_announcement(
    ann_id: UUID,
    data: AnnouncementUpdate,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Announcement).where(
        Announcement.id == ann_id, Announcement.organization_id == current_user.organization_id
    )
    result = await db.execute(stmt)
    ann = result.scalar_one_or_none()
    if not ann:
        raise HTTPException(status_code=404, detail="Announcement not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(ann, field, value)
    return MessageResponse(message="Announcement updated")


@announcements_router.delete("/{ann_id}", response_model=MessageResponse)
async def delete_announcement(
    ann_id: UUID,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Announcement).where(
        Announcement.id == ann_id, Announcement.organization_id == current_user.organization_id
    )
    result = await db.execute(stmt)
    ann = result.scalar_one_or_none()
    if not ann:
        raise HTTPException(status_code=404, detail="Announcement not found")
    await db.delete(ann)
    return MessageResponse(message="Announcement deleted")


# ─── Tasks ──────────────────────────────────────────────────────────────────

@tasks_router.get("", response_model=list)
async def list_tasks(
    status_filter: Optional[str] = Query(None, alias="status"),
    assigned_to: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    filters = [Task.organization_id == current_user.organization_id]
    if status_filter:
        filters.append(Task.status == TaskStatus(status_filter))
    if assigned_to:
        filters.append(Task.assigned_to == assigned_to)
    elif current_user.role.value == "employee":
        # Employees see only their own tasks
        emp_result = await db.execute(
            select(Employee).where(Employee.user_id == current_user.id)
        )
        emp = emp_result.scalar_one_or_none()
        if emp:
            filters.append(Task.assigned_to == emp.id)

    stmt = select(Task).where(and_(*filters)).order_by(Task.due_date.asc().nullslast(), Task.created_at.desc())
    result = await db.execute(stmt)
    tasks = result.scalars().all()
    return [
        {
            "id": t.id, "title": t.title, "description": t.description,
            "assigned_to": t.assigned_to, "due_date": t.due_date,
            "priority": t.priority, "status": t.status,
            "meeting_id": t.meeting_id, "completed_at": t.completed_at,
            "created_at": t.created_at,
        }
        for t in tasks
    ]


@tasks_router.post("", status_code=status.HTTP_201_CREATED)
async def create_task(
    data: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    task = Task(
        organization_id=current_user.organization_id,
        title=data.title, description=data.description,
        assigned_to=data.assigned_to, due_date=data.due_date,
        priority=data.priority, meeting_id=data.meeting_id,
        assigned_by=current_user.id,
    )
    db.add(task)
    await db.flush()
    await db.refresh(task)
    return {"id": task.id, "title": task.title, "message": "Task created"}


@tasks_router.put("/{task_id}", response_model=MessageResponse)
async def update_task(
    task_id: UUID,
    data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Task).where(
        Task.id == task_id, Task.organization_id == current_user.organization_id
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    update_data = data.model_dump(exclude_unset=True)
    if "status" in update_data and update_data["status"] == TaskStatus.COMPLETED:
        task.completed_at = datetime.now(timezone.utc)
    for field, value in update_data.items():
        setattr(task, field, value)
    return MessageResponse(message="Task updated")


# ─── Dashboard ──────────────────────────────────────────────────────────────

@dashboard_router.get("/admin")
async def admin_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from datetime import date
    from app.models import Meeting, MeetingStatus, EmployeeStatus
    org_id = current_user.organization_id
    today = date.today()

    # Employee counts
    total_emp = (await db.execute(
        select(func.count()).select_from(Employee).where(Employee.organization_id == org_id)
    )).scalar_one()
    active_emp = (await db.execute(
        select(func.count()).select_from(Employee).where(
            Employee.organization_id == org_id, Employee.status == EmployeeStatus.ACTIVE
        )
    )).scalar_one()

    # Department / Shift counts
    from app.models import Department, Shift
    dept_count = (await db.execute(
        select(func.count()).select_from(Department).where(Department.organization_id == org_id)
    )).scalar_one()
    shift_count = (await db.execute(
        select(func.count()).select_from(Shift).where(Shift.organization_id == org_id)
    )).scalar_one()

    # Meeting counts
    from app.models import Meeting, MeetingStatus
    todays_count = (await db.execute(
        select(func.count()).select_from(Meeting).where(
            Meeting.organization_id == org_id,
            Meeting.date == today,
            Meeting.status != MeetingStatus.CANCELLED,
        )
    )).scalar_one()
    upcoming_count = (await db.execute(
        select(func.count()).select_from(Meeting).where(
            Meeting.organization_id == org_id,
            Meeting.date > today,
            Meeting.status == MeetingStatus.SCHEDULED,
        )
    )).scalar_one()

    # Recent meetings
    from app.repositories.meeting import MeetingRepository
    repo = MeetingRepository(db)
    recent, _ = await repo.list_for_org(org_id=org_id, limit=5)

    # Announcement count
    ann_count = (await db.execute(
        select(func.count()).select_from(Announcement).where(
            Announcement.organization_id == org_id
        )
    )).scalar_one()

    # Task pending count
    task_count = (await db.execute(
        select(func.count()).select_from(Task).where(
            Task.organization_id == org_id,
            Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]),
        )
    )).scalar_one()

    return {
        "total_employees": total_emp,
        "active_employees": active_emp,
        "total_departments": dept_count,
        "total_shifts": shift_count,
        "todays_meetings": todays_count,
        "upcoming_meetings": upcoming_count,
        "attendance_rate_7d": 0.0,  # computed from attendance table in phase 2
        "pending_responses": 0,
        "active_announcements": ann_count,
        "pending_tasks": task_count,
        "emergency_alerts": 0,
        "recent_meetings": [
            {
                "id": m.id, "meeting_number": m.meeting_number, "title": m.title,
                "meeting_type": m.meeting_type, "priority": m.priority, "status": m.status,
                "date": m.date, "start_time": m.start_time, "end_time": m.end_time,
            }
            for m in recent
        ],
    }


@dashboard_router.get("/employee")
async def employee_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from datetime import date
    from app.models import MeetingStatus
    from app.repositories.employee import EmployeeRepository
    from app.repositories.meeting import MeetingRepository
    emp_repo = EmployeeRepository(db)
    meet_repo = MeetingRepository(db)

    employee = await emp_repo.get_by_user_id(current_user.id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee profile not found")

    today = date.today()
    my_meetings = await meet_repo.list_for_employee(
        employee_id=employee.id,
        org_id=current_user.organization_id,
        from_date=today,
    )

    todays = [m for m in my_meetings if m.date == today]
    future = [m for m in my_meetings if m.date > today]

    # Unread notifications
    unread_count = (await db.execute(
        select(func.count()).select_from(Notification).where(
            Notification.user_id == current_user.id,
            Notification.read_at.is_(None),
        )
    )).scalar_one()

    # Active tasks
    task_count = (await db.execute(
        select(func.count()).select_from(Task).where(
            Task.assigned_to == employee.id,
            Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]),
        )
    )).scalar_one()

    return {
        "employee_id": employee.id,
        "employee_number": employee.employee_number,
        "full_name": employee.full_name,
        "designation": employee.designation,
        "todays_meetings": [
            {
                "id": m.id, "title": m.title, "meeting_type": m.meeting_type,
                "date": m.date, "start_time": m.start_time, "end_time": m.end_time,
                "status": m.status,
            }
            for m in todays
        ],
        "next_meeting": {
            "id": future[0].id, "title": future[0].title,
            "date": future[0].date, "start_time": future[0].start_time,
        } if future else None,
        "unread_notifications": unread_count,
        "active_tasks": task_count,
    }

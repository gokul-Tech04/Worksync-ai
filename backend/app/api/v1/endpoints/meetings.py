"""Meeting API endpoints: CRUD, participants, responses, attendance, QR."""
from typing import Optional
from uuid import UUID
from datetime import date
import math

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_employee, require_supervisor_or_above
from app.models import User, Employee, UserRole, MeetingStatus, ResponseStatus
from app.repositories.meeting import MeetingRepository
from app.repositories.employee import EmployeeRepository
from app.services.meeting import MeetingService
from app.schemas import (
    MeetingCreate, MeetingUpdate, MeetingResponse, MeetingBriefResponse,
    MeetingConflictCheck, ParticipantSelection, MeetingResponseRequest,
    ParticipantResponse, AttendanceDashboard, AttendanceResponse,
    QRCheckInRequest, ManualAttendanceRequest, PaginatedResponse, MessageResponse,
)

router = APIRouter(prefix="/meetings", tags=["Meetings"])


@router.get("", response_model=PaginatedResponse)
async def list_meetings(
    status_filter: Optional[str] = Query(None, alias="status"),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    department_id: Optional[UUID] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    status_enum = MeetingStatus(status_filter) if status_filter else None
    repo = MeetingRepository(db)
    meetings, total = await repo.list_for_org(
        org_id=current_user.organization_id,
        status=status_enum,
        from_date=from_date,
        to_date=to_date,
        department_id=department_id,
        skip=(page - 1) * page_size,
        limit=page_size,
    )

    items = []
    for m in meetings:
        counts = await repo.get_response_counts(m.id)
        items.append({
            "id": m.id,
            "meeting_number": m.meeting_number,
            "title": m.title,
            "meeting_type": m.meeting_type,
            "priority": m.priority,
            "status": m.status,
            "date": m.date,
            "start_time": m.start_time,
            "end_time": m.end_time,
            "organizer_name": m.organizer.full_name if m.organizer else None,
            "participant_count": sum(counts.values()),
        })

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 1,
    )


@router.post("", response_model=MeetingResponse, status_code=status.HTTP_201_CREATED)
async def create_meeting(
    data: MeetingCreate,
    current_user: User = Depends(get_current_user),
    current_employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    # Only supervisors and above can create meetings
    if current_user.role not in (
        UserRole.SUPER_ADMIN, UserRole.COMPANY_ADMIN, UserRole.HR, UserRole.SUPERVISOR
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")

    svc = MeetingService(db)
    meeting = await svc.create_meeting(
        org_id=current_user.organization_id,
        organizer_employee=current_employee,
        data=data,
    )

    repo = MeetingRepository(db)
    meeting = await repo.get_with_relations(meeting.id, current_user.organization_id)
    counts = await repo.get_response_counts(meeting.id)

    return _build_meeting_response(meeting, counts)


@router.get("/my", response_model=PaginatedResponse)
async def my_meetings(
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    current_employee: Employee = Depends(get_current_employee),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get meetings for the currently logged-in employee."""
    repo = MeetingRepository(db)
    meetings = await repo.list_for_employee(
        employee_id=current_employee.id,
        org_id=current_user.organization_id,
        from_date=from_date,
        to_date=to_date,
    )

    items = []
    for m in meetings:
        counts = await repo.get_response_counts(m.id)
        participant = await repo.get_participant(m.id, current_employee.id)
        items.append({
            "id": m.id,
            "meeting_number": m.meeting_number,
            "title": m.title,
            "meeting_type": m.meeting_type,
            "priority": m.priority,
            "status": m.status,
            "date": m.date,
            "start_time": m.start_time,
            "end_time": m.end_time,
            "participant_count": sum(counts.values()),
            "my_response": participant.response if participant else None,
        })

    return PaginatedResponse(
        items=items, total=len(items), page=1, page_size=len(items) or 1, total_pages=1
    )


@router.get("/{meeting_id}", response_model=MeetingResponse)
async def get_meeting(
    meeting_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = MeetingRepository(db)
    meeting = await repo.get_with_relations(meeting_id, current_user.organization_id)
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    counts = await repo.get_response_counts(meeting.id)
    return _build_meeting_response(meeting, counts)


@router.put("/{meeting_id}", response_model=MeetingResponse)
async def update_meeting(
    meeting_id: UUID,
    data: MeetingUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = MeetingRepository(db)
    meeting = await repo.get_with_relations(meeting_id, current_user.organization_id)
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    # Only organizer or admin can update
    if current_user.role not in (UserRole.SUPER_ADMIN, UserRole.COMPANY_ADMIN, UserRole.HR):
        emp_result = await db.execute(
            select(Employee).where(Employee.user_id == current_user.id)
        )
        emp = emp_result.scalar_one_or_none()
        if not emp or emp.id != meeting.organizer_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the organizer can update this meeting")

    update_data = data.model_dump(exclude_unset=True)
    if "location" in update_data and update_data["location"]:
        update_data["location"] = update_data["location"].model_dump() if hasattr(update_data["location"], "model_dump") else update_data["location"]
    for field, value in update_data.items():
        setattr(meeting, field, value)
    await db.flush()

    counts = await repo.get_response_counts(meeting.id)
    return _build_meeting_response(meeting, counts)


@router.post("/{meeting_id}/cancel", response_model=MessageResponse)
async def cancel_meeting(
    meeting_id: UUID,
    reason: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from datetime import datetime, timezone
    repo = MeetingRepository(db)
    meeting = await repo.get(meeting_id, current_user.organization_id)
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    meeting.status = MeetingStatus.CANCELLED
    meeting.cancelled_reason = reason
    meeting.cancelled_at = datetime.now(timezone.utc)
    await db.flush()
    return MessageResponse(message="Meeting cancelled successfully")


# ─── Responses ─────────────────────────────────────────────────────────────

@router.post("/{meeting_id}/respond", response_model=dict)
async def respond_to_meeting(
    meeting_id: UUID,
    data: MeetingResponseRequest,
    current_employee: Employee = Depends(get_current_employee),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = MeetingRepository(db)
    meeting = await repo.get(meeting_id, current_user.organization_id)
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    svc = MeetingService(db)
    try:
        participant = await svc.respond_to_meeting(
            meeting_id, current_employee.id, data.response, data.reason
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return {"message": "Response recorded", "response": participant.response.value}


@router.get("/{meeting_id}/participants", response_model=list)
async def get_participants(
    meeting_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = MeetingRepository(db)
    meeting = await repo.get(meeting_id, current_user.organization_id)
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    participants = await repo.get_participants(meeting_id)
    return [
        {
            "employee_id": p.employee_id,
            "employee_number": p.employee.employee_number if p.employee else None,
            "full_name": p.employee.full_name if p.employee else None,
            "department_name": p.employee.department.name if p.employee and p.employee.department else None,
            "response": p.response.value,
            "response_reason": p.response_reason,
            "responded_at": p.responded_at,
            "is_organizer": p.is_organizer,
        }
        for p in participants
    ]


# ─── Attendance ─────────────────────────────────────────────────────────────

@router.post("/{meeting_id}/attendance/qr-checkin", response_model=dict)
async def qr_checkin(
    meeting_id: UUID,
    data: QRCheckInRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    svc = MeetingService(db)
    try:
        attendance = await svc.record_qr_attendance(
            org_id=current_user.organization_id,
            meeting_qr_token=data.qr_token,
            employee_qr_token=data.employee_qr_token,
            gps_lat=data.gps_lat,
            gps_lng=data.gps_lng,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return {
        "message": "Attendance recorded successfully",
        "status": attendance.status.value,
        "checked_in_at": attendance.checked_in_at,
    }


@router.get("/{meeting_id}/attendance", response_model=AttendanceDashboard)
async def get_attendance_dashboard(
    meeting_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = MeetingRepository(db)
    meeting = await repo.get(meeting_id, current_user.organization_id)
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    from app.models import AttendanceStatus
    attendances = await repo.get_attendance(meeting_id)
    counts = await repo.get_response_counts(meeting_id)

    present = sum(1 for a in attendances if a.status == AttendanceStatus.PRESENT)
    late = sum(1 for a in attendances if a.status == AttendanceStatus.LATE)
    absent = sum(1 for a in attendances if a.status == AttendanceStatus.ABSENT)
    excused = sum(1 for a in attendances if a.status == AttendanceStatus.EXCUSED)
    total = len(attendances)

    return AttendanceDashboard(
        meeting_id=meeting_id,
        total_participants=total,
        accepted=counts["accepted"],
        declined=counts["declined"],
        pending=counts["pending"],
        present=present,
        late=late,
        absent=absent,
        excused=excused,
        attendance_percentage=round(((present + late) / total * 100) if total else 0, 1),
        attendances=[
            AttendanceResponse(
                id=a.id,
                meeting_id=a.meeting_id,
                employee_id=a.employee_id,
                status=a.status,
                method=a.method,
                checked_in_at=a.checked_in_at,
            )
            for a in attendances
        ],
    )


@router.post("/{meeting_id}/qr-code", response_model=dict)
async def generate_meeting_qr(
    meeting_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate or refresh the meeting attendance QR code."""
    repo = MeetingRepository(db)
    meeting = await repo.get(meeting_id, current_user.organization_id)
    if not meeting:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meeting not found")

    svc = MeetingService(db)
    meeting = await svc.generate_meeting_qr(meeting)

    # Return QR as data URI
    import qrcode, io, base64
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(f"WORKSYNC:MTG:{meeting.qr_code_token}")
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    b64 = base64.b64encode(buffer.getvalue()).decode()

    return {
        "qr_token": meeting.qr_code_token,
        "qr_code_data": f"data:image/png;base64,{b64}",
        "expires_at": meeting.qr_expires_at,
    }


def _build_meeting_response(meeting, counts: dict) -> dict:
    return {
        "id": meeting.id,
        "organization_id": meeting.organization_id,
        "meeting_number": meeting.meeting_number,
        "title": meeting.title,
        "description": meeting.description,
        "agenda": meeting.agenda,
        "meeting_type": meeting.meeting_type,
        "priority": meeting.priority,
        "status": meeting.status,
        "date": meeting.date,
        "start_time": meeting.start_time,
        "end_time": meeting.end_time,
        "location": meeting.location,
        "organizer_id": meeting.organizer_id,
        "organizer_name": meeting.organizer.full_name if meeting.organizer else None,
        "department_id": meeting.department_id,
        "is_recurring": meeting.is_recurring,
        "recurrence": meeting.recurrence,
        "meeting_notes": meeting.meeting_notes,
        "ai_summary": meeting.ai_summary,
        "qr_code_token": meeting.qr_code_token,
        "qr_expires_at": meeting.qr_expires_at,
        "participant_count": sum(counts.values()),
        "accepted_count": counts["accepted"],
        "declined_count": counts["declined"],
        "pending_count": counts["pending"],
        "created_at": meeting.created_at,
    }

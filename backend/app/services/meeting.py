"""Meeting service: create, update, participant selection, conflict detection, QR."""
import secrets
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import (
    Meeting, MeetingParticipant, Attendance, AttendanceStatus, AttendanceMethod,
    Employee, MeetingStatus, ResponseStatus, MeetingPriority, Notification, 
    NotificationType, NotificationChannel, NotificationStatus,
)
from app.repositories.meeting import MeetingRepository
from app.repositories.employee import EmployeeRepository
from app.schemas import (
    MeetingCreate, MeetingUpdate, MeetingConflictCheck, ConflictWarning,
    ParticipantSelection, EmployeeBriefResponse,
)


class MeetingService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.meeting_repo = MeetingRepository(db)
        self.employee_repo = EmployeeRepository(db)

    async def resolve_participants(
        self, org_id: UUID, selection: ParticipantSelection
    ) -> List[Employee]:
        """Resolve flexible participant selection to a list of Employee objects."""
        employees: List[Employee] = []
        mode = selection.mode

        if mode == "individual" and selection.employee_ids:
            for emp_id in selection.employee_ids:
                emp = await self.employee_repo.get(emp_id, org_id)
                if emp:
                    employees.append(emp)

        elif mode == "department" and selection.department_ids:
            for dept_id in selection.department_ids:
                emps = await self.employee_repo.get_by_department(org_id, dept_id)
                employees.extend(emps)

        elif mode == "shift" and selection.shift_ids:
            for shift_id in selection.shift_ids:
                emps = await self.employee_repo.get_by_shift(org_id, shift_id)
                employees.extend(emps)

        elif mode == "department_shift":
            if selection.department_ids and selection.shift_ids:
                for dept_id in selection.department_ids:
                    for shift_id in selection.shift_ids:
                        emps = await self.employee_repo.get_by_department_and_shift(
                            org_id, dept_id, shift_id
                        )
                        employees.extend(emps)

        elif mode == "organization":
            employees = await self.employee_repo.get_all_active(org_id)

        elif mode == "custom":
            # Combination: start with departments/shifts, add individuals
            if selection.department_ids:
                for dept_id in selection.department_ids:
                    emps = await self.employee_repo.get_by_department(org_id, dept_id)
                    employees.extend(emps)
            if selection.shift_ids:
                for shift_id in selection.shift_ids:
                    emps = await self.employee_repo.get_by_shift(org_id, shift_id)
                    employees.extend(emps)
            if selection.employee_ids:
                for emp_id in selection.employee_ids:
                    emp = await self.employee_repo.get(emp_id, org_id)
                    if emp:
                        employees.append(emp)

        # Deduplicate
        seen_ids = set()
        unique_employees = []
        for emp in employees:
            if emp.id not in seen_ids:
                seen_ids.add(emp.id)
                unique_employees.append(emp)

        # Apply exclusions
        if selection.exclude_employee_ids:
            unique_employees = [
                e for e in unique_employees if e.id not in selection.exclude_employee_ids
            ]

        return unique_employees

    async def check_conflicts(
        self,
        org_id: UUID,
        date,
        start_time,
        end_time,
        employee_ids: List[UUID],
        exclude_meeting_id: Optional[UUID] = None,
    ) -> MeetingConflictCheck:
        conflicting_ids = await self.meeting_repo.check_conflicts(
            org_id, date, start_time, end_time, employee_ids, exclude_meeting_id
        )

        if not conflicting_ids:
            return MeetingConflictCheck(has_conflicts=False, warnings=[])

        # Fetch conflicting employees
        conflicting_employees = []
        for emp_id in conflicting_ids:
            emp = await self.employee_repo.get(emp_id, org_id)
            if emp:
                conflicting_employees.append(
                    EmployeeBriefResponse(
                        id=emp.id,
                        employee_number=emp.employee_number,
                        first_name=emp.first_name,
                        last_name=emp.last_name,
                        designation=emp.designation,
                        department_id=emp.department_id,
                        status=emp.status,
                    )
                )

        warning = ConflictWarning(
            conflicting_employee_count=len(conflicting_ids),
            conflicting_employees=conflicting_employees,
            message=(
                f"{len(conflicting_ids)} employee(s) already have another meeting "
                f"scheduled between {start_time.strftime('%I:%M %p')} and {end_time.strftime('%I:%M %p')}."
            ),
        )
        return MeetingConflictCheck(has_conflicts=True, warnings=[warning])

    async def create_meeting(
        self, org_id: UUID, organizer_employee: Employee, data: MeetingCreate
    ) -> Meeting:
        meeting_number = await self.meeting_repo.next_meeting_number(org_id)

        # Resolve participants
        participants = await self.resolve_participants(org_id, data.participants)

        meeting = Meeting(
            organization_id=org_id,
            meeting_number=meeting_number,
            title=data.title,
            description=data.description,
            agenda=data.agenda,
            meeting_type=data.meeting_type,
            priority=data.priority,
            date=data.date,
            start_time=data.start_time,
            end_time=data.end_time,
            location=data.location.model_dump() if data.location else None,
            organizer_id=organizer_employee.id,
            department_id=data.department_id,
            is_recurring=data.is_recurring,
            recurrence=data.recurrence.model_dump() if data.recurrence else None,
            allow_gps_attendance=data.allow_gps_attendance,
            reminder_config=data.reminder_config,
        )
        self.db.add(meeting)
        await self.db.flush()

        # Add organizer as participant (marked as organizer)
        organizer_participant = MeetingParticipant(
            meeting_id=meeting.id,
            employee_id=organizer_employee.id,
            response=ResponseStatus.ACCEPTED,
            is_organizer=True,
        )
        self.db.add(organizer_participant)

        # Add other participants
        for emp in participants:
            if emp.id == organizer_employee.id:
                continue  # organizer already added
            participant = MeetingParticipant(
                meeting_id=meeting.id,
                employee_id=emp.id,
                response=ResponseStatus.PENDING,
            )
            self.db.add(participant)

        await self.db.flush()

        # Create attendance placeholders for all participants
        for emp in participants:
            attendance = Attendance(
                meeting_id=meeting.id,
                employee_id=emp.id,
                status=AttendanceStatus.ABSENT,
                method=AttendanceMethod.QR,
            )
            self.db.add(attendance)

        await self.db.flush()

        # Schedule notifications (async via Celery)
        await self._schedule_notifications(meeting, participants, org_id)

        return meeting

    async def generate_meeting_qr(self, meeting: Meeting) -> Meeting:
        """Generate or refresh the meeting attendance QR code."""
        qr_token = secrets.token_urlsafe(32)
        meeting.qr_code_token = qr_token
        # QR expires 2 hours after meeting end or immediately configurable
        from datetime import date as d_type
        meeting_end_dt = datetime.combine(meeting.date, meeting.end_time).replace(
            tzinfo=timezone.utc
        )
        meeting.qr_expires_at = meeting_end_dt + timedelta(hours=2)
        await self.db.flush()
        return meeting

    async def record_qr_attendance(
        self,
        org_id: UUID,
        meeting_qr_token: str,
        employee_qr_token: str,
        gps_lat: Optional[float] = None,
        gps_lng: Optional[float] = None,
    ) -> Attendance:
        """Validate QR tokens and record attendance."""
        now = datetime.now(timezone.utc)

        # Validate meeting QR
        meeting = await self.meeting_repo.get_by_qr_token(meeting_qr_token)
        if not meeting or meeting.organization_id != org_id:
            raise ValueError("Invalid meeting QR code")
        if meeting.qr_expires_at and now > meeting.qr_expires_at:
            raise ValueError("Meeting QR code has expired")

        # Validate employee QR
        employee = await self.employee_repo.get_by_qr_token(employee_qr_token)
        if not employee or employee.organization_id != org_id:
            raise ValueError("Invalid employee QR code")

        # Check if employee is a participant
        participant = await self.meeting_repo.get_participant(meeting.id, employee.id)
        if not participant:
            raise ValueError("You are not a participant of this meeting")

        # Check for duplicate check-in
        existing = await self.meeting_repo.get_attendance_for_employee(meeting.id, employee.id)

        # Determine if late
        meeting_start_dt = datetime.combine(meeting.date, meeting.start_time).replace(
            tzinfo=timezone.utc
        )
        grace_minutes = 10
        is_late = now > (meeting_start_dt + timedelta(minutes=grace_minutes))

        if existing:
            if existing.status in (AttendanceStatus.PRESENT, AttendanceStatus.LATE):
                raise ValueError("Attendance already recorded")
            existing.status = AttendanceStatus.LATE if is_late else AttendanceStatus.PRESENT
            existing.method = AttendanceMethod.QR
            existing.checked_in_at = now
            existing.gps_lat = gps_lat
            existing.gps_lng = gps_lng
            await self.db.flush()
            return existing

        attendance = Attendance(
            meeting_id=meeting.id,
            employee_id=employee.id,
            status=AttendanceStatus.LATE if is_late else AttendanceStatus.PRESENT,
            method=AttendanceMethod.QR,
            checked_in_at=now,
            gps_lat=gps_lat,
            gps_lng=gps_lng,
        )
        self.db.add(attendance)
        await self.db.flush()
        return attendance

    async def _schedule_notifications(
        self, meeting: Meeting, participants: List[Employee], org_id: UUID
    ):
        """Create notification records and dispatch Celery tasks."""
        for emp in participants:
            if not emp.user_id:
                continue
            # In-app notification
            notif = Notification(
                organization_id=org_id,
                user_id=emp.user_id,
                type=NotificationType.MEETING_INVITATION,
                channel=NotificationChannel.IN_APP,
                title=f"Meeting Invitation: {meeting.title}",
                body=(
                    f"You have been invited to '{meeting.title}' on "
                    f"{meeting.date.strftime('%B %d, %Y')} at "
                    f"{meeting.start_time.strftime('%I:%M %p')}."
                ),
                status=NotificationStatus.PENDING,
                payload={
                    "meeting_id": str(meeting.id),
                    "meeting_number": meeting.meeting_number,
                },
            )
            self.db.add(notif)

        await self.db.flush()

        # Dispatch async email/push tasks
        try:
            from app.workers.tasks import send_meeting_invitations
            send_meeting_invitations.delay(str(meeting.id), str(org_id))
        except Exception:
            pass  # Celery not running in test/dev mode — graceful degradation

    async def respond_to_meeting(
        self, meeting_id: UUID, employee_id: UUID, response: ResponseStatus, reason: Optional[str]
    ) -> MeetingParticipant:
        participant = await self.meeting_repo.get_participant(meeting_id, employee_id)
        if not participant:
            raise ValueError("You are not a participant of this meeting")
        participant.response = response
        participant.response_reason = reason
        participant.responded_at = datetime.now(timezone.utc)
        await self.db.flush()
        return participant

"""Meeting repository with conflict detection and participant queries."""
from typing import Optional, List, Tuple
from uuid import UUID
from datetime import date, time
from sqlalchemy import select, func, and_, or_, update as sql_update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Meeting, MeetingParticipant, MeetingSequence, MeetingStatus,
    ResponseStatus, Attendance, AttendanceStatus,
)
from app.repositories.base import BaseRepository


class MeetingRepository(BaseRepository[Meeting]):
    def __init__(self, db: AsyncSession):
        super().__init__(Meeting, db)

    async def get_with_relations(self, id: UUID, org_id: UUID) -> Optional[Meeting]:
        stmt = (
            select(Meeting)
            .where(Meeting.id == id, Meeting.organization_id == org_id)
            .options(
                selectinload(Meeting.organizer),
                selectinload(Meeting.department),
                selectinload(Meeting.participants).selectinload(MeetingParticipant.employee),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_org(
        self,
        org_id: UUID,
        status: Optional[MeetingStatus] = None,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
        department_id: Optional[UUID] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[Meeting], int]:
        filters = [Meeting.organization_id == org_id]
        if status:
            filters.append(Meeting.status == status)
        if from_date:
            filters.append(Meeting.date >= from_date)
        if to_date:
            filters.append(Meeting.date <= to_date)
        if department_id:
            filters.append(Meeting.department_id == department_id)

        count_stmt = select(func.count()).select_from(Meeting).where(and_(*filters))
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = (
            select(Meeting)
            .where(and_(*filters))
            .options(selectinload(Meeting.organizer))
            .order_by(Meeting.date.asc(), Meeting.start_time.asc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def list_for_employee(
        self,
        employee_id: UUID,
        org_id: UUID,
        from_date: Optional[date] = None,
        to_date: Optional[date] = None,
    ) -> List[Meeting]:
        """Get meetings where the given employee is a participant."""
        stmt = (
            select(Meeting)
            .join(MeetingParticipant, Meeting.id == MeetingParticipant.meeting_id)
            .where(
                MeetingParticipant.employee_id == employee_id,
                Meeting.organization_id == org_id,
                Meeting.status != MeetingStatus.CANCELLED,
            )
        )
        if from_date:
            stmt = stmt.where(Meeting.date >= from_date)
        if to_date:
            stmt = stmt.where(Meeting.date <= to_date)
        stmt = stmt.order_by(Meeting.date.asc(), Meeting.start_time.asc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def check_conflicts(
        self,
        org_id: UUID,
        meeting_date: date,
        start_time: time,
        end_time: time,
        employee_ids: List[UUID],
        exclude_meeting_id: Optional[UUID] = None,
    ) -> List[UUID]:
        """Return employee IDs that already have a meeting in the given time window."""
        existing_participants_subq = (
            select(MeetingParticipant.employee_id)
            .join(Meeting, Meeting.id == MeetingParticipant.meeting_id)
            .where(
                Meeting.organization_id == org_id,
                Meeting.date == meeting_date,
                Meeting.status != MeetingStatus.CANCELLED,
                or_(
                    and_(Meeting.start_time < end_time, Meeting.end_time > start_time),
                ),
                MeetingParticipant.employee_id.in_(employee_ids),
            )
        )
        if exclude_meeting_id:
            existing_participants_subq = existing_participants_subq.where(
                Meeting.id != exclude_meeting_id
            )

        result = await self.db.execute(existing_participants_subq)
        return [row[0] for row in result.fetchall()]

    async def get_participant(
        self, meeting_id: UUID, employee_id: UUID
    ) -> Optional[MeetingParticipant]:
        stmt = select(MeetingParticipant).where(
            MeetingParticipant.meeting_id == meeting_id,
            MeetingParticipant.employee_id == employee_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_participants(self, meeting_id: UUID) -> List[MeetingParticipant]:
        stmt = (
            select(MeetingParticipant)
            .where(MeetingParticipant.meeting_id == meeting_id)
            .options(
                selectinload(MeetingParticipant.employee).selectinload(
                    __import__("app.models", fromlist=["Employee"]).Employee.department
                )
            )
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_attendance(self, meeting_id: UUID) -> List[Attendance]:
        stmt = select(Attendance).where(Attendance.meeting_id == meeting_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_attendance_for_employee(
        self, meeting_id: UUID, employee_id: UUID
    ) -> Optional[Attendance]:
        stmt = select(Attendance).where(
            Attendance.meeting_id == meeting_id,
            Attendance.employee_id == employee_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def next_meeting_number(self, org_id: UUID) -> str:
        stmt = (
            sql_update(MeetingSequence)
            .where(MeetingSequence.organization_id == org_id)
            .values(last_number=MeetingSequence.last_number + 1)
            .returning(MeetingSequence.last_number)
        )
        result = await self.db.execute(stmt)
        row = result.fetchone()
        if row is None:
            seq = MeetingSequence(organization_id=org_id, last_number=1)
            self.db.add(seq)
            await self.db.flush()
            return "MTG-000001"
        return f"MTG-{row[0]:06d}"

    async def get_by_qr_token(self, qr_token: str) -> Optional[Meeting]:
        stmt = select(Meeting).where(Meeting.qr_code_token == qr_token)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_todays_meetings(self, org_id: UUID, today: date) -> List[Meeting]:
        stmt = select(Meeting).where(
            Meeting.organization_id == org_id,
            Meeting.date == today,
            Meeting.status.in_([MeetingStatus.SCHEDULED, MeetingStatus.IN_PROGRESS]),
        ).order_by(Meeting.start_time)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_response_counts(self, meeting_id: UUID) -> dict:
        stmt = (
            select(MeetingParticipant.response, func.count())
            .where(MeetingParticipant.meeting_id == meeting_id)
            .group_by(MeetingParticipant.response)
        )
        result = await self.db.execute(stmt)
        counts = {row[0]: row[1] for row in result.fetchall()}
        return {
            "accepted": counts.get(ResponseStatus.ACCEPTED, 0),
            "declined": counts.get(ResponseStatus.DECLINED, 0),
            "maybe": counts.get(ResponseStatus.MAYBE, 0),
            "pending": counts.get(ResponseStatus.PENDING, 0),
        }

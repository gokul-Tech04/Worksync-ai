"""Background task definitions."""
from app.workers.celery_app import celery_app
import asyncio


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_meeting_invitations(self, meeting_id: str, org_id: str):
    """Send email invitations to all meeting participants."""
    try:
        asyncio.run(_send_invitations(meeting_id, org_id))
    except Exception as exc:
        raise self.retry(exc=exc)


async def _send_invitations(meeting_id: str, org_id: str):
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    from sqlalchemy import select
    from app.core.config import settings
    from app.models import Meeting, MeetingParticipant, Employee, User, Notification, NotificationStatus, NotificationChannel

    engine = create_async_engine(settings.DATABASE_URL)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with SessionLocal() as db:
        # Load meeting with participants
        stmt = select(Meeting).where(Meeting.id == meeting_id)
        result = await db.execute(stmt)
        meeting = result.scalar_one_or_none()
        if not meeting:
            return

        # Get participants
        parts_stmt = (
            select(MeetingParticipant)
            .where(MeetingParticipant.meeting_id == meeting_id)
        )
        parts_result = await db.execute(parts_stmt)
        participants = parts_result.scalars().all()

        from app.integrations.email.sender import send_email
        from datetime import timezone, datetime

        for part in participants:
            emp_stmt = select(Employee).where(Employee.id == part.employee_id)
            emp_result = await db.execute(emp_stmt)
            emp = emp_result.scalar_one_or_none()
            if not emp or not emp.email:
                continue

            # Send email
            await send_email(
                to_email=emp.email,
                to_name=emp.full_name,
                subject=f"Meeting Invitation: {meeting.title}",
                body=f"""
Dear {emp.first_name},

You have been invited to the following meeting:

Meeting: {meeting.title}
Date: {meeting.date.strftime('%A, %B %d, %Y')}
Time: {meeting.start_time.strftime('%I:%M %p')} - {meeting.end_time.strftime('%I:%M %p')}
Meeting ID: {meeting.meeting_number}

Please log in to WorkSync AI to accept or decline this invitation.

Best regards,
WorkSync AI
"""
            )

            # Mark notification as sent
            notif_stmt = (
                select(Notification)
                .where(
                    Notification.user_id == emp.user_id,
                    Notification.payload.op("->>")("meeting_id") == str(meeting_id),
                )
            )
            notif_result = await db.execute(notif_stmt)
            notif = notif_result.scalar_one_or_none()
            if notif:
                notif.status = NotificationStatus.SENT
                notif.sent_at = datetime.now(timezone.utc)

        await db.commit()

    await engine.dispose()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_meeting_reminder(self, meeting_id: str, reminder_type: str):
    """Send meeting reminders (24h, 1h, 15min before)."""
    try:
        asyncio.run(_send_reminders(meeting_id, reminder_type))
    except Exception as exc:
        raise self.retry(exc=exc)


async def _send_reminders(meeting_id: str, reminder_type: str):
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    from sqlalchemy import select
    from app.core.config import settings
    from app.models import Meeting, MeetingParticipant, Employee

    engine = create_async_engine(settings.DATABASE_URL)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with SessionLocal() as db:
        stmt = select(Meeting).where(Meeting.id == meeting_id)
        result = await db.execute(stmt)
        meeting = result.scalar_one_or_none()
        if not meeting:
            return

        reminder_labels = {"24h": "24 hours", "1h": "1 hour", "15min": "15 minutes"}
        label = reminder_labels.get(reminder_type, reminder_type)

        parts_stmt = select(MeetingParticipant).where(MeetingParticipant.meeting_id == meeting_id)
        parts_result = await db.execute(parts_stmt)
        participants = parts_result.scalars().all()

        from app.integrations.email.sender import send_email

        for part in participants:
            emp_stmt = select(Employee).where(Employee.id == part.employee_id)
            emp_result = await db.execute(emp_stmt)
            emp = emp_result.scalar_one_or_none()
            if not emp or not emp.email:
                continue

            await send_email(
                to_email=emp.email,
                to_name=emp.full_name,
                subject=f"Reminder: {meeting.title} starts in {label}",
                body=f"""
Dear {emp.first_name},

REMINDER: Your meeting starts in {label}.

Meeting: {meeting.title}
Date: {meeting.date.strftime('%A, %B %d, %Y')}
Time: {meeting.start_time.strftime('%I:%M %p')}

Please make sure you are prepared and on time.

WorkSync AI
"""
            )

    await engine.dispose()


@celery_app.task()
def send_email_task(to_email: str, to_name: str, subject: str, body: str):
    asyncio.run(_send_email_async(to_email, to_name, subject, body))


async def _send_email_async(to_email, to_name, subject, body):
    from app.integrations.email.sender import send_email
    await send_email(to_email=to_email, to_name=to_name, subject=subject, body=body)

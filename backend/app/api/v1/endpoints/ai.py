"""AI endpoints: chat assistant, meeting scheduler, meeting summarizer."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import date, datetime, timezone
import time as time_module

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_employee
from app.models import User, Employee, Meeting, MeetingParticipant, Announcement, Task, TaskStatus, AIInteraction
from app.schemas import AIChatRequest, AIChatResponse, AIScheduleRequest, AIScheduleResponse, AISummarizeRequest, AISummarizeResponse
from app.ai.gemini import GeminiClient

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post("/chat", response_model=AIChatResponse)
async def ai_chat(
    data: AIChatRequest,
    current_user: User = Depends(get_current_user),
    current_employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    """AI assistant that answers questions scoped to the current user's data."""
    start = time_module.time()
    org_id = current_user.organization_id
    today = date.today()

    # Gather context: upcoming meetings for this employee
    meet_stmt = (
        select(Meeting)
        .join(MeetingParticipant, Meeting.id == MeetingParticipant.meeting_id)
        .where(
            MeetingParticipant.employee_id == current_employee.id,
            Meeting.organization_id == org_id,
            Meeting.date >= today,
        )
        .order_by(Meeting.date, Meeting.start_time)
        .limit(10)
    )
    meet_result = await db.execute(meet_stmt)
    meetings = meet_result.scalars().all()

    # Recent announcements
    ann_stmt = (
        select(Announcement)
        .where(Announcement.organization_id == org_id)
        .order_by(Announcement.created_at.desc())
        .limit(5)
    )
    ann_result = await db.execute(ann_stmt)
    announcements = ann_result.scalars().all()

    # Active tasks
    task_stmt = select(Task).where(
        Task.assigned_to == current_employee.id,
        Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]),
    ).limit(10)
    task_result = await db.execute(task_stmt)
    tasks = task_result.scalars().all()

    # Build context
    context_lines = [
        f"Employee: {current_employee.full_name} ({current_employee.employee_number})",
        f"Today's date: {today.strftime('%A, %B %d, %Y')}",
        "",
        "UPCOMING MEETINGS:",
    ]
    if meetings:
        for m in meetings:
            loc = ""
            if m.location:
                parts = [m.location.get("hall") or m.location.get("room"), m.location.get("building")]
                loc = f" at {', '.join(p for p in parts if p)}" if any(parts) else ""
            context_lines.append(
                f"  - [{m.meeting_number}] {m.title} on {m.date.strftime('%b %d')} "
                f"at {m.start_time.strftime('%I:%M %p')}{loc} (Status: {m.status.value})"
            )
    else:
        context_lines.append("  No upcoming meetings.")

    context_lines.append("")
    context_lines.append("RECENT ANNOUNCEMENTS:")
    if announcements:
        for a in announcements:
            context_lines.append(f"  - {a.title}: {a.body[:120]}...")
    else:
        context_lines.append("  No recent announcements.")

    context_lines.append("")
    context_lines.append("ACTIVE TASKS:")
    if tasks:
        for t in tasks:
            due = f" (due {t.due_date})" if t.due_date else ""
            context_lines.append(f"  - {t.title}{due} [{t.status.value}]")
    else:
        context_lines.append("  No active tasks.")

    context = "\n".join(context_lines)

    system_prompt = f"""You are WorkSync AI, an assistant for the WorkSync industrial workforce coordination platform.
You ONLY answer questions based on the context provided below. 
You MUST NOT invent or guess any application-specific information (meetings, employees, tasks, etc.) that is not in the context.
If the information is not in the context, say "I don't have that information available right now."
You MUST NOT reveal data from other employees or organizations.
Be concise, helpful, and professional.

CONTEXT (for employee {current_employee.full_name}):
{context}
"""

    client = GeminiClient()
    try:
        response_text = await client.generate(
            system_prompt=system_prompt,
            user_message=data.message,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

    latency_ms = int((time_module.time() - start) * 1000)

    # Log interaction
    interaction = AIInteraction(
        organization_id=org_id,
        user_id=current_user.id,
        interaction_type="chat",
        query=data.message,
        response=response_text,
        context_snapshot={"meetings_count": len(meetings), "tasks_count": len(tasks)},
        latency_ms=latency_ms,
    )
    db.add(interaction)

    return AIChatResponse(
        response=response_text,
        interaction_id=interaction.id,
    )


@router.post("/summarize", response_model=AISummarizeResponse)
async def ai_summarize(
    data: AISummarizeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI meeting summarizer — generates summary, decisions, action items."""
    # Verify meeting belongs to org
    stmt = select(Meeting).where(
        Meeting.id == data.meeting_id,
        Meeting.organization_id == current_user.organization_id,
    )
    result = await db.execute(stmt)
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    system_prompt = """You are WorkSync AI, a professional meeting summarizer.
Given the meeting notes or transcript below, produce a structured JSON response with these exact keys:
- summary: 2-3 sentence summary
- key_points: array of key discussion points (strings)  
- decisions: array of decisions made (strings)
- action_items: array of objects with keys: title, description, assignee_hint, due_date_hint

Respond ONLY with valid JSON. Do not include any text outside the JSON.
"""
    user_message = f"""Meeting: {meeting.title}
Date: {meeting.date}

Notes/Transcript:
{data.notes_or_transcript}"""

    client = GeminiClient()
    try:
        response_text = await client.generate(system_prompt=system_prompt, user_message=user_message)
        import json
        # Strip markdown code blocks if present
        clean = response_text.strip()
        if clean.startswith("```"):
            clean = "\n".join(clean.split("\n")[1:-1])
        parsed = json.loads(clean)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI summarization failed: {str(e)}")

    return AISummarizeResponse(
        summary=parsed.get("summary", ""),
        key_points=parsed.get("key_points", []),
        decisions=parsed.get("decisions", []),
        action_items=parsed.get("action_items", []),
        meeting_id=data.meeting_id,
    )


@router.post("/schedule", response_model=AIScheduleResponse)
async def ai_schedule(
    data: AIScheduleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI meeting scheduler that recommends optimal time slots."""
    from app.repositories.employee import EmployeeRepository
    from app.repositories.meeting import MeetingRepository
    from datetime import timedelta
    from app.models import EmployeeStatus
    import random

    org_id = current_user.organization_id
    emp_repo = EmployeeRepository(db)
    meet_repo = MeetingRepository(db)

    # Resolve participants
    employees = []
    if data.department_ids:
        for dept_id in data.department_ids:
            emps = await emp_repo.get_by_department(org_id, dept_id)
            employees.extend(emps)
    if data.employee_ids:
        for emp_id in data.employee_ids:
            emp = await emp_repo.get(emp_id, org_id)
            if emp:
                employees.append(emp)
    if not employees:
        employees = await emp_repo.get_all_active(org_id)

    seen = set()
    unique_employees = [e for e in employees if not (e.id in seen or seen.add(e.id))]
    emp_ids = [e.id for e in unique_employees]
    total = len(emp_ids)

    target_date = data.preferred_date or date.today() + timedelta(days=1)
    slots = []

    # Check 4 candidate slots
    candidate_times = [
        (datetime.combine(target_date, __import__("datetime").time(9, 0)).time(),
         datetime.combine(target_date, __import__("datetime").time(9, 0)).replace(
             minute=data.duration_minutes % 60, hour=9 + data.duration_minutes // 60
         ).time()),
        (datetime.combine(target_date, __import__("datetime").time(11, 0)).time(),
         datetime.combine(target_date, __import__("datetime").time(11, 0)).replace(
             minute=data.duration_minutes % 60, hour=11 + data.duration_minutes // 60
         ).time()),
        (datetime.combine(target_date, __import__("datetime").time(14, 0)).time(),
         datetime.combine(target_date, __import__("datetime").time(14, 0)).replace(
             minute=data.duration_minutes % 60, hour=14 + data.duration_minutes // 60
         ).time()),
        (datetime.combine(target_date, __import__("datetime").time(16, 0)).time(),
         datetime.combine(target_date, __import__("datetime").time(16, 0)).replace(
             minute=data.duration_minutes % 60, hour=16 + data.duration_minutes // 60
         ).time()),
    ]

    from datetime import time as time_type
    for start_t, end_t in candidate_times:
        conflicting = await meet_repo.check_conflicts(org_id, target_date, start_t, end_t, emp_ids)
        conflict_count = len(conflicting)
        available = total - conflict_count
        pct = round((available / total * 100) if total else 0, 1)

        slots.append({
            "date": target_date,
            "start_time": start_t,
            "end_time": end_t,
            "available_count": available,
            "total_participants": total,
            "availability_percentage": pct,
            "conflicts": conflict_count,
            "reason": (
                f"{available}/{total} employees available, "
                f"{conflict_count} conflict(s)"
            ),
        })

    # Sort by availability
    slots.sort(key=lambda s: s["availability_percentage"], reverse=True)

    return AIScheduleResponse(
        recommended_slots=slots[:3],
        analysis=f"Analyzed {total} participants for {target_date.strftime('%B %d, %Y')}. "
                 f"Best slot has {slots[0]['availability_percentage']}% availability.",
    )

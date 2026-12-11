"""Department and Shift endpoints."""
from uuid import UUID
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.api.deps import get_current_user, require_hr_or_above
from app.models import User, Department, Shift, Employee
from app.schemas import (
    DepartmentCreate, DepartmentUpdate, DepartmentResponse,
    ShiftCreate, ShiftUpdate, ShiftResponse, MessageResponse,
)

dept_router = APIRouter(prefix="/departments", tags=["Departments"])
shift_router = APIRouter(prefix="/shifts", tags=["Shifts"])


# ─── Departments ────────────────────────────────────────────────────────────

@dept_router.get("", response_model=list)
async def list_departments(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Department).where(
        Department.organization_id == current_user.organization_id
    ).order_by(Department.name)
    result = await db.execute(stmt)
    departments = result.scalars().all()

    items = []
    for dept in departments:
        count_result = await db.execute(
            select(func.count()).select_from(Employee)
            .where(Employee.department_id == dept.id, Employee.organization_id == current_user.organization_id)
        )
        count = count_result.scalar_one()
        items.append({
            "id": dept.id,
            "organization_id": dept.organization_id,
            "name": dept.name,
            "description": dept.description,
            "department_code": dept.department_code,
            "manager_id": dept.manager_id,
            "is_active": dept.is_active,
            "employee_count": count,
            "created_at": dept.created_at,
        })
    return items


@dept_router.post("", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(
    data: DepartmentCreate,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    dept = Department(
        organization_id=current_user.organization_id,
        name=data.name,
        description=data.description,
        department_code=data.department_code,
        manager_id=data.manager_id,
    )
    db.add(dept)
    await db.flush()
    await db.refresh(dept)
    return DepartmentResponse(
        id=dept.id, organization_id=dept.organization_id, name=dept.name,
        description=dept.description, department_code=dept.department_code,
        manager_id=dept.manager_id, is_active=dept.is_active,
        employee_count=0, created_at=dept.created_at,
    )


@dept_router.get("/{dept_id}", response_model=DepartmentResponse)
async def get_department(
    dept_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Department).where(
        Department.id == dept_id, Department.organization_id == current_user.organization_id
    )
    result = await db.execute(stmt)
    dept = result.scalar_one_or_none()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    count_result = await db.execute(
        select(func.count()).select_from(Employee).where(Employee.department_id == dept_id)
    )
    return DepartmentResponse(
        id=dept.id, organization_id=dept.organization_id, name=dept.name,
        description=dept.description, department_code=dept.department_code,
        manager_id=dept.manager_id, is_active=dept.is_active,
        employee_count=count_result.scalar_one(), created_at=dept.created_at,
    )


@dept_router.put("/{dept_id}", response_model=DepartmentResponse)
async def update_department(
    dept_id: UUID,
    data: DepartmentUpdate,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Department).where(
        Department.id == dept_id, Department.organization_id == current_user.organization_id
    )
    result = await db.execute(stmt)
    dept = result.scalar_one_or_none()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(dept, field, value)
    await db.flush()
    return DepartmentResponse(
        id=dept.id, organization_id=dept.organization_id, name=dept.name,
        description=dept.description, department_code=dept.department_code,
        manager_id=dept.manager_id, is_active=dept.is_active,
        employee_count=0, created_at=dept.created_at,
    )


@dept_router.delete("/{dept_id}", response_model=MessageResponse)
async def delete_department(
    dept_id: UUID,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Department).where(
        Department.id == dept_id, Department.organization_id == current_user.organization_id
    )
    result = await db.execute(stmt)
    dept = result.scalar_one_or_none()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    await db.delete(dept)
    return MessageResponse(message="Department deleted")


# ─── Shifts ─────────────────────────────────────────────────────────────────

@shift_router.get("", response_model=list)
async def list_shifts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Shift).where(
        Shift.organization_id == current_user.organization_id
    ).order_by(Shift.name)
    result = await db.execute(stmt)
    shifts = result.scalars().all()
    items = []
    for s in shifts:
        count_result = await db.execute(
            select(func.count()).select_from(Employee)
            .where(Employee.shift_id == s.id, Employee.organization_id == current_user.organization_id)
        )
        items.append({
            "id": s.id, "organization_id": s.organization_id, "name": s.name,
            "description": s.description, "start_time": s.start_time, "end_time": s.end_time,
            "working_days": s.working_days, "supervisor_id": s.supervisor_id,
            "is_overnight": s.is_overnight, "is_active": s.is_active,
            "employee_count": count_result.scalar_one(), "created_at": s.created_at,
        })
    return items


@shift_router.post("", response_model=ShiftResponse, status_code=status.HTTP_201_CREATED)
async def create_shift(
    data: ShiftCreate,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    shift = Shift(
        organization_id=current_user.organization_id,
        name=data.name, description=data.description,
        start_time=data.start_time, end_time=data.end_time,
        working_days=data.working_days, supervisor_id=data.supervisor_id,
        is_overnight=data.is_overnight,
    )
    db.add(shift)
    await db.flush()
    await db.refresh(shift)
    return ShiftResponse(
        id=shift.id, organization_id=shift.organization_id, name=shift.name,
        description=shift.description, start_time=shift.start_time, end_time=shift.end_time,
        working_days=shift.working_days, supervisor_id=shift.supervisor_id,
        is_overnight=shift.is_overnight, is_active=shift.is_active,
        employee_count=0, created_at=shift.created_at,
    )


@shift_router.get("/{shift_id}", response_model=ShiftResponse)
async def get_shift(
    shift_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Shift).where(
        Shift.id == shift_id, Shift.organization_id == current_user.organization_id
    )
    result = await db.execute(stmt)
    shift = result.scalar_one_or_none()
    if not shift:
        raise HTTPException(status_code=404, detail="Shift not found")
    return ShiftResponse(
        id=shift.id, organization_id=shift.organization_id, name=shift.name,
        description=shift.description, start_time=shift.start_time, end_time=shift.end_time,
        working_days=shift.working_days, supervisor_id=shift.supervisor_id,
        is_overnight=shift.is_overnight, is_active=shift.is_active,
        employee_count=0, created_at=shift.created_at,
    )


@shift_router.put("/{shift_id}", response_model=ShiftResponse)
async def update_shift(
    shift_id: UUID,
    data: ShiftUpdate,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Shift).where(
        Shift.id == shift_id, Shift.organization_id == current_user.organization_id
    )
    result = await db.execute(stmt)
    shift = result.scalar_one_or_none()
    if not shift:
        raise HTTPException(status_code=404, detail="Shift not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(shift, field, value)
    await db.flush()
    return ShiftResponse(
        id=shift.id, organization_id=shift.organization_id, name=shift.name,
        description=shift.description, start_time=shift.start_time, end_time=shift.end_time,
        working_days=shift.working_days, supervisor_id=shift.supervisor_id,
        is_overnight=shift.is_overnight, is_active=shift.is_active,
        employee_count=0, created_at=shift.created_at,
    )


@shift_router.delete("/{shift_id}", response_model=MessageResponse)
async def delete_shift(
    shift_id: UUID,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Shift).where(
        Shift.id == shift_id, Shift.organization_id == current_user.organization_id
    )
    result = await db.execute(stmt)
    shift = result.scalar_one_or_none()
    if not shift:
        raise HTTPException(status_code=404, detail="Shift not found")
    await db.delete(shift)
    return MessageResponse(message="Shift deleted")

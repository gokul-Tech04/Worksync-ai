"""Employee API endpoints."""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import (
    get_current_user, require_supervisor_or_above, require_hr_or_above, verify_org_access
)
from app.models import User, UserRole
from app.repositories.employee import EmployeeRepository
from app.services.employee import EmployeeService
from app.schemas import (
    EmployeeCreate, EmployeeUpdate, EmployeeResponse, EmployeeSearchFilters,
    MessageResponse, PaginatedResponse,
)

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.get("", response_model=PaginatedResponse)
async def list_employees(
    q: Optional[str] = Query(None),
    department_id: Optional[UUID] = Query(None),
    shift_id: Optional[UUID] = Query(None),
    status: Optional[str] = Query(None),
    designation: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models import EmployeeStatus
    status_enum = EmployeeStatus(status) if status else None
    repo = EmployeeRepository(db)
    skip = (page - 1) * page_size
    employees, total = await repo.search(
        org_id=current_user.organization_id,
        q=q,
        department_id=department_id,
        shift_id=shift_id,
        status=status_enum,
        designation=designation,
        skip=skip,
        limit=page_size,
    )
    svc = EmployeeService(db)
    items = []
    for emp in employees:
        items.append(await svc.build_response(emp))

    import math
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=math.ceil(total / page_size) if total else 1,
    )


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
async def create_employee(
    data: EmployeeCreate,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    svc = EmployeeService(db)
    try:
        employee = await svc.create(
            org_id=current_user.organization_id,
            data=data,
            created_by=current_user.id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    result = await svc.build_response(employee)
    return result


@router.get("/{employee_id}", response_model=EmployeeResponse)
async def get_employee(
    employee_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    repo = EmployeeRepository(db)
    employee = await repo.get_with_relations(employee_id, current_user.organization_id)
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    # Employees can only see their own profile (unless supervisor+)
    if current_user.role == UserRole.EMPLOYEE:
        my_emp_result = await db.execute(
            __import__("sqlalchemy", fromlist=["select"]).select(
                __import__("app.models", fromlist=["Employee"]).Employee
            ).where(
                __import__("app.models", fromlist=["Employee"]).Employee.user_id == current_user.id
            )
        )
        my_emp = my_emp_result.scalar_one_or_none()
        if not my_emp or my_emp.id != employee_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    svc = EmployeeService(db)
    return await svc.build_response(employee)


@router.put("/{employee_id}", response_model=EmployeeResponse)
async def update_employee(
    employee_id: UUID,
    data: EmployeeUpdate,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    repo = EmployeeRepository(db)
    employee = await repo.get_with_relations(employee_id, current_user.organization_id)
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    svc = EmployeeService(db)
    employee = await svc.update(employee, data)
    return await svc.build_response(employee)


@router.delete("/{employee_id}", response_model=MessageResponse)
async def delete_employee(
    employee_id: UUID,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    repo = EmployeeRepository(db)
    employee = await repo.get(employee_id, current_user.organization_id)
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    await repo.delete(employee)
    return MessageResponse(message="Employee deleted successfully")


@router.post("/{employee_id}/regenerate-qr", response_model=EmployeeResponse)
async def regenerate_qr(
    employee_id: UUID,
    current_user: User = Depends(require_hr_or_above),
    db: AsyncSession = Depends(get_db),
):
    repo = EmployeeRepository(db)
    employee = await repo.get_with_relations(employee_id, current_user.organization_id)
    if not employee:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

    svc = EmployeeService(db)
    employee = await svc.regenerate_qr(employee)
    return await svc.build_response(employee)

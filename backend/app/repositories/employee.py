"""Employee repository with org-scoped queries."""
from typing import Optional, List, Tuple
from uuid import UUID
from sqlalchemy import select, func, or_, and_, update as sql_update
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Employee, EmployeeSequence, EmployeeStatus, User, Department, Shift
from app.repositories.base import BaseRepository


class EmployeeRepository(BaseRepository[Employee]):
    def __init__(self, db: AsyncSession):
        super().__init__(Employee, db)

    async def get_with_relations(self, id: UUID, org_id: UUID) -> Optional[Employee]:
        stmt = (
            select(Employee)
            .where(Employee.id == id, Employee.organization_id == org_id)
            .options(
                selectinload(Employee.department),
                selectinload(Employee.shift),
                selectinload(Employee.user),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def search(
        self,
        org_id: UUID,
        q: Optional[str] = None,
        department_id: Optional[UUID] = None,
        shift_id: Optional[UUID] = None,
        status: Optional[EmployeeStatus] = None,
        designation: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[Employee], int]:
        base_where = [Employee.organization_id == org_id]

        if q:
            search_term = f"%{q}%"
            base_where.append(
                or_(
                    Employee.first_name.ilike(search_term),
                    Employee.last_name.ilike(search_term),
                    Employee.employee_number.ilike(search_term),
                    Employee.email.ilike(search_term),
                )
            )
        if department_id:
            base_where.append(Employee.department_id == department_id)
        if shift_id:
            base_where.append(Employee.shift_id == shift_id)
        if status:
            base_where.append(Employee.status == status)
        if designation:
            base_where.append(Employee.designation.ilike(f"%{designation}%"))

        count_stmt = select(func.count()).select_from(Employee).where(and_(*base_where))
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = (
            select(Employee)
            .where(and_(*base_where))
            .options(
                selectinload(Employee.department),
                selectinload(Employee.shift),
            )
            .order_by(Employee.employee_number)
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def get_by_employee_number(self, org_id: UUID, employee_number: str) -> Optional[Employee]:
        stmt = select(Employee).where(
            Employee.organization_id == org_id,
            Employee.employee_number == employee_number,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_qr_token(self, qr_token: str) -> Optional[Employee]:
        stmt = select(Employee).where(Employee.qr_code_token == qr_token)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_department(self, org_id: UUID, department_id: UUID) -> List[Employee]:
        stmt = select(Employee).where(
            Employee.organization_id == org_id,
            Employee.department_id == department_id,
            Employee.status == EmployeeStatus.ACTIVE,
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_shift(self, org_id: UUID, shift_id: UUID) -> List[Employee]:
        stmt = select(Employee).where(
            Employee.organization_id == org_id,
            Employee.shift_id == shift_id,
            Employee.status == EmployeeStatus.ACTIVE,
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_department_and_shift(
        self, org_id: UUID, department_id: UUID, shift_id: UUID
    ) -> List[Employee]:
        stmt = select(Employee).where(
            Employee.organization_id == org_id,
            Employee.department_id == department_id,
            Employee.shift_id == shift_id,
            Employee.status == EmployeeStatus.ACTIVE,
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_all_active(self, org_id: UUID) -> List[Employee]:
        stmt = select(Employee).where(
            Employee.organization_id == org_id,
            Employee.status == EmployeeStatus.ACTIVE,
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def next_employee_number(self, org_id: UUID) -> str:
        """Atomically increment and return next employee number."""
        stmt = (
            sql_update(EmployeeSequence)
            .where(EmployeeSequence.organization_id == org_id)
            .values(last_number=EmployeeSequence.last_number + 1)
            .returning(EmployeeSequence.last_number)
        )
        result = await self.db.execute(stmt)
        row = result.fetchone()
        if row is None:
            # First employee — create sequence row
            seq = EmployeeSequence(organization_id=org_id, last_number=1)
            self.db.add(seq)
            await self.db.flush()
            return "EMP-000001"
        return f"EMP-{row[0]:06d}"

    async def get_by_user_id(self, user_id: UUID) -> Optional[Employee]:
        stmt = select(Employee).where(Employee.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

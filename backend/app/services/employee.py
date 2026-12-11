"""Employee service: CRUD, QR generation, employee ID."""
import io
import secrets
import base64
from typing import Optional, Tuple, List
from uuid import UUID

import qrcode
from qrcode.image.pil import PilImage
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Employee, User, UserRole, EmployeeStatus
from app.repositories.employee import EmployeeRepository
from app.schemas import EmployeeCreate, EmployeeUpdate, EmployeeResponse
from app.core.security import hash_password


def _generate_qr_code(data: str) -> str:
    """Generate QR code and return as base64 PNG data URI."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    b64 = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/png;base64,{b64}"


class EmployeeService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = EmployeeRepository(db)

    async def create(self, org_id: UUID, data: EmployeeCreate, created_by: UUID) -> Employee:
        # Generate unique employee number
        employee_number = await self.repo.next_employee_number(org_id)

        # Generate QR token
        qr_token = secrets.token_urlsafe(24)
        qr_data = f"WORKSYNC:EMP:{qr_token}"
        qr_code_image = _generate_qr_code(qr_data)

        # Create user account if requested
        user_id = None
        if data.create_user_account and data.email:
            from sqlalchemy import select
            existing = await self.db.execute(
                select(User).where(User.email == data.email)
            )
            if not existing.scalar_one_or_none():
                password = data.initial_password or secrets.token_urlsafe(12)
                user = User(
                    organization_id=org_id,
                    email=data.email,
                    hashed_password=hash_password(password),
                    role=UserRole.EMPLOYEE,
                    is_active=True,
                    is_verified=True,
                )
                self.db.add(user)
                await self.db.flush()
                user_id = user.id

        employee = Employee(
            organization_id=org_id,
            user_id=user_id,
            employee_number=employee_number,
            first_name=data.first_name,
            last_name=data.last_name,
            email=data.email,
            phone=data.phone,
            department_id=data.department_id,
            shift_id=data.shift_id,
            designation=data.designation,
            supervisor_id=data.supervisor_id,
            branch_location=data.branch_location,
            joining_date=data.joining_date,
            status=data.status,
            qr_code_data=qr_code_image,
            qr_code_token=qr_token,
            emergency_contact_name=data.emergency_contact_name,
            emergency_contact_phone=data.emergency_contact_phone,
            notes=data.notes,
        )
        return await self.repo.create(employee)

    async def update(self, employee: Employee, data: EmployeeUpdate) -> Employee:
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(employee, field, value)
        await self.db.flush()
        await self.db.refresh(employee)
        return employee

    async def regenerate_qr(self, employee: Employee) -> Employee:
        qr_token = secrets.token_urlsafe(24)
        qr_data = f"WORKSYNC:EMP:{qr_token}"
        employee.qr_code_token = qr_token
        employee.qr_code_data = _generate_qr_code(qr_data)
        await self.db.flush()
        return employee

    async def build_response(self, emp: Employee) -> dict:
        """Build EmployeeResponse dict with eager-loaded relations."""
        return {
            "id": emp.id,
            "organization_id": emp.organization_id,
            "user_id": emp.user_id,
            "employee_number": emp.employee_number,
            "first_name": emp.first_name,
            "last_name": emp.last_name,
            "email": emp.email,
            "phone": emp.phone,
            "department_id": emp.department_id,
            "department_name": emp.department.name if emp.department else None,
            "shift_id": emp.shift_id,
            "shift_name": emp.shift.name if emp.shift else None,
            "designation": emp.designation,
            "supervisor_id": emp.supervisor_id,
            "branch_location": emp.branch_location,
            "joining_date": emp.joining_date,
            "status": emp.status,
            "photo_url": emp.photo_url,
            "qr_code_data": emp.qr_code_data,
            "emergency_contact_name": emp.emergency_contact_name,
            "emergency_contact_phone": emp.emergency_contact_phone,
            "created_at": emp.created_at,
        }

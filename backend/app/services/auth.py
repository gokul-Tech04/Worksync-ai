"""Auth service: register, login, token management, audit logging."""
from datetime import datetime, timezone
from typing import Optional, Tuple
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.core.config import settings
from app.models import User, Organization, Employee, EmployeeSequence, MeetingSequence, Subscription, UserRole, AuditLog
from app.schemas import RegisterOrganizationRequest, LoginRequest, TokenResponse, UserProfileResponse
from app.utils.slug import generate_slug
import secrets


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register_organization(self, data: RegisterOrganizationRequest) -> Tuple[Organization, User]:
        """Create a new organization with its admin user."""
        # Check email uniqueness
        existing = await self.db.execute(
            select(User).where(User.email == data.admin_email)
        )
        if existing.scalar_one_or_none():
            raise ValueError("Email already registered")

        # Generate slug
        slug = data.org_slug or generate_slug(data.org_name)
        existing_slug = await self.db.execute(
            select(Organization).where(Organization.slug == slug)
        )
        if existing_slug.scalar_one_or_none():
            slug = f"{slug}-{secrets.token_hex(3)}"

        # Create organization
        org = Organization(
            name=data.org_name,
            slug=slug,
            industry=data.industry,
        )
        self.db.add(org)
        await self.db.flush()

        # Create subscription (free by default)
        sub = Subscription(organization_id=org.id)
        self.db.add(sub)

        # Create sequence rows
        emp_seq = EmployeeSequence(organization_id=org.id, last_number=0)
        mtg_seq = MeetingSequence(organization_id=org.id, last_number=0)
        self.db.add(emp_seq)
        self.db.add(mtg_seq)

        # Create admin user
        user = User(
            organization_id=org.id,
            email=data.admin_email,
            hashed_password=hash_password(data.admin_password),
            role=UserRole.COMPANY_ADMIN,
            is_active=True,
            is_verified=True,
        )
        self.db.add(user)
        await self.db.flush()

        # Create employee record for admin
        emp = Employee(
            organization_id=org.id,
            user_id=user.id,
            employee_number="EMP-000001",
            first_name=data.admin_first_name,
            last_name=data.admin_last_name,
            email=data.admin_email,
        )
        self.db.add(emp)
        # Update sequence
        emp_seq.last_number = 1
        await self.db.flush()

        # Audit log
        await self._audit(user.id, org.id, "REGISTER_ORG", "organization", str(org.id))

        return org, user

    async def login(self, data: LoginRequest, ip_address: Optional[str] = None) -> TokenResponse:
        # Find user
        result = await self.db.execute(select(User).where(User.email == data.email))
        user = result.scalar_one_or_none()

        if not user or not verify_password(data.password, user.hashed_password):
            await self._audit(None, None, "LOGIN_FAILED", "user", data.email, result="failure", ip=ip_address)
            raise ValueError("Invalid email or password")

        if not user.is_active:
            raise ValueError("Account is deactivated. Please contact your administrator.")

        # Generate tokens
        token_data = {
            "sub": str(user.id),
            "org_id": str(user.organization_id) if user.organization_id else None,
            "role": user.role.value,
        }
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)

        # Store hashed refresh token
        user.refresh_token_hash = hash_password(refresh_token)
        user.last_login = datetime.now(timezone.utc)
        await self.db.flush()

        await self._audit(user.id, user.organization_id, "LOGIN", "user", str(user.id), ip=ip_address)

        # Load employee profile for response
        from app.repositories.employee import EmployeeRepository
        emp_repo = EmployeeRepository(self.db)
        employee = None
        if user.organization_id:
            employee = await emp_repo.get_by_user_id(user.id)

        user_profile = UserProfileResponse(
            id=user.id,
            email=user.email,
            role=user.role,
            organization_id=user.organization_id,
            is_active=user.is_active,
            employee=None,
        )

        return TokenResponse(
            access_token=access_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=user_profile,
        ), refresh_token

    async def refresh_access_token(self, refresh_token: str) -> str:
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise ValueError("Invalid refresh token")

        user_id = payload.get("sub")
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user or not user.refresh_token_hash:
            raise ValueError("Session not found")

        if not verify_password(refresh_token, user.refresh_token_hash):
            raise ValueError("Refresh token mismatch")

        token_data = {
            "sub": str(user.id),
            "org_id": str(user.organization_id) if user.organization_id else None,
            "role": user.role.value,
        }
        return create_access_token(token_data)

    async def logout(self, user_id: UUID) -> None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.refresh_token_hash = None
            await self.db.flush()
            await self._audit(user_id, user.organization_id, "LOGOUT", "user", str(user_id))

    async def get_current_user(self, user_id: UUID) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def _audit(
        self,
        user_id, org_id, action, resource, resource_id,
        result: str = "success", ip: Optional[str] = None,
    ):
        log = AuditLog(
            user_id=user_id,
            organization_id=org_id,
            action=action,
            resource=resource,
            resource_id=resource_id,
            result=result,
            ip_address=ip,
        )
        self.db.add(log)
        await self.db.flush()

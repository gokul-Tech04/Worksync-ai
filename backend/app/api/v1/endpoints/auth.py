"""Auth endpoints: register, login, refresh, logout, me."""
from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import get_current_user
from app.services.auth import AuthService
from app.schemas import (
    RegisterOrganizationRequest, LoginRequest, TokenResponse, RefreshRequest,
    MessageResponse, ChangePasswordRequest, UserProfileResponse,
)
from app.models import User

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_organization(
    data: RegisterOrganizationRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Register a new organization with an admin user."""
    service = AuthService(db)
    try:
        org, user = await service.register_organization(data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    # Auto-login after registration
    from app.schemas import LoginRequest
    login_data = LoginRequest(email=data.admin_email, password=data.admin_password)
    try:
        token_response, refresh_token = await service.login(
            login_data, ip_address=request.client.host if request.client else None
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return token_response


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Login and receive JWT access + refresh tokens."""
    service = AuthService(db)
    try:
        token_response, refresh_token = await service.login(
            data, ip_address=request.client.host if request.client else None
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )

    # Set refresh token as httpOnly cookie
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=False,  # set True in production (HTTPS)
        samesite="lax",
        max_age=7 * 24 * 3600,
    )
    return token_response


@router.post("/refresh", response_model=dict)
async def refresh_token(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Refresh access token using the refresh token cookie."""
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        # Try body as fallback
        try:
            body = await request.json()
            refresh_token = body.get("refresh_token")
        except Exception:
            pass

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh token provided"
        )

    service = AuthService(db)
    try:
        access_token = await service.refresh_access_token(refresh_token)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))

    from app.core.config import settings
    return {"access_token": access_token, "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60}


@router.post("/logout", response_model=MessageResponse)
async def logout(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Logout and invalidate the refresh token."""
    service = AuthService(db)
    await service.logout(current_user.id)
    response.delete_cookie("refresh_token")
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserProfileResponse)
async def get_me(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Get the current authenticated user's profile."""
    from app.repositories.employee import EmployeeRepository
    from app.schemas import EmployeeBriefResponse
    emp_repo = EmployeeRepository(db)
    employee = None
    if current_user.organization_id:
        employee = await emp_repo.get_by_user_id(current_user.id)

    return UserProfileResponse(
        id=current_user.id,
        email=current_user.email,
        role=current_user.role,
        organization_id=current_user.organization_id,
        is_active=current_user.is_active,
        employee=EmployeeBriefResponse(
            id=employee.id,
            employee_number=employee.employee_number,
            first_name=employee.first_name,
            last_name=employee.last_name,
            designation=employee.designation,
            department_id=employee.department_id,
            status=employee.status,
        ) if employee else None,
    )

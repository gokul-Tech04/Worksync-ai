"""Main FastAPI application factory."""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, Base
from app.core.redis import get_redis, close_redis

# Import all models so Alembic picks them up
import app.models  # noqa

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.employees import router as employees_router
from app.api.v1.endpoints.meetings import router as meetings_router
from app.api.v1.endpoints.departments_shifts import dept_router, shift_router
from app.api.v1.endpoints.misc import (
    notifications_router, announcements_router, tasks_router, dashboard_router
)
from app.api.v1.endpoints.ai import router as ai_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await get_redis()
    yield
    # Shutdown
    await close_redis()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered Industrial Workforce Coordination and Meeting Management Platform",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global error handlers
@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Validation error", "errors": exc.errors()},
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred"},
    )


# Register routers
PREFIX = "/api/v1"
app.include_router(auth_router, prefix=PREFIX)
app.include_router(employees_router, prefix=PREFIX)
app.include_router(meetings_router, prefix=PREFIX)
app.include_router(dept_router, prefix=PREFIX)
app.include_router(shift_router, prefix=PREFIX)
app.include_router(notifications_router, prefix=PREFIX)
app.include_router(announcements_router, prefix=PREFIX)
app.include_router(tasks_router, prefix=PREFIX)
app.include_router(dashboard_router, prefix=PREFIX)
app.include_router(ai_router, prefix=PREFIX)


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION, "env": settings.APP_ENV}

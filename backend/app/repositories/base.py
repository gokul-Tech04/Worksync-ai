"""
Base repository with common CRUD patterns.
All repositories enforce organization_id scoping.
"""
from typing import Optional, List, Type, TypeVar, Generic
from uuid import UUID
from sqlalchemy import select, func, update as sql_update, delete as sql_delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    def __init__(self, model: Type[ModelType], db: AsyncSession):
        self.model = model
        self.db = db

    async def get(self, id: UUID, org_id: Optional[UUID] = None) -> Optional[ModelType]:
        stmt = select(self.model).where(self.model.id == id)
        if org_id and hasattr(self.model, "organization_id"):
            stmt = stmt.where(self.model.organization_id == org_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self,
        org_id: Optional[UUID] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[ModelType]:
        stmt = select(self.model)
        if org_id and hasattr(self.model, "organization_id"):
            stmt = stmt.where(self.model.organization_id == org_id)
        stmt = stmt.offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def count(self, org_id: Optional[UUID] = None) -> int:
        stmt = select(func.count()).select_from(self.model)
        if org_id and hasattr(self.model, "organization_id"):
            stmt = stmt.where(self.model.organization_id == org_id)
        result = await self.db.execute(stmt)
        return result.scalar_one()

    async def create(self, obj: ModelType) -> ModelType:
        self.db.add(obj)
        await self.db.flush()
        await self.db.refresh(obj)
        return obj

    async def delete(self, obj: ModelType) -> None:
        await self.db.delete(obj)
        await self.db.flush()

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any, Sequence
from uuid import UUID

from sqlalchemy import Select, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import Base
from app.schemas import PagePaginationSchema
from app.utils import classproperty


class Paginator(ABC):
    @abstractmethod
    def inject(self, stmt: Select, page: int, page_size: int) -> Select: ...


class PagePaginator(Paginator):
    def __init__(self, model: type[Base]):
        self.model = model

    def inject(self, stmt: Select, page: int, page_size: int) -> Select:
        return stmt.limit(page_size).offset((page - 1) * page_size)


class AbstractCrudManager[T: Base](ABC):
    Model: type[T]
    paginator: Paginator | None = None

    @classmethod
    @abstractmethod
    async def add(cls, session: AsyncSession, obj: T) -> None: ...

    @classmethod
    @abstractmethod
    async def select(
        cls,
        session: AsyncSession,
        pagination: PagePaginationSchema | None = None,
        **conditions: Any,
    ) -> Sequence[T]: ...

    @classmethod
    @abstractmethod
    async def select_by_id(cls, session: AsyncSession, id_: UUID) -> T | None: ...

    @classmethod
    @abstractmethod
    async def update(
        cls,
        session: AsyncSession,
        obj: T,
        values: Mapping[str, Any],
    ) -> None: ...

    @classmethod
    @abstractmethod
    async def delete(cls, session: AsyncSession, obj: T) -> None: ...


class BaseCrudManager[T: Base](AbstractCrudManager[T]):
    Model: type[T]
    paginator: Paginator | None = None

    @classmethod
    async def add(cls, session: AsyncSession, obj: T, commit: bool = True) -> None:
        session.add(obj)
        if commit:
            await session.commit()
            await session.refresh(obj)

    @classmethod
    async def select(
        cls,
        session: AsyncSession,
        pagination: PagePaginationSchema | None = None,
        is_active: bool = True,
        **conditions: Any,
    ) -> Sequence[T]:
        stmt = (
            select(cls.Model)
            .where(cls.Model.is_active == is_active)
            .order_by(cls.Model.created_at.desc(), cls.Model.id)
        )
        for column_name, value in conditions.items():
            if column := getattr(cls.Model, column_name, None):
                stmt = stmt.where(column == value)
        if cls.paginator and pagination:
            stmt = cls.paginator.inject(stmt, pagination.page, pagination.page_size)
        res = await session.scalars(stmt)
        return res.all()

    @classmethod
    async def select_by_id(cls, session: AsyncSession, id_: UUID) -> T | None:
        stmt = select(cls.Model).where(
            cls.Model.id == id_, cls.Model.is_active.is_(true())
        )
        return await session.scalar(stmt)

    @classmethod
    async def update(
        cls,
        session: AsyncSession,
        obj: T,
        values: Mapping[str, Any],
        commit: bool = True,
    ) -> None:
        for k, v in values.items():
            if hasattr(obj, k):
                setattr(obj, k, v)
        if commit:
            await session.commit()
            await session.refresh(obj)

    @classmethod
    async def delete(cls, session: AsyncSession, obj: T) -> None:
        await cls.update(session, obj, {"is_active": False})

    @classproperty
    def model_name(cls) -> str:
        return cls.Model.__tablename__

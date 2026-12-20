from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.common import SearchQueryIsEmptyException
from app.models import Product
from app.schemas import PagePaginationSchema

from .crud import BaseCrudManager, PagePaginator

if TYPE_CHECKING:
    from app.crud import CategoryCrudManager


class ProductCrudManager(BaseCrudManager[Product]):
    Model = Product
    paginator = PagePaginator(Product)

    @classmethod
    async def select_all_active(
        cls, session: AsyncSession, pagination: PagePaginationSchema | None = None
    ) -> Sequence[Product]:
        return await cls.select(session, pagination)

    @classmethod
    async def select_products_by_category(
        cls,
        session: AsyncSession,
        category_slug: str,
        CategoryCM: type[CategoryCrudManager],
    ) -> Sequence[Product]:
        category_hierarchy_ids = await CategoryCM.get_hierarchy_ids(
            session, slug=category_slug
        )
        stmt = select(cls.Model).where(
            cls.Model.category_id.in_(category_hierarchy_ids)
        )
        result = await session.scalars(stmt)

        return result.all()

    @classmethod
    async def search(
        cls,
        session: AsyncSession,
        query: str,
        is_active: bool = True,
        pagination: PagePaginationSchema | None = None,
    ) -> Sequence[Product]:
        query = query.strip()
        if not query:
            raise SearchQueryIsEmptyException(status_code=400)

        ts_query = func.websearch_to_tsquery("english", query)
        rank_col = func.ts_rank_cd(cls.Model.tsv, ts_query).label("rank")

        stmt = (
            select(cls.Model, rank_col)
            .where(cls.Model.is_active == is_active, cls.Model.tsv.op("@@")(ts_query))
            .order_by(desc(rank_col), cls.Model.id)
        )
        if cls.paginator and pagination:
            stmt = cls.paginator.inject(stmt, pagination.page, pagination.page_size)

        result = await session.execute(stmt)
        rows = result.all()
        return [row[0] for row in rows]

import asyncio
import sys

from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent.absolute()))

from sqlalchemy import update

from app.database import get_db_session, Base
from app.models import Category, Product, Review, User


async def set_created_at(model: type[Base], datetime_utc: datetime):
    session_factory = get_db_session()
    session = await anext(session_factory)

    try:
        await session.execute(
            update(model)
            .where(model.created_at.is_(None))
            .values(created_at=datetime_utc)
        )
        await session.commit()
    except Exception:
        raise
    else:
        cur_task = asyncio.current_task()
        if cur_task:
            print(f"Task {cur_task.get_name()} done")
    finally:
        await session.close()
        await session_factory.aclose()


async def main():
    now = datetime.now(timezone.utc)
    tasks = [
        asyncio.create_task(set_created_at(model, now), name=model.__tablename__)
        for model in (Category, Product, Review, User)
    ]
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())

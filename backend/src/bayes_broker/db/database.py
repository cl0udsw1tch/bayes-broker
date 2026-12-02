from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from .unit_of_work import UnitOfWork


class Database:
    """Owns the connection pool and hands out units of work."""

    def __init__(self, url: str) -> None:
        self._engine = create_async_engine(url, pool_pre_ping=True)
        # Entities leave the unit of work and are serialized after commit, so they
        # must keep their loaded state rather than expire.
        self._sessions = async_sessionmaker(self._engine, expire_on_commit=False)

    @asynccontextmanager
    async def unit_of_work(self) -> AsyncIterator[UnitOfWork]:
        """One transaction: commits when the block exits cleanly, rolls back if it raises."""
        async with self._sessions() as session, session.begin():
            yield UnitOfWork(session)

    async def dispose(self) -> None:
        await self._engine.dispose()

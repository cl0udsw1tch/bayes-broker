from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import BacktestRun, BacktestRunId, BacktestRunResult


class BacktestRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, run: BacktestRun) -> BacktestRun:
        self._session.add(run)
        await self._session.flush()
        return run

    async def get(self, run_id: BacktestRunId) -> BacktestRun | None:
        return await self._session.get(BacktestRun, run_id)

    async def get_with_result(self, run_id: BacktestRunId) -> BacktestRun | None:
        statement = (
            select(BacktestRun)
            .where(BacktestRun.id == run_id)
            .options(selectinload(BacktestRun.result))
        )
        return await self._session.scalar(statement)

    async def recent(self, limit: int, offset: int) -> Sequence[BacktestRun]:
        statement = (
            select(BacktestRun).order_by(BacktestRun.created_at.desc()).limit(limit).offset(offset)
        )
        return (await self._session.scalars(statement)).all()

    async def add_result(self, result: BacktestRunResult) -> None:
        self._session.add(result)
        await self._session.flush()

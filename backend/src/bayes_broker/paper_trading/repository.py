from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import PaperTradingSession, PaperTradingSessionId


class PaperTradingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, trading_session: PaperTradingSession) -> PaperTradingSession:
        self._session.add(trading_session)
        await self._session.flush()
        return trading_session

    async def get(self, session_id: PaperTradingSessionId) -> PaperTradingSession | None:
        return await self._session.get(PaperTradingSession, session_id)

    async def get_for_update(self, session_id: PaperTradingSessionId) -> PaperTradingSession | None:
        """Row-locked read, so concurrent stop requests can't both act on one session."""
        return await self._session.get(PaperTradingSession, session_id, with_for_update=True)

    async def recent(self, limit: int, offset: int) -> Sequence[PaperTradingSession]:
        statement = (
            select(PaperTradingSession)
            .order_by(PaperTradingSession.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return (await self._session.scalars(statement)).all()

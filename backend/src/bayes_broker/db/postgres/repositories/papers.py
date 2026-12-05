from collections.abc import Sequence
from typing import override

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from bayes_broker.db.postgres.tables import papers
from bayes_broker.papers.errors import PaperAlreadyExistsError
from bayes_broker.papers.models import Paper, PaperId
from bayes_broker.papers.repository import PaperRepository


class PostgresPaperRepository(PaperRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @override
    async def all(self) -> Sequence[Paper]:
        statement = select(Paper).order_by(
            papers.c.start_here.desc(), papers.c.year, papers.c.title
        )
        return (await self._session.scalars(statement)).all()

    @override
    async def get(self, paper_id: PaperId) -> Paper | None:
        return await self._session.get(Paper, paper_id)

    @override
    async def find(self, title: str, year: int) -> Paper | None:
        statement = select(Paper).where(papers.c.title == title, papers.c.year == year)
        return (await self._session.scalars(statement)).first()

    @override
    async def add(self, paper: Paper) -> Paper:
        self._session.add(paper)
        try:
            await self._session.flush()
        except IntegrityError as error:
            # The unique (title, year) constraint is the race-free duplicate check.
            raise PaperAlreadyExistsError(
                f"{paper.title!r} ({paper.year}) is already in the library"
            ) from error
        return paper

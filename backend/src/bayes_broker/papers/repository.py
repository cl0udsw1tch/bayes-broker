from collections.abc import Sequence
from typing import Protocol

from .models import Paper, PaperId


class PaperRepository(Protocol):
    """Storage operations for papers. Each database plugin implements this."""

    async def all(self) -> Sequence[Paper]:
        """The papers to start with first, then by year and title."""
        ...

    async def get(self, paper_id: PaperId) -> Paper | None: ...

    async def find(self, title: str, year: int) -> Paper | None: ...

    async def add(self, paper: Paper) -> Paper:
        """Raise ``PaperAlreadyExistsError`` if a paper with its title and year exists."""
        ...

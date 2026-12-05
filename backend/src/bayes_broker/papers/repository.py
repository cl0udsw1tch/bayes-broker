from collections.abc import Sequence
from typing import Protocol

from .models import Paper, PaperCategory, PaperId


class PaperRepository(Protocol):
    """Storage operations for papers and their categories. Each database plugin
    implements this."""

    async def all(self, tag: str | None = None) -> Sequence[Paper]:
        """The papers (with ``tag``, if given): start-here first, then by year and title."""
        ...

    async def get(self, paper_id: PaperId) -> Paper | None: ...

    async def find(self, title: str, year: int) -> Paper | None: ...

    async def add(self, paper: Paper) -> Paper:
        """Raise ``PaperAlreadyExistsError`` if a paper with its title and year exists."""
        ...

    async def categories(self) -> Sequence[PaperCategory]:
        """Every category, in display order."""
        ...

    async def get_category(self, key: str) -> PaperCategory | None: ...

    async def add_category(self, category: PaperCategory) -> PaperCategory: ...

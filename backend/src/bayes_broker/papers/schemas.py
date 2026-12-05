from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field

from .models import Paper, PaperId, PaperLink


class PaperLinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: str
    url: str
    note: str | None
    pdf_url: str | None  # A PDF this link leads to, which can be shown in a frame.


class PaperRead(BaseModel):
    id: PaperId
    title: str
    authors: list[str]
    year: int
    journal: str | None
    covers: str | None
    free: bool
    start_here: bool
    fallback: str | None
    links: list[PaperLinkRead]
    archived: bool  # GET /papers/{id}/pdf serves our copy.
    added_at: datetime

    @classmethod
    def of(cls, paper: Paper) -> Self:
        return cls(
            id=paper.id,
            title=paper.title,
            authors=paper.authors,
            year=paper.year,
            journal=paper.journal,
            covers=paper.covers,
            free=paper.free,
            start_here=paper.start_here,
            fallback=paper.fallback,
            links=[PaperLinkRead.model_validate(link) for link in paper.sources],
            archived=paper.archive_key is not None,
            added_at=paper.added_at,
        )


# The library file format (see papers/cli.py): a JSON object with a "papers" list.


class PaperLinkImport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str = Field(pattern=r"^[a-z][a-z_]*$")
    url: str = Field(pattern=r"^https?://\S+$")
    note: str | None = None


class PaperImport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    authors: list[str] = Field(min_length=1)
    year: int = Field(ge=1600, le=2200)
    journal: str | None = None
    covers: str | None = None
    free: bool = False
    start_here: bool = False
    links: list[PaperLinkImport] = Field(default_factory=list)
    fallback: str | None = None

    def to_paper(self) -> Paper:
        return Paper(
            title=self.title.strip(),
            authors=[author.strip() for author in self.authors],
            year=self.year,
            journal=self.journal,
            covers=self.covers,
            free=self.free,
            start_here=self.start_here,
            fallback=self.fallback,
            links=[PaperLink(link.kind, link.url, link.note).to_json() for link in self.links],
        )


class LibraryImport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str | None = None  # About the list as a whole; not stored.
    papers: list[PaperImport]

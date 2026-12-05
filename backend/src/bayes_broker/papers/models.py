import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import NewType, Self, TypedDict
from urllib.parse import urlsplit

PaperId = NewType("PaperId", uuid.UUID)

# Teaching copies on course pages aren't official releases: we link to them but
# never keep a copy.
_UNOFFICIAL_KINDS = frozenset({"course_copy"})


class PaperLinkJson(TypedDict):
    kind: str  # e.g. "arxiv", "author", "working_paper", "publisher", "course_copy".
    url: str
    note: str | None


@dataclass(frozen=True, slots=True)
class PaperLink:
    """Somewhere a paper can be read or looked up."""

    kind: str
    url: str
    note: str | None = None

    @classmethod
    def from_json(cls, data: PaperLinkJson) -> Self:
        return cls(data["kind"], data["url"], data["note"])

    def to_json(self) -> PaperLinkJson:
        return {"kind": self.kind, "url": self.url, "note": self.note}

    @property
    def pdf_url(self) -> str | None:
        """The PDF this link leads to, if any. An arXiv abstract page refuses to be
        framed, but its PDF doesn't."""
        parts = urlsplit(self.url)
        is_arxiv = self.kind == "arxiv" and parts.netloc.endswith("arxiv.org")
        if is_arxiv and parts.path.startswith("/abs/"):
            return f"https://arxiv.org/pdf/{parts.path.removeprefix('/abs/')}"
        if parts.path.lower().endswith(".pdf"):
            return self.url
        return None

    @property
    def archivable(self) -> bool:
        """Whether we may keep a copy: a PDF from an official source."""
        return self.pdf_url is not None and self.kind not in _UNOFFICIAL_KINDS


# Entities are plain dataclasses that know nothing about storage (see users.models).
@dataclass(eq=False, kw_only=True)
class Paper:
    """A paper in the team's library. Title and year identify it."""

    title: str
    authors: list[str]
    year: int
    journal: str | None = None
    covers: str | None = None  # What we read it for.
    free: bool = False  # Freely available from an official source.
    start_here: bool = False  # Read first.
    fallback: str | None = None  # Where to look when no link has the paper.
    links: list[PaperLinkJson] = field(default_factory=list)  # In order of preference.
    archive_key: str | None = None  # Our copy's key in the object store, once archived.
    id: PaperId = field(default_factory=lambda: PaperId(uuid.uuid4()))
    added_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def sources(self) -> list[PaperLink]:
        return [PaperLink.from_json(link) for link in self.links]

    @property
    def archive_source(self) -> PaperLink | None:
        """The preferred link we may copy the PDF from."""
        return next((link for link in self.sources if link.archivable), None)

    def revise(self, other: Self) -> None:
        """Take ``other``'s metadata and links, keeping identity and archived copy."""
        self.authors = list(other.authors)
        self.journal = other.journal
        self.covers = other.covers
        self.free = other.free
        self.start_here = other.start_here
        self.fallback = other.fallback
        self.links = list(other.links)

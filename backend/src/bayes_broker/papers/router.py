import re

from fastapi import APIRouter, Response

from bayes_broker.api.deps import CurrentUser, PaperServiceDep

from .models import PaperId
from .schemas import PaperRead

router = APIRouter(prefix="/papers", tags=["papers"])


@router.get("")
async def list_papers(_: CurrentUser, papers: PaperServiceDep) -> list[PaperRead]:
    return [PaperRead.of(paper) for paper in await papers.all()]


@router.get("/{paper_id}")
async def get_paper(paper_id: PaperId, _: CurrentUser, papers: PaperServiceDep) -> PaperRead:
    return PaperRead.of(await papers.get(paper_id))


@router.get("/{paper_id}/pdf", response_class=Response)
async def get_pdf(paper_id: PaperId, _: CurrentUser, papers: PaperServiceDep) -> Response:
    copy = await papers.archived_copy(paper_id)
    # Header values must be ASCII; the title gives a readable name when saved.
    name = re.sub(r"[^A-Za-z0-9]+", "-", f"{copy.paper.year} {copy.paper.title}").strip("-")
    return Response(
        content=copy.content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{name}.pdf"',
            "Cache-Control": "private, max-age=86400",
        },
    )

from fastapi import APIRouter

from bayes_broker.api.deps import AnalysisServiceDep, CurrentUser

from .schemas import AnalysisRead, AnalysisRequest

router = APIRouter(prefix="/algorithms", tags=["analysis"])


@router.post("/{key}/analysis")
async def analyze(
    key: str, body: AnalysisRequest, _: CurrentUser, analysis: AnalysisServiceDep
) -> AnalysisRead:
    report = await analysis.analyze(key, body.parameters, body.start, body.end, body.current)
    return AnalysisRead.of(report)

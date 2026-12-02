from fastapi import APIRouter

from bayes_broker.api.deps import AlgorithmCatalogDep, CurrentUser

from .schemas import AlgorithmRead

router = APIRouter(prefix="/algorithms", tags=["algorithms"])


@router.get("")
async def list_algorithms(_: CurrentUser, algorithms: AlgorithmCatalogDep) -> list[AlgorithmRead]:
    return [AlgorithmRead.model_validate(algorithm) for algorithm in algorithms.all()]


@router.get("/{key}")
async def read_algorithm(
    key: str, _: CurrentUser, algorithms: AlgorithmCatalogDep
) -> AlgorithmRead:
    return AlgorithmRead.model_validate(algorithms.describe(key))

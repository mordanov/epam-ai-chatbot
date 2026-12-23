import uuid

from fastapi import APIRouter, Depends

from app.api.deps import get_evaluation_service
from app.schemas.evaluation import EvaluationRunDetail, EvaluationRunOut
from app.services.evaluations import EvaluationQueryService

router = APIRouter(prefix="/api/v1/evaluations", tags=["evaluation"])


@router.get("", response_model=list[EvaluationRunOut])
async def list_runs(
    service: EvaluationQueryService = Depends(get_evaluation_service),
) -> list[EvaluationRunOut]:
    return await service.list()


@router.get("/{run_id}", response_model=EvaluationRunDetail)
async def get_run(
    run_id: uuid.UUID, service: EvaluationQueryService = Depends(get_evaluation_service)
) -> EvaluationRunDetail:
    return await service.get(run_id)

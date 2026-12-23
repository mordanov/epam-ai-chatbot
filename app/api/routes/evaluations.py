import uuid

from fastapi import APIRouter, Depends

from app.api.deps import get_evaluation_run_service, get_evaluation_service
from app.config import get_settings
from app.schemas.evaluation import EvaluationRunDetail, EvaluationRunOut, GroundednessOut
from app.services.evaluation_runs import EvaluationRunService
from app.services.evaluations import EvaluationQueryService
from app.services.groundedness import load_groundedness

router = APIRouter(prefix="/api/v1/evaluations", tags=["evaluation"])


@router.get("", response_model=list[EvaluationRunOut])
async def list_runs(
    service: EvaluationQueryService = Depends(get_evaluation_service),
) -> list[EvaluationRunOut]:
    return await service.list()


@router.get("/groundedness", response_model=GroundednessOut)
async def groundedness() -> GroundednessOut:
    return load_groundedness(get_settings().evaluation_groundedness_file)


@router.post("/run", response_model=EvaluationRunDetail)
async def run_evaluation_now(
    runner: EvaluationRunService = Depends(get_evaluation_run_service),
    service: EvaluationQueryService = Depends(get_evaluation_service),
) -> EvaluationRunDetail:
    return await service.get(await runner.run())


@router.get("/{run_id}", response_model=EvaluationRunDetail)
async def get_run(
    run_id: uuid.UUID, service: EvaluationQueryService = Depends(get_evaluation_service)
) -> EvaluationRunDetail:
    return await service.get(run_id)

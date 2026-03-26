from fastapi import APIRouter, Depends, Query

from core.auth_helper import require_auth, require_experimenter
from core.uuid_validator import ensure_uuid
from manage import experiment_service
from models.schemas.CreateExperimentRequest import CreateExperimentRequest
from models.schemas.OutcomeRequest import OutcomeRequest
from models.schemas.ReviewActionRequest import ReviewActionRequest
from models.schemas.UpdateExperimentRequest import UpdateExperimentRequest


router = APIRouter(prefix="/experiments", tags=["experiments"])


@router.post("", status_code=201)
async def create_experiment(body: CreateExperimentRequest, user=Depends(require_experimenter)):
    return await experiment_service.create_experiment(body, user.user_id)


@router.get("", status_code=200, dependencies=[Depends(require_auth)])
async def list_experiments(
        size: int = Query(50, ge=1, le=500),
        page: int = Query(0, ge=0),
):
    items, total = await experiment_service.list_experiments(size, page)
    return {"items": items, "total": total}


@router.get("/{id}", status_code=200, dependencies=[Depends(require_auth)])
async def get_experiment(id: str):
    ensure_uuid(id)
    return await experiment_service.get_experiment(id)


@router.put("/{id}", status_code=200, dependencies=[Depends(require_auth)])
async def update_experiment(id: str, body: UpdateExperimentRequest):
    ensure_uuid(id)
    return await experiment_service.update_experiment(id, body)


@router.post("/{id}/submit", status_code=200)
async def submit_experiment(id: str, user=Depends(require_auth)):
    ensure_uuid(id)
    return await experiment_service.submit_for_review(id, user.user_id)


@router.post("/{id}/approve", status_code=200)
async def approve_experiment(id: str, body: ReviewActionRequest, user=Depends(require_auth)):
    ensure_uuid(id)
    return await experiment_service.approve_experiment(id, user.user_id, user.role, body.comment)


@router.post("/{id}/reject", status_code=200)
async def reject_experiment(id: str, body: ReviewActionRequest, user=Depends(require_auth)):
    ensure_uuid(id)
    return await experiment_service.reject_experiment(id, user.user_id, user.role, body.comment)


@router.post("/{id}/reset", status_code=200)
async def reset_rejected_experiment_to_draft(id: str, user=Depends(require_auth)):
    ensure_uuid(id)
    return await experiment_service.reset_rejected_to_draft(id, user.user_id, user.role)


@router.post("/{id}/start", status_code=200, dependencies=[Depends(require_auth)])
async def start_experiment(id: str):
    ensure_uuid(id)
    return await experiment_service.start_experiment(id)


@router.post("/{id}/pause", status_code=200, dependencies=[Depends(require_auth)])
async def pause_experiment(id: str):
    ensure_uuid(id)
    return await experiment_service.pause_experiment(id)


@router.post("/{id}/resume", status_code=200, dependencies=[Depends(require_auth)])
async def resume_experiment(id: str):
    ensure_uuid(id)
    return await experiment_service.resume_experiment(id)


@router.post("/{id}/complete", status_code=200)
async def complete_experiment(id: str, body: OutcomeRequest, user=Depends(require_auth)):
    ensure_uuid(id)
    return await experiment_service.complete_experiment(id, body.outcome.value, body.comment, user.user_id)


@router.post("/{id}/archive", status_code=200, dependencies=[Depends(require_auth)])
async def archive_experiment(id: str):
    ensure_uuid(id)
    return await experiment_service.archive_experiment(id)

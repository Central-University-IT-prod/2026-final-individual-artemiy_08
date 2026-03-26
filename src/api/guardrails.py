from fastapi import APIRouter, Depends

from core.auth_helper import require_auth
from core.uuid_validator import ensure_uuid
from manage import guardrail_service
from models.schemas.CreateGuardrailRequest import CreateGuardrailRequest
from models.schemas.UpdateGuardrailRequest import UpdateGuardrailRequest

router = APIRouter(prefix="/guardrails", tags=["guardrails"])


@router.post("", status_code=201, dependencies=[Depends(require_auth)])
async def create_guardrail(body: CreateGuardrailRequest):
    return await guardrail_service.create_guardrail(body)


@router.get("/{guardrail_id}", status_code=200, dependencies=[Depends(require_auth)])
async def get_guardrail(guardrail_id: str):
    ensure_uuid(guardrail_id)
    return await guardrail_service.get_guardrail(guardrail_id)


@router.put("/{guardrail_id}", status_code=200, dependencies=[Depends(require_auth)])
async def update_guardrail(guardrail_id: str, body: UpdateGuardrailRequest):
    ensure_uuid(guardrail_id)
    return await guardrail_service.update_guardrail(guardrail_id, body)


@router.delete("/{guardrail_id}", status_code=204, dependencies=[Depends(require_auth)])
async def delete_guardrail(guardrail_id: str):
    ensure_uuid(guardrail_id)
    await guardrail_service.delete_guardrail(guardrail_id)


@router.get("/experiment/{experiment_id}", status_code=200, dependencies=[Depends(require_auth)])
async def list_guardrails_by_experiment(experiment_id: str):
    ensure_uuid(experiment_id)
    return await guardrail_service.list_guardrails_by_experiment(experiment_id)


@router.get("/experiment/{experiment_id}/history", status_code=200, dependencies=[Depends(require_auth)])
async def list_history_by_experiment(experiment_id: str):
    ensure_uuid(experiment_id)
    return await guardrail_service.list_history_by_experiment(experiment_id)


@router.get("/{guardrail_id}/history", status_code=200, dependencies=[Depends(require_auth)])
async def list_history_by_guardrail(guardrail_id: str):
    ensure_uuid(guardrail_id)
    return await guardrail_service.list_history_by_guardrail(guardrail_id)

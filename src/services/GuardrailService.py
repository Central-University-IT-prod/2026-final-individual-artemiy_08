from exceptions import NotFoundError, ConflictError, BadRequestError
from repositories.GuardrailRepository import GuardrailRepository
from repositories.GuardrailHistoryRepository import GuardrailHistoryRepository
from repositories.ExperimentRepository import ExperimentRepository
from repositories.MetricRepository import MetricRepository


class GuardrailService:
    def __init__(
        self,
        guardrail_repo: GuardrailRepository,
        guardrail_history_repo: GuardrailHistoryRepository,
        experiment_repo: ExperimentRepository,
        metric_repo: MetricRepository,
    ):
        self.guardrail_repo = guardrail_repo
        self.guardrail_history_repo = guardrail_history_repo
        self.experiment_repo = experiment_repo
        self.metric_repo = metric_repo

    async def create_guardrail(self, body) -> dict:
        experiment = await self.experiment_repo.get_by_id(body.experiment_id)
        if experiment is None:
            raise NotFoundError("Experiment not found", {"experiment_id": body.experiment_id})

        if experiment.status not in ("draft",):
            raise ConflictError(
                "Guardrails can only be added to draft experiments",
                {"status": experiment.status},
            )

        metric = await self.metric_repo.get_by_key(body.metric_key)
        if metric is None:
            raise NotFoundError("Metric not found in catalog", {"metric_key": body.metric_key})

        guardrail = await self.guardrail_repo.create(
            experiment_id=body.experiment_id,
            metric_key=body.metric_key,
            threshold=body.threshold,
            window_minutes=body.window_minutes,
            action=body.action.value,
        )

        return guardrail.as_dict

    async def get_guardrail(self, guardrail_id: str) -> dict:
        guardrail = await self.guardrail_repo.get_by_id(guardrail_id)
        if guardrail is None:
            raise NotFoundError("Guardrail not found", {"id": guardrail_id})
        return guardrail.as_dict

    async def list_guardrails_by_experiment(self, experiment_id: str) -> list[dict]:
        experiment = await self.experiment_repo.get_by_id(experiment_id)
        if experiment is None:
            raise NotFoundError("Experiment not found", {"experiment_id": experiment_id})

        guardrails = await self.guardrail_repo.list_by_experiment(experiment_id)
        return [g.as_dict for g in guardrails]

    async def update_guardrail(self, guardrail_id: str, body) -> dict:
        guardrail = await self.guardrail_repo.get_by_id(guardrail_id)
        if guardrail is None:
            raise NotFoundError("Guardrail not found", {"id": guardrail_id})

        experiment = await self.experiment_repo.get_by_id(str(guardrail.experiment_id))
        if experiment is None:
            raise NotFoundError("Experiment not found", {"experiment_id": str(guardrail.experiment_id)})

        if experiment.status in ("running", "paused"):
            raise ConflictError(
                "Cannot modify guardrails of a running or paused experiment",
                {"status": experiment.status},
            )

        metric = await self.metric_repo.get_by_key(body.metric_key)
        if metric is None:
            raise NotFoundError("Metric not found in catalog", {"metric_key": body.metric_key})

        guardrail = await self.guardrail_repo.update(
            guardrail,
            metric_key=body.metric_key,
            threshold=body.threshold,
            window_minutes=body.window_minutes,
            action=body.action.value,
        )

        return guardrail.as_dict

    async def delete_guardrail(self, guardrail_id: str) -> None:
        guardrail = await self.guardrail_repo.get_by_id(guardrail_id)
        if guardrail is None:
            raise NotFoundError("Guardrail not found", {"id": guardrail_id})

        experiment = await self.experiment_repo.get_by_id(str(guardrail.experiment_id))
        if experiment is not None and experiment.status in ("running", "paused"):
            raise ConflictError(
                "Cannot delete guardrails of a running or paused experiment",
                {"status": experiment.status},
            )

        await self.guardrail_repo.delete(guardrail_id)

    async def list_history_by_experiment(self, experiment_id: str) -> list[dict]:
        experiment = await self.experiment_repo.get_by_id(experiment_id)
        if experiment is None:
            raise NotFoundError("Experiment not found", {"experiment_id": experiment_id})

        items = await self.guardrail_history_repo.list_by_experiment(experiment_id)
        return [item.as_dict for item in items]

    async def list_history_by_guardrail(self, guardrail_id: str) -> list[dict]:
        guardrail = await self.guardrail_repo.get_by_id(guardrail_id)
        if guardrail is None:
            raise NotFoundError("Guardrail not found", {"id": guardrail_id})

        items = await self.guardrail_history_repo.list_by_guardrail(guardrail_id)
        return [item.as_dict for item in items]

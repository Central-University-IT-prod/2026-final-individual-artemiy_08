from datetime import datetime

from models.db.GuardrailHistory import GuardrailHistory


class GuardrailHistoryRepository:
    @staticmethod
    async def create(
        guardrail_id: str | None,
        experiment_id: str,
        metric_key: str,
        threshold: float,
        window_minutes: int,
        action: str,
        metric_value: float,
        triggered_at: datetime,
    ) -> GuardrailHistory:
        return await GuardrailHistory.create(
            guardrail_id=guardrail_id,
            experiment_id=experiment_id,
            metric_key=metric_key,
            threshold=threshold,
            window_minutes=window_minutes,
            action=action,
            metric_value=metric_value,
            triggered_at=triggered_at,
        )

    @staticmethod
    async def list_by_experiment(experiment_id: str) -> list[GuardrailHistory]:
        return await GuardrailHistory.filter(
            experiment_id=experiment_id,
        ).all().order_by("-triggered_at")

    @staticmethod
    async def list_by_guardrail(guardrail_id: str) -> list[GuardrailHistory]:
        return await GuardrailHistory.filter(
            guardrail_id=guardrail_id,
        ).all().order_by("-triggered_at")

    @staticmethod
    async def get_by_id(history_id: str) -> GuardrailHistory | None:
        return await GuardrailHistory.get_or_none(uuid=history_id)

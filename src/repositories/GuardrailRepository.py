from models.db.Guardrail import Guardrail


class GuardrailRepository:
    @staticmethod
    async def create_many(experiment_id: str, guardrails: list) -> list[Guardrail]:
        items = []
        for guardrail in guardrails:
            item = await Guardrail.create(
                experiment_id=experiment_id,
                metric_key=guardrail.metric_key,
                threshold=guardrail.threshold,
                window_minutes=guardrail.window_minutes,
                action=guardrail.action.value,
            )
            items.append(item)
        return items

    @staticmethod
    async def list_by_experiment(experiment_id: str) -> list[Guardrail]:
        return await Guardrail.filter(experiment_id=experiment_id).all().order_by("metric_key")

    @staticmethod
    async def delete_by_experiment(experiment_id: str) -> None:
        await Guardrail.filter(experiment_id=experiment_id).delete()

    @staticmethod
    async def get_by_id(guardrail_id: str) -> Guardrail | None:
        return await Guardrail.get_or_none(uuid=guardrail_id)

    @staticmethod
    async def create(
        experiment_id: str,
        metric_key: str,
        threshold: float,
        window_minutes: int,
        action: str,
    ) -> Guardrail:
        return await Guardrail.create(
            experiment_id=experiment_id,
            metric_key=metric_key,
            threshold=threshold,
            window_minutes=window_minutes,
            action=action,
        )

    @staticmethod
    async def update(
        guardrail: Guardrail,
        metric_key: str,
        threshold: float,
        window_minutes: int,
        action: str,
    ) -> Guardrail:
        guardrail.metric_key = metric_key
        guardrail.threshold = threshold
        guardrail.window_minutes = window_minutes
        guardrail.action = action
        await guardrail.save()
        return guardrail

    @staticmethod
    async def delete(guardrail_id: str) -> bool:
        deleted = await Guardrail.filter(uuid=guardrail_id).delete()
        return deleted > 0

    @staticmethod
    async def list_by_running_experiments() -> list[Guardrail]:
        return await Guardrail.filter(
            experiment__status="running"
        ).all().select_related("experiment")

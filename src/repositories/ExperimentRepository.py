from models.db.Experiment import Experiment


class ExperimentRepository:
    @staticmethod
    async def create_experiment(
            flag_key: str,
            name: str,
            priority: int,
            audience_share: float,
            targeting_rule: str | None,
            primary_metric_key: str,
            metric_keys: list[str],
            guardrail_metric_keys: list[str],
            owner_id: str,
            status: str = "draft",
            version: int = 1,
    ) -> Experiment:
        return await Experiment.create(
            flag_id=flag_key,
            name=name,
            status=status,
            version=version,
            priority=priority,
            audience_share=audience_share,
            targeting_rule=targeting_rule,
            primary_metric_key=primary_metric_key,
            metric_keys=metric_keys,
            guardrail_metric_keys=guardrail_metric_keys,
            owner_id=owner_id,
        )

    @staticmethod
    async def list_experiments(size: int, page: int) -> tuple[list[Experiment], int]:
        items = await Experiment.filter().all().offset(size * page).limit(size).order_by("created_at")
        total = await Experiment.all().count()
        return items, total

    @staticmethod
    async def get_by_id(experiment_id: str) -> Experiment | None:
        return await Experiment.get_or_none(uuid=experiment_id)

    @staticmethod
    async def update_experiment(experiment: Experiment,
                                name: str,
                                priority: int,
                                audience_share: float,
                                targeting_rule: str | None,
                                primary_metric_key: str,
                                metric_keys: list,
                                guardrails: list,
                                ) -> Experiment:

        experiment.name = name
        experiment.priority = priority
        experiment.audience_share = audience_share
        experiment.targeting_rule = targeting_rule
        experiment.primary_metric_key = primary_metric_key
        experiment.metric_keys = metric_keys
        experiment.guardrail_metric_keys = [guardrail.metric_key for guardrail in guardrails]
        experiment.version += 1

        await experiment.save()
        return experiment

    @staticmethod
    async def has_active_experiment_for_flag(flag_key: str) -> bool:
        return await Experiment.filter(flag_id=flag_key, status__in=["running", "paused"]).exists()

    @staticmethod
    async def has_active_experiment_for_flag_excluding(flag_key: str, experiment_id: str) -> bool:
        return await Experiment.filter(flag_id=flag_key, status__in=["running", "paused"]).exclude(uuid=experiment_id).exists()

    @staticmethod
    async def get_running_by_flag_keys(flag_keys: list[str]) -> list[Experiment]:
        return await Experiment.filter(flag_id__in=flag_keys, status="running").all()

    @staticmethod
    async def list_active_experiment_ids() -> list[str]:
        items = await Experiment.filter(status__in=["running", "paused"]).all().only("uuid")
        return [str(item.uuid) for item in items]

    @staticmethod
    async def update_status(experiment: Experiment, status: str) -> Experiment:
        experiment.status = status
        await experiment.save()
        return experiment

    @staticmethod
    async def finish_experiment(experiment: Experiment, outcome: str) -> Experiment:
        experiment.result = outcome
        await experiment.save()
        return experiment

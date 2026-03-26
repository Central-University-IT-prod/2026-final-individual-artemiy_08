from models.db.Decision import Decision
from datetime import datetime, timedelta, timezone


class DecisionRepository:
    @staticmethod
    async def get_existing_decision_ids(decision_ids: list[str]) -> set[str]:
        if not decision_ids:
            return set()

        items = await Decision.filter(decision_id__in=decision_ids).all().only("decision_id")
        return {item.decision_id for item in items}

    @staticmethod
    async def create_many(items: list[dict]) -> list[Decision]:
        entities = [Decision(**item) for item in items]
        await Decision.bulk_create(entities)
        return entities

    @staticmethod
    async def list_by_subject_and_request_id(subject_id: str, request_id: str) -> list[Decision]:
        return await Decision.filter(subject_id=subject_id, request_id=request_id).all()

    @staticmethod
    async def list_recent_subject_experiment_ids(subject_id: str, lookback_minutes: int) -> list[str]:
        since = datetime.now(timezone.utc) - timedelta(minutes=int(lookback_minutes))

        items = await Decision.filter(
            subject_id=subject_id,
            created_at__gte=since,
            experiment_id__not_isnull=True,
        ).all().only("experiment_id")

        return list({item.experiment_id for item in items if item.experiment_id is not None})

    @staticmethod
    async def list_subject_experiment_ids(subject_id: str, experiment_ids: list[str]) -> list[str]:
        if not experiment_ids:
            return []

        items = await Decision.filter(
            subject_id=subject_id,
            experiment_id__in=experiment_ids,
        ).all().only("experiment_id")

        return list({item.experiment_id for item in items if item.experiment_id is not None})

    @staticmethod
    async def list_by_experiment(experiment_id: str) -> list[Decision]:
        return await Decision.filter(experiment_id=experiment_id).all()

    @staticmethod
    async def get_subject_series_stats(subject_id: str, lookback_days: int) -> tuple[int, datetime | None]:
        since = datetime.now(timezone.utc) - timedelta(days=int(lookback_days))

        items = await Decision.filter(
            subject_id=subject_id,
            created_at__gte=since,
            experiment_id__not_isnull=True,
        ).all().only("experiment_id", "created_at")

        unique_experiment_ids = {item.experiment_id for item in items if item.experiment_id is not None}
        last_participation_at = max((item.created_at for item in items), default=None)

        return len(unique_experiment_ids), last_participation_at

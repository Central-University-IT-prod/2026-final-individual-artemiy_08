from exceptions import NotFoundError, ConflictError
from repositories.MetricRepository import MetricRepository
from repositories.EventTypeRepository import EventTypeRepository


class MetricService:
    def __init__(
        self,
        metric_repo: MetricRepository,
        event_type_repo: EventTypeRepository
    ):
        self.metric_repo = metric_repo
        self.event_type_repo = event_type_repo

    async def create_metric(self, body) -> dict:
        existing = await self.metric_repo.get_by_key(body.key)
        event_type = await self.event_type_repo.get_by_key(body.event_type_key)

        if event_type is None:
            raise NotFoundError("Event Type not found", {"event_type": body.event_type_key})

        if existing is not None:
            raise ConflictError(
                "Metric with this key already exists",
                {"key": body.key},
            )

        metric = await self.metric_repo.create(
            key=body.key,
            name=body.name,
            description=body.description,
            event_type_key=body.event_type_key,
            aggregation=body.aggregation,
            value_field=body.value_field,
        )

        return metric.as_dict

    async def list_metrics(self, include_archived: bool = False) -> list[dict]:
        items = await self.metric_repo.list_all(include_archived=include_archived)
        return [m.as_dict for m in items]

    async def get_metric(self, key: str) -> dict:
        metric = await self.metric_repo.get_by_key(key)
        if metric is None:
            raise NotFoundError("Metric not found", {"key": key})
        return metric.as_dict

    async def update_metric(self, key: str, body) -> dict:
        metric = await self.metric_repo.get_by_key(key)
        if metric is None:
            raise NotFoundError("Metric not found", {"key": key})
        metric = await self.metric_repo.update(
            metric=metric,
            name=body.name,
            description=body.description,
            event_type_key=body.event_type_key,
            aggregation=body.aggregation,
            value_field=body.value_field,
        )
        return metric.as_dict

    async def archive_metric(self, key: str) -> dict:
        metric = await self.metric_repo.get_by_key(key)
        if metric is None:
            raise NotFoundError("Metric not found", {"key": key})
        metric = await self.metric_repo.archive(metric)
        return metric.as_dict
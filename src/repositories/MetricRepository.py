from models.db.Metric import Metric


class MetricRepository:
    @staticmethod
    async def get_by_key(key: str) -> Metric | None:
        return await Metric.get_or_none(key=key)

    @staticmethod
    async def get_by_keys(keys: list[str]) -> dict[str, Metric]:
        if not keys:
            return {}
        items = await Metric.filter(key__in=keys).all()
        return {item.key: item for item in items}

    @staticmethod
    async def list_all(include_archived: bool = False) -> list[Metric]:
        if include_archived:
            return await Metric.all().order_by("key")
        return await Metric.filter(is_archived=False).all().order_by("key")

    @staticmethod
    async def create(
        key: str,
        name: str,
        description: str | None,
        event_type_key: str,
        aggregation: str,
        value_field: str | None,
    ) -> Metric:
        return await Metric.create(
            key=key,
            name=name,
            description=description,
            event_type_id=event_type_key,
            aggregation=aggregation,
            value_field=value_field,
        )

    @staticmethod
    async def update(
        metric: Metric,
        name: str,
        description: str | None,
        event_type_key: str,
        aggregation: str,
        value_field: str | None,
    ) -> Metric:

        metric.name = name
        metric.description = description
        metric.event_type_id = event_type_key
        metric.aggregation = aggregation
        metric.value_field = value_field
        await metric.save()
        return metric

    @staticmethod
    async def archive(metric: Metric) -> Metric:
        metric.is_archived = True
        await metric.save()
        return metric

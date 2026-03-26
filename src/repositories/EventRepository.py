from models.db.Event import Event
from models.db.EventType import EventType
from datetime import datetime


class EventRepository:
    @staticmethod
    async def get_existing_event_ids(event_ids: list[str]) -> set[str]:
        if not event_ids:
            return set()

        items = await Event.filter(event_id__in=event_ids).all().only("event_id")
        return {item.event_id for item in items}

    @staticmethod
    async def create_many(items: list[dict]) -> None:
        if not items:
            return

        entities = [Event(**item) for item in items]
        await Event.bulk_create(entities)

    @staticmethod
    async def list_by_decision_and_timestamp_range(
            decision_id: str,
            start_timestamp: datetime,
            end_timestamp: datetime,
    ) -> list[Event]:
        return await Event.filter(
            decision_id=decision_id,
            timestamp__gte=start_timestamp,
            timestamp__lte=end_timestamp,
        ).all().order_by("timestamp").select_related("type")

    @staticmethod
    async def save_many(items: list[Event]) -> None:
        for item in items:
            await item.save(update_fields=["properties"])

    @staticmethod
    async def list_by_decision_ids_type_and_range(
            decision_ids: list[str],
            type_key: str,
            from_dt: datetime,
            to_dt: datetime,
    ) -> list[Event]:
        if not decision_ids:
            return []
        return await Event.filter(
            decision_id__in=decision_ids,
            type_id=type_key,
            timestamp__gte=from_dt,
            timestamp__lt=to_dt,
        ).all()

    @staticmethod
    async def list_exposure_by_decision_ids_and_range(
            decision_ids: list[str],
            from_dt: datetime,
            to_dt: datetime,
    ) -> list[Event]:
        if not decision_ids:
            return []
        exposure_keys = [
            et.key
            for et in await EventType.filter(is_exposure=True, is_archived=False).all().only("key")
        ]
        if not exposure_keys:
            return []
        return await Event.filter(
            decision_id__in=decision_ids,
            type_id__in=exposure_keys,
            timestamp__gte=from_dt,
            timestamp__lt=to_dt,
        ).all()

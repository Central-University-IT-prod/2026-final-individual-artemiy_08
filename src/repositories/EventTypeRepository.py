from models.db.EventType import EventType


class EventTypeRepository:
    @staticmethod
    async def create(key: str,
                     name: str,
                     required_fields: list[str],
                     validation_rules: str | None,
                     requires_exposure: bool = False,
                     is_exposure: bool = False,
                     is_archived: bool = False
                     ) -> EventType:

        event_type = await EventType.create(
            key=key,
            name=name,
            required_fields=required_fields,
            validation_rules=validation_rules,
            requires_exposure=requires_exposure,
            is_exposure=is_exposure,
            is_archived=is_archived
        )

        return event_type

    @staticmethod
    async def list_all(include_archived: bool = False) -> list[EventType]:
        query = EventType.all().order_by("created_at")

        if not include_archived:
            query = query.filter(is_archived=False)

        return await query

    @staticmethod
    async def get_by_key(key: str) -> EventType | None:
        return await EventType.get_or_none(key=key)

    @staticmethod
    async def get_event_type_by_keys(keys: list[str], include_archived: bool = True) -> dict[str, EventType]:
        if not keys:
            return {}

        query = EventType.filter(key__in=keys)
        if not include_archived:
            query = query.filter(is_archived=False)

        items = await query
        return {item.key: item for item in items}

    @staticmethod
    async def save(entity: EventType) -> EventType:
        await entity.save()
        return entity

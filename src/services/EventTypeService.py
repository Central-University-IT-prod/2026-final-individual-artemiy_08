import json

from exceptions import ConflictError, NotFoundError
from repositories.EventTypeRepository import EventTypeRepository


class EventTypeService:
    def __init__(self, event_type_repo: EventTypeRepository):
        self.event_type_repo = event_type_repo

    async def create_event_type(self, body):
        existing_event_type = await self.event_type_repo.get_by_key(body.key)
        if existing_event_type:
            raise ConflictError("Event type already exists", {"key": body.key})

        normalized_rules = self._normalize_validation_rules(body.validation_rules)
        created = await self.event_type_repo.create(
            body.key,
            body.name,
            body.required_fields,
            normalized_rules,
            body.requires_exposure,
            body.is_exposure,
            is_archived=False,
        )
        return created

    async def list_event_types(self, include_archived: bool = False):
        return await self.event_type_repo.list_all(include_archived=include_archived)

    async def get_event_type(self, key: str):
        item = await self.event_type_repo.get_by_key(key)
        if not item:
            raise NotFoundError("Event type not found", {"key": key})

        return item

    async def update_event_type(self, key: str, body):
        item = await self.get_event_type(key)

        update_payload = body.model_dump(exclude_unset=True)
        if "validation_rules" in update_payload:
            update_payload["validation_rules"] = self._normalize_validation_rules(update_payload["validation_rules"])

        for field_name, value in update_payload.items():
            setattr(item, field_name, value)

        return await self.event_type_repo.save(item)

    async def archive_event_type(self, key: str):
        item = await self.get_event_type(key)
        item.is_archived = True

        return await self.event_type_repo.save(item)

    @classmethod
    def _normalize_validation_rules(cls, raw_rules: str | None) -> str | None:
        if raw_rules is None or raw_rules == "":
            return None

        try:
            parsed = json.loads(raw_rules)
        except json.JSONDecodeError:
            raise ConflictError("validation_rules must be valid JSON", {})

        if isinstance(parsed, list):
            normalized = {"rules": parsed}
        elif isinstance(parsed, dict):
            normalized = parsed
        else:
            raise ConflictError("validation_rules must be JSON object or array", {})

        if "attribution_role" in normalized:
            normalized.pop("attribution_role", None)

        meta = normalized.get("meta")
        if isinstance(meta, dict) and "attribution_role" in meta:
            meta = dict(meta)
            meta.pop("attribution_role", None)
            if meta:
                normalized["meta"] = meta
            else:
                normalized.pop("meta", None)

        rules = normalized.get("rules")
        if rules is None:
            normalized["rules"] = []
            rules = normalized["rules"]

        if not isinstance(rules, list):
            raise ConflictError("validation_rules.rules must be array", {})

        for index, rule in enumerate(rules):
            if not isinstance(rule, dict):
                raise ConflictError("validation_rules.rules must contain objects", {"index": index})

            field_name = rule.get("field")
            operator = rule.get("op")
            if not isinstance(field_name, str) or not field_name.strip():
                raise ConflictError("validation rule field must be non-empty string", {"index": index})
            if not isinstance(operator, str) or not operator.strip():
                raise ConflictError("validation rule op must be non-empty string", {"index": index})

        return json.dumps(normalized, ensure_ascii=False, separators=(",", ":"), sort_keys=True)

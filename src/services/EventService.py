from datetime import datetime, timedelta, timezone

from core import catalog_rules
from repositories.DecisionRepository import DecisionRepository
from repositories.EventRepository import EventRepository
from repositories.EventTypeRepository import EventTypeRepository


class EventService:
    REORDER_WINDOW_DAYS = 7

    def __init__(
            self,
            event_repo: EventRepository,
            event_type_repo: EventTypeRepository,
            decision_repo: DecisionRepository,
    ):
        self.event_repo = event_repo
        self.event_type_repo = event_type_repo
        self.decision_repo = decision_repo

    async def ingest_batch(self, body: dict) -> dict:
        raw_events = body.events

        events, pre_validation_errors = self._validate_events(raw_events)
        errors = list(pre_validation_errors)

        event_ids = [item["event_id"] for item in events]
        existing_event_ids = await self.event_repo.get_existing_event_ids(event_ids)

        event_types = await self.event_type_repo.get_event_type_by_keys(
            keys=list({item["type_key"] for item in events}),
            include_archived=True,
        )

        decision_ids = list({item["decision_id"] for item in events})
        existing_decision_ids = await self.decision_repo.get_existing_decision_ids(decision_ids)

        accepted_payload = []
        accepted_decision_ranges = {}
        duplicates = 0
        seen_in_batch = set()

        for item in events:
            event_id = item["event_id"]

            if event_id in seen_in_batch:
                duplicates += 1
                continue

            seen_in_batch.add(event_id)

            if event_id in existing_event_ids:
                duplicates += 1
                continue

            event_type = event_types.get(item["type_key"])
            if event_type is None:
                errors.append(self._error(event_id, "UNKNOWN_EVENT_TYPE", "Unknown event type"))
                continue

            if event_type.is_archived:
                errors.append(self._error(event_id, "EVENT_TYPE_ARCHIVED", "Event type is archived"))
                continue

            if item["decision_id"] not in existing_decision_ids:
                errors.append(self._error(event_id, "DECISION_NOT_FOUND", "Decision does not exist"))
                continue

            missing_required = self._missing_required_fields(item, event_type.required_fields)
            if missing_required:
                errors.append(
                    self._error(
                        event_id,
                        "MISSING_REQUIRED_FIELDS",
                        f"Missing required fields: {', '.join(missing_required)}",
                    )
                )
                continue

            catalog_rule_error = catalog_rules.validate(item, event_type.validation_rules)
            if catalog_rule_error is not None:
                errors.append(
                    self._error(
                        event_id,
                        catalog_rule_error["code"],
                        catalog_rule_error["message"],
                    )
                )
                continue

            normalized_properties = self._normalize_properties(
                item.get("properties"),
                event_type.required_fields,
            )

            payload = self._attach_initial_attribution_metadata(
                normalized_properties,
                event_type,
            )

            accepted_payload.append({
                "event_id": event_id,
                "decision_id": item["decision_id"],
                "type_id": event_type.key,
                "timestamp": item["timestamp"],
                "properties": payload,
            })
            self._accumulate_decision_range(
                accepted_decision_ranges,
                item["decision_id"],
                item["timestamp"],
            )

        await self.event_repo.create_many(accepted_payload)
        await self._reconcile_out_of_order_attribution(accepted_decision_ranges)

        rejected = len(errors)
        accepted = len(accepted_payload)

        return {
            "accepted": accepted,
            "duplicates": duplicates,
            "rejected": rejected,
            "errors": errors,
        }

    @staticmethod
    def _validate_events(raw_events: list[dict]) -> tuple[list[dict], list[dict]]:
        prepared = []
        errors = []

        for index, raw in enumerate(raw_events):
            if not isinstance(raw, dict):
                errors.append({
                    "event_id": None,
                    "code": "INVALID_FORMAT",
                    "message": f"Event at index {index} must be an object",
                })
                continue

            event_id = raw.get("event_id")
            decision_id = raw.get("decision_id")
            type_key = raw.get("type")
            timestamp_raw = raw.get("timestamp")
            properties = raw.get("properties")

            missing = [
                field_name
                for field_name, value in [
                    ("event_id", event_id),
                    ("decision_id", decision_id),
                    ("type", type_key),
                    ("timestamp", timestamp_raw),
                ]
                if value is None or value == ""
            ]
            if missing:
                errors.append({
                    "event_id": event_id,
                    "code": "MISSING_REQUIRED_FIELDS",
                    "message": f"Missing required fields: {', '.join(missing)}",
                })
                continue

            timestamp = EventService._parse_iso_datetime(timestamp_raw)
            if timestamp is None:
                errors.append({
                    "event_id": event_id,
                    "code": "INVALID_TIMESTAMP",
                    "message": "timestamp must be RFC3339 date-time",
                })
                continue

            if properties is not None and not isinstance(properties, dict):
                errors.append({
                    "event_id": event_id,
                    "code": "INVALID_PROPERTIES",
                    "message": "properties must be an object",
                })
                continue

            prepared.append({
                "event_id": str(event_id),
                "decision_id": str(decision_id),
                "type_key": str(type_key),
                "timestamp": timestamp,
                "properties": properties,
            })

        return prepared, errors

    @staticmethod
    def _missing_required_fields(item: dict, required_fields: list[str] | None) -> list[str]:
        required = required_fields or []
        if not required:
            return []

        properties = item.get("properties") or {}

        return [
            field_name
            for field_name in required
            if not properties.get(field_name)
        ]

    @staticmethod
    def _normalize_properties(properties: dict | None, required_fields: list[str] | None) -> dict:
        payload = dict(properties or {})
        for field_name in required_fields or []:
            if field_name not in payload:
                payload[field_name] = None

        return payload

    @staticmethod
    def _attach_initial_attribution_metadata(properties: dict, event_type) -> dict:
        payload = dict(properties)

        if bool(getattr(event_type, "is_exposure", False)):
            payload["_attribution"] = {
                "status": "source_event",
                "requires_exposure": False,
            }
            return payload

        if not bool(getattr(event_type, "requires_exposure", False)):
            payload["_attribution"] = {
                "status": "not_required",
                "requires_exposure": False,
            }
            return payload

        payload["_attribution"] = {
            "status": "pending",
            "requires_exposure": True,
            "wait_until": (datetime.now(timezone.utc) + timedelta(days=EventService.REORDER_WINDOW_DAYS)).isoformat(),
        }
        return payload

    @staticmethod
    def _accumulate_decision_range(accumulator: dict, decision_id: str, timestamp: datetime) -> None:
        existing = accumulator.get(decision_id)
        if existing is None:
            accumulator[decision_id] = {
                "min_ts": timestamp,
                "max_ts": timestamp,
            }
            return

        if timestamp < existing["min_ts"]:
            existing["min_ts"] = timestamp

        if timestamp > existing["max_ts"]:
            existing["max_ts"] = timestamp

    async def _reconcile_out_of_order_attribution(self, decision_ranges: dict) -> None:
        if not decision_ranges:
            return

        to_update = []
        now = datetime.now(timezone.utc)

        for decision_id, ts_range in decision_ranges.items():
            start_ts = ts_range["min_ts"] - timedelta(days=self.REORDER_WINDOW_DAYS)
            end_ts = ts_range["max_ts"] + timedelta(days=self.REORDER_WINDOW_DAYS)

            events = await self.event_repo.list_by_decision_and_timestamp_range(
                decision_id,
                start_ts,
                end_ts,
            )

            source_events = []
            for item in events:
                if bool(getattr(getattr(item, "type", None), "is_exposure", False)):
                    source_events.append(item)

            for event in events:
                properties = dict(event.properties or {})
                attribution = dict(properties.get("_attribution") or {})

                is_source = bool(getattr(getattr(event, "type", None), "is_exposure", False))
                requires_exposure = bool(getattr(getattr(event, "type", None), "requires_exposure", False))

                if is_source:
                    desired = {
                        "status": "source_event",
                        "requires_exposure": False,
                    }
                else:
                    if not requires_exposure:
                        desired = {
                            "status": "not_required",
                            "requires_exposure": False,
                        }
                    else:
                        matched_source = self._find_matching_source_event(source_events, event.timestamp)
                        if matched_source is not None:
                            already_attributed_to_same = (
                                attribution.get("status") == "attributed"
                                and attribution.get("source_event_id") == matched_source.event_id
                            )
                            desired = {
                                "status": "attributed",
                                "requires_exposure": True,
                                "source_event_id": matched_source.event_id,
                                "attributed_at": attribution["attributed_at"] if already_attributed_to_same else now.isoformat(),
                            }
                        else:
                            wait_until = attribution.get("wait_until") or (
                                now + timedelta(days=self.REORDER_WINDOW_DAYS)
                            ).isoformat()
                            if self._is_wait_expired(wait_until, now):
                                desired = {
                                    "status": "expired",
                                    "requires_exposure": True,
                                    "wait_until": wait_until,
                                }
                            else:
                                desired = {
                                    "status": "pending",
                                    "requires_exposure": True,
                                    "wait_until": wait_until,
                                }

                if attribution != desired:
                    properties["_attribution"] = desired
                    event.properties = properties
                    to_update.append(event)

        await self.event_repo.save_many(to_update)

    @staticmethod
    def _find_matching_source_event(source_events: list, target_timestamp: datetime):
        matched = None
        max_delta = timedelta(days=EventService.REORDER_WINDOW_DAYS)
        target_ts = EventService._ensure_utc(target_timestamp)

        for source_event in source_events:
            source_ts = EventService._ensure_utc(source_event.timestamp)

            if source_ts > target_ts:
                continue

            if target_ts - source_ts > max_delta:
                continue

            if matched is None or source_ts > EventService._ensure_utc(matched.timestamp):
                matched = source_event

        return matched

    @staticmethod
    def _is_wait_expired(wait_until: str, now: datetime) -> bool:
        parsed = EventService._parse_iso_datetime(wait_until)
        return parsed is not None and now >= parsed

    @staticmethod
    def _parse_iso_datetime(value: str) -> datetime | None:
        if not isinstance(value, str):
            return None
        try:
            parsed = datetime.fromisoformat(value)
            return EventService._ensure_utc(parsed)
        except ValueError:
            return None

    @staticmethod
    def _ensure_utc(dt: datetime) -> datetime:
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    @staticmethod
    def _error(event_id: str | None, code: str, message: str) -> dict:
        return {
            "event_id": event_id,
            "code": code,
            "message": message,
        }

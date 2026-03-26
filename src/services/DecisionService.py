import hashlib
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from core.dsl.evaluate import evaluate_ast
from core.dsl.validator import parse_and_validate_or_none
from exceptions import NotFoundError, ConflictError
from repositories.DecisionRepository import DecisionRepository
from repositories.ExperimentRepository import ExperimentRepository
from repositories.FeatureFlagRepository import FeatureFlagRepository
from repositories.VariantRepository import VariantRepository
from tortoise.exceptions import IntegrityError
from core.type_deserialize_value import deserialize_value


class DecisionService:
    def __init__(
            self,
            flag_repo: FeatureFlagRepository,
            experiment_repo: ExperimentRepository,
            variant_repo: VariantRepository,
            decision_repo: DecisionRepository,
            max_active_experiments_per_subject: int,
            series_experiment_limit: int,
            series_lookback_days: int,
            rest_cooldown_days: int,
            salt: str
    ):
        self.flag_repo = flag_repo
        self.experiment_repo = experiment_repo
        self.variant_repo = variant_repo
        self.decision_repo = decision_repo
        self.MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT = max_active_experiments_per_subject
        self.SERIES_EXPERIMENT_LIMIT = series_experiment_limit
        self.SERIES_LOOKBACK_DAYS = series_lookback_days
        self.REST_COOLDOWN_DAYS = rest_cooldown_days
        self.salt = salt

    async def decide(self, body) -> dict:
        requested_keys = body.flag_keys
        unique_keys = list(set(requested_keys))
        request_hash = self._build_request_hash(body.subject_id, requested_keys, body.subject_attributes)

        if body.request_id:
            existing_decisions = await self.decision_repo.list_by_subject_and_request_id(body.subject_id, body.request_id)
            if existing_decisions:
                existing_request_hash = next(
                    (item.request_hash for item in existing_decisions if item.request_hash is not None),
                    None,
                )
                if existing_request_hash and existing_request_hash != request_hash:
                    raise ConflictError("request_id has already been used with different payload", {"request_id": body.request_id})
                return {"decisions": self._ordered_existing_decisions(existing_decisions, requested_keys)}

        flags = await self.flag_repo.get_by_keys(unique_keys)
        flag_by_key = {str(flag.key): flag for flag in flags}

        missing_keys = [flag_key for flag_key in unique_keys if flag_key not in flag_by_key]
        if missing_keys:
            raise NotFoundError("Flags not found", {"flag_keys": missing_keys})

        experiments = await self.experiment_repo.get_running_by_flag_keys(unique_keys)
        experiment_by_flag_key = {str(experiment.flag_id): experiment for experiment in experiments}

        experiment_ids = [str(experiment.uuid) for experiment in experiments]
        variants = await self.variant_repo.list_by_experiment_ids(experiment_ids) if experiment_ids else []

        variants_by_experiment = {}
        for variant in variants:
            experiment_id = str(variant.experiment_id)
            if experiment_id not in variants_by_experiment:
                variants_by_experiment[experiment_id] = []
            variants_by_experiment[experiment_id].append(variant)

        for experiment_id in variants_by_experiment:
            variants_by_experiment[experiment_id].sort(key=lambda item: item.name)

        active_experiment_ids = await self.experiment_repo.list_active_experiment_ids()
        historical_experiment_ids = set(
            await self.decision_repo.list_subject_experiment_ids(
                body.subject_id,
                active_experiment_ids,
            )
        )

        unique_series_count, last_participation_at = await self.decision_repo.get_subject_series_stats(
            body.subject_id,
            self.SERIES_LOOKBACK_DAYS,
        )
        is_rest_cooldown_active = self._is_rest_cooldown_active(unique_series_count, last_participation_at)

        resolution_by_flag = {}
        candidates = []

        for flag_key in unique_keys:
            flag = flag_by_key[flag_key]
            default_value = deserialize_value(flag.default, flag.type)
            experiment = experiment_by_flag_key.get(flag_key)

            if not experiment:
                resolution_by_flag[flag_key] = self._build_default_resolution(flag_key, default_value)
                continue

            if not self._is_targeting_match(experiment.targeting_rule, body.subject_attributes):
                resolution_by_flag[flag_key] = self._build_default_resolution(flag_key, default_value)
                continue

            bucket = self._bucket(body.subject_id, str(experiment.uuid), experiment.version)
            if bucket >= experiment.audience_share:
                resolution_by_flag[flag_key] = self._build_default_resolution(flag_key, default_value)
                continue

            experiment_variants = variants_by_experiment.get(str(experiment.uuid), [])
            selected_variant = self._select_variant_by_bucket(bucket, experiment_variants)

            if selected_variant is None:
                resolution_by_flag[flag_key] = self._build_default_resolution(flag_key, default_value)
                continue

            value = deserialize_value(selected_variant.value, flag.type)
            candidates.append({
                "flag_key": flag_key,
                "value": value,
                "experiment_id": str(experiment.uuid),
                "variant_name": selected_variant.name,
                "business_priority": experiment.priority,
                "default_value": default_value,
            })

        candidates.sort(key=lambda item: (item["business_priority"], item["experiment_id"], item["flag_key"]))

        selected_experiment_ids = set(historical_experiment_ids)
        selected_experiments_count = len(selected_experiment_ids)
        for candidate in candidates:
            experiment_id = candidate["experiment_id"]
            already_selected = experiment_id in selected_experiment_ids

            if is_rest_cooldown_active and (not already_selected):
                resolution_by_flag[candidate["flag_key"]] = self._build_default_resolution(
                    candidate["flag_key"],
                    candidate["default_value"],
                )
                continue

            if (not already_selected) and selected_experiments_count >= int(self.MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT):
                resolution_by_flag[candidate["flag_key"]] = self._build_default_resolution(
                    candidate["flag_key"],
                    candidate["default_value"],
                )
                continue

            resolution_by_flag[candidate["flag_key"]] = {
                "flag_key": candidate["flag_key"],
                "value": candidate["value"],
                "experiment_id": candidate["experiment_id"],
                "variant_name": candidate["variant_name"],
            }

            if not already_selected:
                selected_experiment_ids.add(experiment_id)
                selected_experiments_count += 1

        decision = []
        for flag_key in requested_keys:
            resolved = resolution_by_flag[flag_key]
            decision.append({
                "decision_id": str(uuid4()),
                "subject_id": body.subject_id,
                "request_id": body.request_id,
                "request_hash": request_hash if body.request_id else None,
                "flag_key": resolved["flag_key"],
                "value": resolved["value"],
                "experiment_id": resolved["experiment_id"],
                "variant_name": resolved["variant_name"],
            })

        try:
            await self.decision_repo.create_many(decision)
        except IntegrityError:
            if not body.request_id:
                raise

            existing_decisions = await self.decision_repo.list_by_subject_and_request_id(body.subject_id, body.request_id)
            if not existing_decisions:
                raise

            existing_request_hash = next(
                (item.request_hash for item in existing_decisions if item.request_hash is not None),
                None,
            )
            if existing_request_hash and existing_request_hash != request_hash:
                raise ConflictError("request_id has already been used with different payload", {"request_id": body.request_id})

            return {"decisions": self._ordered_existing_decisions(existing_decisions, requested_keys)}

        return {"decisions": decision}

    @staticmethod
    def _build_request_hash(subject_id: str, requested_keys: list[str], subject_attributes: dict | None) -> str:
        payload = {
            "subject_id": subject_id,
            "flag_keys": requested_keys,
            "subject_attributes": subject_attributes or {},
        }
        normalized = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    @staticmethod
    def _ordered_existing_decisions(existing_decisions: list, requested_keys: list[str]) -> list[dict]:
        by_flag = {item.flag_key: item for item in existing_decisions}
        return [
            by_flag[flag_key].as_dict
            for flag_key in requested_keys
            if flag_key in by_flag
        ]

    def _bucket(self, subject_id: str, experiment_id: str, experiment_version: int) -> float:
        key = f"{subject_id}|{experiment_id}|v{experiment_version}|{self.salt}".encode("utf-8")
        digest = hashlib.sha256(key).digest()
        numeric = int.from_bytes(digest[:8], byteorder="big", signed=False)
        return numeric / 2 ** 64

    def _is_rest_cooldown_active(self, unique_series_count: int, last_participation_at) -> bool:
        if unique_series_count < int(self.SERIES_EXPERIMENT_LIMIT):
            return False

        if last_participation_at is None:
            return False

        if last_participation_at.tzinfo is None:
            last_participation_at = last_participation_at.replace(tzinfo=timezone.utc)

        rest_until = last_participation_at + timedelta(days=int(self.REST_COOLDOWN_DAYS))
        return datetime.now(timezone.utc) < rest_until

    @staticmethod
    def _build_default_resolution(flag_key: str, default_value):
        return {
            "flag_key": flag_key,
            "value": default_value,
            "experiment_id": None,
            "variant_name": None,
        }

    @staticmethod
    def _select_variant_by_bucket(bucket: float, variants: list):
        if not variants:
            return None

        accumulated = 0.0
        for variant in variants:
            accumulated += variant.weight
            if bucket < accumulated:
                return variant

        return variants[-1]

    @staticmethod
    def _is_targeting_match(rule: str | None, subject_attributes: dict | None) -> bool:
        if not rule:
            return True

        attributes = subject_attributes or {}

        ast, errors = parse_and_validate_or_none(rule)
        if errors or ast is None:
            return False

        return bool(evaluate_ast(ast, attributes))

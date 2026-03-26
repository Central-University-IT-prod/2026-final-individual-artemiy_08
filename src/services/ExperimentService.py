from exceptions import NotFoundError, ConflictError, ForbiddenError, BadRequestError, ValidationError
from repositories.ExperimentRepository import ExperimentRepository
from repositories.FeatureFlagRepository import FeatureFlagRepository
from repositories.VariantRepository import VariantRepository
from repositories.GuardrailRepository import GuardrailRepository
from repositories.ReviewHistoryRepository import ReviewHistoryRepository
from repositories.UserRepository import UserRepository
from models.db import Experiment
from core.type_deserialize_value import deserialize_value


class ExperimentService:
    def __init__(
            self,
            experiment_repo: ExperimentRepository,
            feature_flag_repo: FeatureFlagRepository,
            variant_repo: VariantRepository,
            guardrail_repo: GuardrailRepository,
            review_history_repo: ReviewHistoryRepository,
            user_repo: UserRepository,
    ):
        self.experiment_repo = experiment_repo
        self.feature_flag_repo = feature_flag_repo
        self.variant_repo = variant_repo
        self.guardrail_repo = guardrail_repo
        self.review_history_repo = review_history_repo
        self.user_repo = user_repo

    async def create_experiment(self, body, owner_id: str) -> dict:
        flag = await self._validate_flag(body.flag_key)

        self._validate_variants(body.variants, body.audience_share)
        self._validate_variant_values_by_flag_type(body.variants, flag.type)

        guardrail_metric_keys = [guardrail.metric_key for guardrail in body.guardrails]

        experiment = await self.experiment_repo.create_experiment(
            flag_key=body.flag_key,
            name=body.name,
            priority=body.priority,
            audience_share=body.audience_share,
            targeting_rule=body.targeting_rule,
            primary_metric_key=body.primary_metric_key,
            metric_keys=body.metric_keys,
            guardrail_metric_keys=guardrail_metric_keys,
            owner_id=owner_id,
            status="draft",
            version=1,
        )

        variants = await self.variant_repo.create_many(str(experiment.uuid), body.variants)
        guardrails = await self.guardrail_repo.create_many(str(experiment.uuid), body.guardrails)

        return self._serialize_experiment(experiment, flag.type, variants, guardrails)

    async def list_experiments(self, size: int, page: int) -> tuple[list[dict], int]:
        experiments, total = await self.experiment_repo.list_experiments(size, page)

        items = []
        for experiment in experiments:
            items.append(await self.get_experiment(str(experiment.uuid)))

        return items, total

    async def get_experiment(self, experiment_id: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        flag = await self.feature_flag_repo.get_by_id(experiment.flag_id)

        variants = await self.variant_repo.list_by_experiment(experiment_id)
        guardrails = await self.guardrail_repo.list_by_experiment(experiment_id)

        return self._serialize_experiment(experiment, flag.type, variants, guardrails)

    async def update_experiment(self, experiment_id: str, body) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status != "draft":
            raise ConflictError("Only draft experiments can be updated", {"status": experiment.status})

        flag = await self._validate_flag(str(experiment.flag_id))
        self._validate_variants(body.variants, body.audience_share)
        self._validate_variant_values_by_flag_type(body.variants, flag.type)

        experiment = await self.experiment_repo.update_experiment(experiment, body.name, body.priority, body.audience_share,
                                                                  body.targeting_rule, body.primary_metric_key,
                                                                  body.metric_keys, body.guardrails)

        await self.variant_repo.delete_by_experiment(experiment_id)
        variants = await self.variant_repo.create_many(experiment_id, body.variants)

        await self.guardrail_repo.delete_by_experiment(experiment_id)
        guardrails = await self.guardrail_repo.create_many(experiment_id, body.guardrails)

        return self._serialize_experiment(experiment, flag.type, variants, guardrails)

    async def submit_for_review(self, experiment_id: str, user_id: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status != "draft":
            raise ConflictError("Only draft experiments can be submitted for review", {"status": experiment.status})

        if str(experiment.owner_id) != user_id:
            raise ForbiddenError("Only owner or admin can submit experiment for review", {})

        await self.experiment_repo.update_status(experiment, "in_review")
        await self.review_history_repo.create(experiment_id, user_id, "submit", "")
        return await self.get_experiment(experiment_id)

    async def approve_experiment(self, experiment_id: str, user_id: str, user_role: str, comment: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status != "in_review":
            raise ConflictError("Only in_review experiments can be approved", {"status": experiment.status})

        approver_ids, threshold = await self._get_approver_policy(str(experiment.owner_id))
        if user_id not in approver_ids:
            raise ForbiddenError("User is not allowed to approve this experiment", {})

        if await self.review_history_repo.has_reviewer_decision_in_current_round(experiment_id, user_id):
            return await self.get_experiment(experiment_id)

        await self.review_history_repo.create(experiment_id, user_id, "approve", comment)

        approvals_count = await self.review_history_repo.count_distinct_approvals_in_current_round(experiment_id)
        if approvals_count >= threshold:
            await self.experiment_repo.update_status(experiment, "approved")

        return await self.get_experiment(experiment_id)

    async def reject_experiment(self, experiment_id: str, user_id: str, user_role: str, comment: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status != "in_review":
            raise ConflictError("Only in_review experiments can be rejected", {"status": experiment.status})

        approver_ids, _threshold = await self._get_approver_policy(str(experiment.owner_id))
        if user_id not in approver_ids:
            raise ForbiddenError("User is not allowed to reject this experiment", {})

        if await self.review_history_repo.has_reviewer_decision_in_current_round(experiment_id, user_id):
            return await self.get_experiment(experiment_id)

        await self.review_history_repo.create(experiment_id, user_id, "reject", comment)
        await self.experiment_repo.update_status(experiment, "rejected")

        return await self.get_experiment(experiment_id)

    async def reset_rejected_to_draft(self, experiment_id: str, user_id: str, user_role: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status != "rejected":
            raise ConflictError("Only rejected experiments can be reset to draft", {"status": experiment.status})

        if str(experiment.owner_id) != user_id and user_role != "ADMIN":
            raise ForbiddenError("Only owner or admin can reset rejected experiment to draft", {})

        await self.experiment_repo.update_status(experiment, "draft")
        await self.review_history_repo.create(experiment_id, user_id, "reset_to_draft", "")

        return await self.get_experiment(experiment_id)

    async def start_experiment(self, experiment_id: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status != "approved":
            raise ConflictError("Only approved experiments can be started", {"status": experiment.status})

        has_active_for_flag = await self.experiment_repo.has_active_experiment_for_flag_excluding(
            str(experiment.flag_id),
            experiment_id,
        )
        if has_active_for_flag:
            raise ConflictError("Another active experiment already exists for this flag", {"flag_key": str(experiment.flag_id)})

        await self.experiment_repo.update_status(experiment, "running")
        return await self.get_experiment(experiment_id)

    async def pause_experiment(self, experiment_id: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status != "running":
            raise ConflictError("Only running experiments can be paused", {"status": experiment.status})

        await self.experiment_repo.update_status(experiment, "paused")
        return await self.get_experiment(experiment_id)

    async def resume_experiment(self, experiment_id: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status != "paused":
            raise ConflictError("Only paused experiments can be resumed", {"status": experiment.status})

        has_active_for_flag = await self.experiment_repo.has_active_experiment_for_flag_excluding(
            str(experiment.flag_id),
            experiment_id,
        )
        if has_active_for_flag:
            raise ConflictError("Another active experiment already exists for this flag", {"flag_key": str(experiment.flag_id)})

        await self.experiment_repo.update_status(experiment, "running")
        return await self.get_experiment(experiment_id)

    async def complete_experiment(self, experiment_id: str, outcome: str, comment: str, user_id: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status not in {"running", "paused"}:
            raise ConflictError("Only running or paused experiments can be completed", {"status": experiment.status})

        await self.review_history_repo.create(experiment_id, user_id, f"complete:{outcome}", comment)
        await self.experiment_repo.update_status(experiment, "completed")
        await self.experiment_repo.finish_experiment(experiment, outcome)

        return await self.get_experiment(experiment_id)

    async def archive_experiment(self, experiment_id: str) -> dict:
        experiment = await self._get_experiment_or_404(experiment_id)

        if experiment.status != "completed":
            raise ConflictError("Only completed experiments can be archived", {"status": experiment.status})

        await self.experiment_repo.update_status(experiment, "archived")
        return await self.get_experiment(experiment_id)

    async def _validate_flag(self, flag_key: str):
        flag = await self.feature_flag_repo.get_by_id(flag_key)
        if not flag:
            raise NotFoundError("Flag not found", {"flag_key": flag_key})

        return flag

    async def _get_experiment_or_404(self, experiment_id: str) -> Experiment:
        experiment = await self.experiment_repo.get_by_id(experiment_id)
        if not experiment:
            raise NotFoundError("Experiment not found", {"id": experiment_id})
        return experiment

    async def _get_approver_policy(self, owner_id: str) -> tuple[set[str], int]:
        owner = await self.user_repo.get_user_by_id(owner_id)
        if not owner:
            raise NotFoundError("Experiment owner not found", {"owner_id": owner_id})

        if owner.approver_list:
            approvers = {str(item) for item in owner.approver_list}
            threshold = owner.minimum_approval_threshold or 1
        else:
            fallback = await self.user_repo.list_user_ids_by_roles(["APPROVER", "ADMIN"])
            approvers = set(fallback)
            threshold = 1

        if not approvers:
            raise ConflictError("No approvers configured for experiment owner", {"owner_id": owner_id})

        if threshold > len(approvers):
            raise BadRequestError(
                "Invalid approval threshold for experiment owner",
                {"owner_id": owner_id, "threshold": threshold, "available_approvers": len(approvers)},
            )

        return approvers, threshold

    @staticmethod
    def _validate_variants(variants: list, audience_share: float) -> None:
        controls = [variant for variant in variants if variant.is_control]
        if len(controls) != 1:
            raise ValidationError("Exactly one control variant is required", {})

        variant_names = [variant.name for variant in variants]
        if len(set(variant_names)) != len(variant_names):
            raise ValidationError("Variant names must be unique", {})

        total_weight = sum(variant.weight for variant in variants)
        if abs(total_weight - audience_share) > 1e-9:
            raise ValidationError("Sum of variant weights must equal audience_share", {"total_weight": total_weight, "audience_share": audience_share})

    @staticmethod
    def _validate_variant_values_by_flag_type(variants: list, flag_type: str) -> None:
        for variant in variants:
            value = variant.value

            if flag_type == "string":
                if not isinstance(value, str):
                    raise ValidationError("Variant value must be string", {"name": variant.name})
                continue

            if flag_type == "number":
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValidationError("Variant value must be number", {"name": variant.name})
                continue

            if flag_type == "bool":
                if not isinstance(value, bool):
                    raise ValidationError("Variant value must be bool", {"name": variant.name})
                continue

            raise ValidationError("Unsupported flag type", {"flag_type": flag_type})

    def _serialize_experiment(self, experiment, flag_type: str, variants, guardrails) -> dict:
        return {
            "uuid": str(experiment.uuid),
            "flag_key": str(experiment.flag_id),
            "name": experiment.name,
            "status": experiment.status,
            "version": experiment.version,
            "priority": experiment.priority,
            "audience_share": experiment.audience_share,
            "targeting_rule": experiment.targeting_rule,
            "primary_metric_key": experiment.primary_metric_key,
            "metric_keys": experiment.metric_keys,
            "guardrail_metric_keys": experiment.guardrail_metric_keys,
            "owner_id": experiment.owner_id,
            "result": experiment.result,
            "created_at": experiment.created_at.isoformat() if experiment.created_at else None,
            "updated_at": experiment.updated_at.isoformat() if experiment.updated_at else None,
            "variants": [
                {
                    "uuid": str(variant.uuid),
                    "name": variant.name,
                    "value": deserialize_value(variant.value, flag_type),
                    "weight": variant.weight,
                    "is_control": variant.is_control,
                }
                for variant in variants
            ],
            "guardrails": [guardrail.as_dict for guardrail in guardrails]
        }

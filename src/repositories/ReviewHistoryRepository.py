from models.db.ReviewHistory import ReviewHistory


class ReviewHistoryRepository:
    @staticmethod
    async def list_by_experiment(experiment_id: str) -> list[ReviewHistory]:
        return await ReviewHistory.filter(experiment_id=experiment_id).all().order_by("-created_at")

    @staticmethod
    async def create(
            experiment_id: str,
            reviewer_id: str,
            action: str,
            comment: str,
    ) -> ReviewHistory:
        return await ReviewHistory.create(
            experiment_id=experiment_id,
            reviewer_id=reviewer_id,
            action=action,
            comment=comment,
        )

    @staticmethod
    async def has_any_action_by_reviewer(experiment_id: str, reviewer_id: str) -> bool:
        return await ReviewHistory.filter(experiment_id=experiment_id, reviewer_id=reviewer_id).exists()

    @staticmethod
    async def _latest_submit_created_at(experiment_id: str):
        latest_submit = await ReviewHistory.filter(
            experiment_id=experiment_id,
            action="submit",
        ).order_by("-created_at").first()
        return latest_submit.created_at if latest_submit else None

    @staticmethod
    async def has_reviewer_decision_in_current_round(experiment_id: str, reviewer_id: str) -> bool:
        latest_submit_at = await ReviewHistoryRepository._latest_submit_created_at(experiment_id)

        filters = {
            "experiment_id": experiment_id,
            "reviewer_id": reviewer_id,
            "action__in": ["approve", "reject"],
        }
        if latest_submit_at is not None:
            filters["created_at__gte"] = latest_submit_at

        return await ReviewHistory.filter(**filters).exists()

    @staticmethod
    async def count_distinct_approvals(experiment_id: str) -> int:
        count_approvals = await ReviewHistory.filter(experiment_id=experiment_id, action="approve").count()
        return count_approvals

    @staticmethod
    async def count_distinct_approvals_in_current_round(experiment_id: str) -> int:
        latest_submit_at = await ReviewHistoryRepository._latest_submit_created_at(experiment_id)

        filters = {
            "experiment_id": experiment_id,
            "action": "approve",
        }
        if latest_submit_at is not None:
            filters["created_at__gte"] = latest_submit_at

        count_approvals = await ReviewHistory.filter(**filters).count()
        return count_approvals

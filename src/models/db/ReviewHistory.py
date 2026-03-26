from tortoise import fields, models


class ReviewHistory(models.Model):
    uuid = fields.UUIDField(pk=True)

    experiment = fields.ForeignKeyField(
        "models.Experiment",
        related_name="review_history",
    )
    reviewer = fields.ForeignKeyField(
        "models.User",
        related_name="review_actions",
    )
    action = fields.CharField(max_length=50, null=False)
    comment = fields.CharField(max_length=2000, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    @property
    def as_dict(self):
        return {
            "id": str(self.uuid),
            "experiment_id": str(self.experiment_id),
            "reviewer_id": str(self.reviewer_id),
            "action": self.action,
            "comment": self.comment,
            "created_at": self.created_at.isoformat(),
        }


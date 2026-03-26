from tortoise import fields, models


class Guardrail(models.Model):
    uuid = fields.UUIDField(pk=True)

    experiment = fields.ForeignKeyField(
        "models.Experiment",
        related_name="guardrails",
    )
    metric_key = fields.CharField(max_length=255, null=False)
    threshold = fields.FloatField(null=False)
    window_minutes = fields.IntField(null=False)
    action = fields.CharField(max_length=50, null=False)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    @property
    def as_dict(self):
        return {
            "uuid": str(self.uuid),
            "experiment_id": str(self.experiment_id),
            "metric_key": self.metric_key,
            "threshold": self.threshold,
            "window_minutes": self.window_minutes,
            "action": self.action,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

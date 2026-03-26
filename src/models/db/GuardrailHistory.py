from tortoise import fields, models


class GuardrailHistory(models.Model):
    uuid = fields.UUIDField(pk=True)

    guardrail = fields.ForeignKeyField(
        "models.Guardrail",
        related_name="history",
        null=True,
    )
    experiment = fields.ForeignKeyField(
        "models.Experiment",
        related_name="guardrail_history",
    )
    metric_key = fields.CharField(max_length=255, null=False)
    threshold = fields.FloatField(null=False)
    window_minutes = fields.IntField(null=False)
    action = fields.CharField(max_length=50, null=False)
    metric_value = fields.FloatField(null=False)
    triggered_at = fields.DatetimeField(null=False)

    @property
    def as_dict(self):
        return {
            "id": str(self.uuid),
            "guardrail_id": str(self.guardrail_id) if self.guardrail_id else None,
            "experiment_id": str(self.experiment_id),
            "metric_key": self.metric_key,
            "threshold": self.threshold,
            "window_minutes": self.window_minutes,
            "action": self.action,
            "metric_value": self.metric_value,
            "triggered_at": self.triggered_at.isoformat(),
        }

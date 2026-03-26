from tortoise import fields, models


class Experiment(models.Model):
    uuid = fields.UUIDField(pk=True)

    flag = fields.ForeignKeyField("models.FeatureFlag", related_name="experiments", to_field="key")
    name = fields.CharField(max_length=255, null=False)

    status = fields.CharField(max_length=50, null=False, default="draft")
    version = fields.IntField(null=False)
    priority = fields.IntField(null=False, default=100)
    audience_share = fields.FloatField(null=False)

    targeting_rule = fields.CharField(max_length=2000, null=True)
    primary_metric_key = fields.CharField(max_length=255, null=False)
    metric_keys = fields.JSONField(null=False)
    guardrail_metric_keys = fields.JSONField(null=False)
    owner_id = fields.CharField(max_length=255, null=False)
    result = fields.CharField(max_length=255, null=True)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    @property
    def as_dict(self):
        return {
            "uuid": str(self.uuid),
            "flag_key": self.flag_id,
            "name": self.name,
            "status": self.status,
            "version": self.version,
            "priority": self.priority,
            "audience_share": self.audience_share,
            "targeting_rule": self.targeting_rule,
            "primary_metric_key": self.primary_metric_key,
            "metric_keys": self.metric_keys,
            "guardrail_metric_keys": self.guardrail_metric_keys,
            "owner_id": self.owner_id,
            "guardrail_history": self.guardrail_history,
            "result": self.result,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    class Meta:
        indexes = ("flag", "status")

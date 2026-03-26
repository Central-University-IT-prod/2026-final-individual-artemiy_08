from tortoise import fields, models


class Decision(models.Model):
    decision_id = fields.CharField(max_length=255, pk=True)

    subject_id = fields.CharField(max_length=255, null=False)
    request_id = fields.CharField(max_length=255, null=True)
    request_hash = fields.CharField(max_length=64, null=True)
    flag_key = fields.CharField(max_length=255, null=False)
    value = fields.CharField(max_length=500, null=False)
    experiment_id = fields.CharField(max_length=255, null=True)
    variant_name = fields.CharField(max_length=255, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    @property
    def as_dict(self):
        return {
            "decision_id": self.decision_id,
            "subject_id": self.subject_id,
            "request_id": self.request_id,
            "flag_key": self.flag_key,
            "value": self.value,
            "experiment_id": self.experiment_id,
            "variant_name": self.variant_name,
        }

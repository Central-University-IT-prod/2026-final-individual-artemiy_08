from tortoise import fields, models


class Variant(models.Model):
    uuid = fields.UUIDField(pk=True)

    experiment = fields.ForeignKeyField(
        "models.Experiment",
        related_name="variants",
        on_delete=fields.CASCADE,
    )

    name = fields.CharField(max_length=255, null=False)
    value = fields.CharField(max_length=500, null=False)
    weight = fields.FloatField(null=False)
    is_control = fields.BooleanField(null=False)

    @property
    def as_dict(self):
        return {
            "id": str(self.uuid),
            "name": self.name,
            "experiment_id": str(self.experiment_id),
            "value": self.value,
            "weight": self.weight,
            "is_control": self.is_control
        }

from tortoise import fields, models


class Event(models.Model):
    event_id = fields.CharField(max_length=255, pk=True)

    decision_id = fields.CharField(max_length=255, null=False)
    type = fields.ForeignKeyField(
        "models.EventType",
        related_name="events",
        to_field="key",
    )
    timestamp = fields.DatetimeField(null=False)
    properties = fields.JSONField(null=True)

    @property
    def as_dict(self):
        return {
            "event_id": self.event_id,
            "decision_id": self.decision_id,
            "type_key": self.type_id,
            "timestamp": self.timestamp.isoformat(),
            "properties": self.properties,
        }

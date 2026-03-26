from tortoise import fields, models

VALID_AGGREGATIONS = frozenset({
    "count",
    "unique_subjects",
    "conversion_rate",
    "error_rate",
    "sum_value",
    "avg_value",
    "p50_value",
    "p95_value",
    "min_value",
    "max_value",
})


class Metric(models.Model):
    key = fields.CharField(max_length=255, pk=True)
    name = fields.CharField(max_length=255, null=False)
    description = fields.CharField(max_length=1000, null=True)
    
    event_type = fields.ForeignKeyField(
        "models.EventType",
        related_name="metrics",
        to_field="key",
    )
    aggregation = fields.CharField(max_length=50, null=False)
    value_field = fields.CharField(max_length=255, null=True)

    is_archived = fields.BooleanField(default=False, null=False)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    @property
    def as_dict(self) -> dict:
        return {
            "key": self.key,
            "name": self.name,
            "description": self.description,
            "event_type_key": self.event_type_id,
            "aggregation": self.aggregation,
            "value_field": self.value_field,
            "is_archived": self.is_archived,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

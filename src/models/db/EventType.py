from tortoise import fields, models


class EventType(models.Model):
    key = fields.CharField(max_length=255, pk=True)
    name = fields.CharField(max_length=255, null=False)
    required_fields = fields.JSONField(null=False)
    validation_rules = fields.CharField(max_length=2000, null=True)
    requires_exposure = fields.BooleanField(null=False)
    is_exposure = fields.BooleanField(null=False, default=False)
    is_archived = fields.BooleanField(default=False, null=False)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    @property
    def as_dict(self):
        return {
            "key": self.key,
            "name": self.name,
            "required_fields": self.required_fields,
            "validation_rules": self.validation_rules,
            "requires_exposure": self.requires_exposure,
            "is_exposure": self.is_exposure,
            "is_archived": self.is_archived,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

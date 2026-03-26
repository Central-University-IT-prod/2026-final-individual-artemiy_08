from tortoise import fields, models
from core.type_deserialize_value import deserialize_value


class FeatureFlag(models.Model):
    key = fields.CharField(max_length=255, pk=True, unique=True)
    default = fields.CharField(max_length=2000, null=False)
    type = fields.CharField(max_length=500, null=False)

    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    @property
    def as_dict(self):
        return {
            "key": str(self.key),
            "default": deserialize_value(self.default, self.type),
            "type": self.type,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

from tortoise import fields, models


class User(models.Model):
    uuid = fields.UUIDField(pk=True)

    email = fields.CharField(max_length=254, unique=True, null=False)
    full_name = fields.CharField(max_length=200, null=False)
    password = fields.CharField(max_length=72, null=False)
    role = fields.CharField(max_length=32, null=False)

    approver_list = fields.JSONField(null=True)
    minimum_approval_threshold = fields.IntField(null=True)

    is_active = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    @property
    def as_dict(self):
        return {
            "uuid": str(self.uuid),
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "approver_list": self.approver_list,
            "minimum_approval_threshold": self.minimum_approval_threshold,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

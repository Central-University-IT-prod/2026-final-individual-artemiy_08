from typing import Optional
from enum import Enum
import re

from pydantic import AliasChoices, BaseModel, EmailStr, Field, ValidationInfo, field_validator

class UserRole(str, Enum):
    admin = "ADMIN"
    experimenter = "EXPERIMENTER"
    approver = "APPROVER"
    viewer = "VIEWER"


class CreateUserRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    full_name: str = Field(
        ...,
        min_length=2,
        max_length=200,
        validation_alias=AliasChoices("full_name", "fullName"),
    )
    role: UserRole = Field(...)
    approver_list: Optional[list[str]] = Field(
        None,
        validation_alias=AliasChoices("approver_list", "approverList"),
    )
    minimum_approval_threshold: Optional[int] = Field(
        None,
        ge=1,
        validation_alias=AliasChoices("minimum_approval_threshold", "minimumApprovalThreshold"),
    )

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str):
        if not re.search(r"[A-Za-z]", value):
            raise ValueError("Password must contain at least one letter")
        if not re.search(r"\d", value):
            raise ValueError("Password must contain at least one number")
        return value

    @field_validator("approver_list")
    @classmethod
    def validate_approver_list(cls, v: Optional[list[str]], info: ValidationInfo) -> Optional[list[str]]:
        role = info.data.get("role")
        if role == UserRole.experimenter and v is not None and len(v) == 0:
            raise ValueError("Список аппруверов не может быть пустым")
        return v

    @field_validator("minimum_approval_threshold")
    @classmethod
    def validate_minimum_approval_threshold(cls, v: Optional[int], info: ValidationInfo) -> Optional[int]:
        role = info.data.get("role")
        approver_list = info.data.get("approver_list")

        if role != UserRole.experimenter:
            return v

        if approver_list is None:
            if v is not None:
                raise ValueError("Нельзя задавать minimum_approval_threshold без approver_list")
            return v

        if v is None:
            return v

        if len(approver_list) == 0:
            # дублируем проверку, чтобы ошибка приходила и на это поле тоже
            raise ValueError("Список аппруверов не может быть пустым")

        if v > len(approver_list):
            raise ValueError("minimum_approval_threshold не может быть больше размера approver_list")

        return v

from enum import Enum
from pydantic import BaseModel, Field, ValidationInfo, field_validator


class GuardrailAction(str, Enum):
    pause = "pause"
    rollback = "rollback"


class VariantInput(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    value: str | float | int | bool = Field(...)
    weight: float = Field(..., gt=0)
    is_control: bool = Field(...)


class GuardrailInput(BaseModel):
    metric_key: str = Field(..., min_length=1, max_length=255)
    threshold: float = Field(..., ge=0)
    window_minutes: int = Field(..., ge=1)
    action: GuardrailAction = Field(...)


class UpdateExperimentRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    priority: int = Field(100, ge=1, le=1000)
    audience_share: float = Field(..., gt=0, le=1)
    targeting_rule: str | None = Field(default=None, max_length=2000)
    primary_metric_key: str = Field(..., min_length=1, max_length=255)
    metric_keys: list[str] = Field(..., min_length=1)
    variants: list[VariantInput] = Field(..., min_length=1)
    guardrails: list[GuardrailInput] = Field(...)

    @field_validator("metric_keys")
    @classmethod
    def validate_primary_metric_in_metric_keys(cls, value: list[str] | None, info: ValidationInfo):
        primary_metric_key = info.data.get("primary_metric_key")
        if value is None or primary_metric_key is None:
            return value

        if primary_metric_key not in value:
            raise ValueError("primary_metric_key must be included in metric_keys")

        return value
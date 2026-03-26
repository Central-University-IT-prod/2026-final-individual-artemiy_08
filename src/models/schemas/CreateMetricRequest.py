from pydantic import BaseModel, ValidationInfo, field_validator

from models.db.Metric import VALID_AGGREGATIONS


class CreateMetricRequest(BaseModel):
    key: str
    name: str
    description: str | None = None
    event_type_key: str
    aggregation: str
    value_field: str | None = None

    @field_validator("aggregation")
    @classmethod
    def validate_aggregation(cls, v: str, info: ValidationInfo) -> str:
        if v not in VALID_AGGREGATIONS:
            raise ValueError(
                f"Invalid aggregation '{v}'. Allowed: {sorted(VALID_AGGREGATIONS)}"
            )
        if v in ("sum_value", "avg_value", "p50_value", "p95_value", "min_value", "max_value"):
            if not info.data.get("value_field"):
                raise ValueError("value_field is required for aggregation requiring values")
        return v

    @field_validator("value_field")
    @classmethod
    def validate_value_field_required(cls, v: str | None, info: ValidationInfo) -> str | None:
        aggregation = info.data.get("aggregation")
        if aggregation in ("sum_value", "avg_value", "p50_value", "p95_value", "min_value", "max_value") and not v:
            raise ValueError("value_field is required for aggregation requiring values")
        return v

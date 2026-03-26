from enum import Enum

from pydantic import BaseModel, Field, ValidationInfo, field_validator


class FeatureFlagType(str, Enum):
    string = "string"
    number = "number"
    bool = "bool"


class CreateFlagRequest(BaseModel):
    key: str = Field(..., min_length=1, max_length=255)
    type: FeatureFlagType = Field(...)
    default: str | float | int | bool = Field(...)

    @field_validator("default")
    @classmethod
    def validate_default_by_type(cls, value, info: ValidationInfo):
        flag_type = info.data.get("type")

        if flag_type == FeatureFlagType.string and not isinstance(value, str):
            raise ValueError("default must be string for type=string")

        if flag_type == FeatureFlagType.number and not isinstance(value, (int, float)):
            raise ValueError("default must be number for type=number")

        if flag_type == FeatureFlagType.bool and not isinstance(value, bool):
            raise ValueError("default must be bool for type=bool")

        return value

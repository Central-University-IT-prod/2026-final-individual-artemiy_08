from pydantic import BaseModel, Field


class UpdateEventTypeRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    required_fields: list[str] | None = Field(default=None)
    validation_rules: str | None = Field(default=None, max_length=2000)
    requires_exposure: bool | None = Field(default=None)
    is_exposure: bool | None = Field(default=None)

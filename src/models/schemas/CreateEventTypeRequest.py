from pydantic import BaseModel, Field


class CreateEventTypeRequest(BaseModel):
    key: str = Field(..., min_length=1, max_length=255)
    name: str = Field(..., min_length=1, max_length=255)
    required_fields: list[str] = Field(default_factory=list)
    validation_rules: str | None = Field(default=None, max_length=2000)
    requires_exposure: bool = Field(default=False)
    is_exposure: bool = Field(default=False)

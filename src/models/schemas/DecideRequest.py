from pydantic import BaseModel, Field


class DecideRequest(BaseModel):
    subject_id: str = Field(..., min_length=1, max_length=255)
    subject_attributes: dict = Field(default_factory=dict)
    flag_keys: list[str] = Field(..., min_length=1)
    request_id: str | None = Field(default=None, max_length=255)

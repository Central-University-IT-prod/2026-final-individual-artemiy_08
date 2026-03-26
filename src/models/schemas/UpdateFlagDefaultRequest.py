from pydantic import BaseModel, Field


class UpdateFlagDefaultRequest(BaseModel):
    default: str | float | int | bool = Field(...)

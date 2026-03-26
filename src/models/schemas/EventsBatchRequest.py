from pydantic import BaseModel, Field


class EventsBatchRequest(BaseModel):
    events: list[dict] = Field(..., min_length=1)

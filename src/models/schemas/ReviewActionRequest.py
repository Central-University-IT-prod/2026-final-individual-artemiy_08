from pydantic import BaseModel, Field


class ReviewActionRequest(BaseModel):
    comment: str = Field(..., min_length=1, max_length=2000)

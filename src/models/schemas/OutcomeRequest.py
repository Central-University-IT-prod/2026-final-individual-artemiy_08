from enum import Enum
from pydantic import BaseModel, Field


class ExperimentOutcome(str, Enum):
    rollout = "rollout"
    rollback = "rollback"
    no_effect = "no_effect"


class OutcomeRequest(BaseModel):
    outcome: ExperimentOutcome = Field(...)
    comment: str = Field(..., min_length=1, max_length=2000)

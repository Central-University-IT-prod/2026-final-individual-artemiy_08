from enum import Enum
from pydantic import BaseModel, Field


class GuardrailAction(str, Enum):
    pause = "pause"
    rollback = "rollback"


class CreateGuardrailRequest(BaseModel):
    experiment_id: str = Field(..., min_length=1, description="UUID эксперимента")
    metric_key: str = Field(..., min_length=1, max_length=255, description="Ключ метрики из каталога")
    threshold: float = Field(..., ge=0, description="Порог срабатывания")
    window_minutes: int = Field(..., ge=1, description="Окно наблюдения в минутах")
    action: GuardrailAction = Field(..., description="Действие при срабатывании: pause или rollback")

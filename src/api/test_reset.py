from fastapi import APIRouter, Depends, Request

from core.auth_helper import require_admin
from core.config import ADMIN_EMAIL, TEST_RESET_TOKEN
from exceptions import NotFoundError
from models.db.GuardrailHistory import GuardrailHistory
from models.db.ReviewHistory import ReviewHistory
from models.db.Decision import Decision
from models.db.Event import Event
from models.db.Guardrail import Guardrail
from models.db.Variant import Variant
from models.db.Experiment import Experiment
from models.db.Metric import Metric
from models.db.EventType import EventType
from models.db.FeatureFlag import FeatureFlag
from models.db.User import User

router = APIRouter(prefix="/test", tags=["test"])


@router.post("/reset-db", status_code=204)
async def reset_db(request: Request, user=Depends(require_admin)):
    token = request.headers.get("X-Test-Reset-Token") or ""
    if not TEST_RESET_TOKEN or token != TEST_RESET_TOKEN:
        raise NotFoundError("Not found", {})

    await GuardrailHistory.all().delete()
    await ReviewHistory.all().delete()
    await Decision.all().delete()
    await Event.all().delete()
    await Guardrail.all().delete()
    await Variant.all().delete()
    await Experiment.all().delete()
    await Metric.all().delete()
    await EventType.all().delete()
    await FeatureFlag.all().delete()
    await User.filter(email__not=ADMIN_EMAIL).delete()
    return None

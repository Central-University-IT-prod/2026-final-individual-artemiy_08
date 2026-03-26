from fastapi import FastAPI, Response, status
from contextlib import asynccontextmanager
from models.db.init_tortoise import init, close
from manage import user_repo, password_hasher
from manage import guardrail_checker
from core.config import ADMIN_EMAIL, ADMIN_PASSWORD, ADMIN_FULLNAME, ENABLE_TEST_ENDPOINTS
from core.error_handlers import register_error_handlers
from api.users import router as users_router
from api.flags import router as flags_router
from api.experiments import router as experiments_router
from api.decide import router as decide_router
from api.events import router as events_router
from api.event_types import router as event_types_router
from api.reports import router as reports_router
from api.metrics import router as metrics_router
from api.login import router as login_router
from api.guardrails import router as guardrails_router
from api.test_reset import router as test_reset_router
import uvicorn
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware import Middleware

_is_ready = False
middleware = [
    Middleware(CORSMiddleware, allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"])
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _is_ready

    print("starting up")
    await init()

    if await user_repo.get_user_by_email(ADMIN_EMAIL):
        print("admin user already exists")
    else:
        password = await password_hasher.hash(ADMIN_PASSWORD)
        await user_repo.create_user(ADMIN_EMAIL, password, ADMIN_FULLNAME, "ADMIN")
        print("admin user created")

    guardrail_checker.start()
    _is_ready = True

    yield

    _is_ready = False

    guardrail_checker.stop()
    await close()
    print("shutting down")


app = FastAPI(middleware=middleware, root_path='/api/v1', lifespan=lifespan)

register_error_handlers(app)


app.include_router(users_router)
app.include_router(flags_router)
app.include_router(experiments_router)
app.include_router(decide_router)
app.include_router(events_router)
app.include_router(event_types_router)
app.include_router(reports_router)
app.include_router(metrics_router)
app.include_router(login_router)
app.include_router(guardrails_router)
if ENABLE_TEST_ENDPOINTS:
    app.include_router(test_reset_router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/ready")
def ready(response: Response) -> dict:
    if not _is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "not_ready"}
    return {"status": "ready"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8080)

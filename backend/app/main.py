import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from sqlalchemy import select
from fastapi.middleware.cors import CORSMiddleware
from slowapi.middleware import SlowAPIMiddleware

from app.core._shared_path import setup_shared_path
setup_shared_path()
from _shared.i18n import t
from _shared.i18n_middleware import LocaleMiddleware

from app.api import auth, hospitals, prices, pets, disputes, dashboard
from app.core.database import engine, Base, async_session
from app.core.limiter import limiter
from app.core.middleware import SecurityHeadersMiddleware, RequestLoggingMiddleware
from app.core.logging import setup_logging
from app.config import settings

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.environment == "production" and not settings.secret_key:
        raise RuntimeError("PETTRUST_SECRET_KEY must be set in production")
    if settings.environment == "production" and "sqlite" in settings.database_url:
        raise RuntimeError("PETTRUST_DATABASE_URL must be set to a real database in production")
    if settings.environment == "production" and settings.redis_password == "":
        import logging
        logging.getLogger(__name__).warning("Redis password not set in production. Set PETTRUST_REDIS_PASSWORD")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with async_session() as db:
        if os.getenv("SEED_DEMO_DATA", "1" if settings.environment == "development" else "0") == "1":
            await auth.ensure_demo_user(db)
            if settings.environment == "development":
                import logging as _log
                _log.getLogger(__name__).info(
                    "Demo account: phone=%s password=%s", settings.demo_phone, settings.demo_password
                )
    yield
    await engine.dispose()


app = FastAPI(
    title="PetTrust 宠物医疗透明化平台",
    description="宠物医疗价格搜索、多院比价、争议鉴定、宠物档案、保险对比",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.environment == "development" else None,
    redoc_url="/redoc" if settings.environment == "development" else None,
)
app.state.limiter = limiter
app.add_middleware(LocaleMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

if settings.environment == "development":
    from prometheus_fastapi_instrumentator import Instrumentator
    Instrumentator().instrument(app).expose(app)


@app.middleware("http")
async def add_api_version(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-API-Version"] = "1.0.0"
    return response


from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    first_error = exc.errors()[0] if exc.errors() else {}
    loc = first_error.get("loc", ["body"])
    field = str(loc[-1]) if isinstance(loc[-1], int) else loc[-1]
    msg = first_error.get("msg", "Invalid input")
    return JSONResponse(status_code=422, content={"detail": f"{field}: {msg}"} if field != "body" else {"detail": msg})


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    rid = get_request_id()
    logging.getLogger(__name__).exception("Unhandled error [%s]: %s", rid, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": t("errors.internal"), "request_id": rid},
    )


app.include_router(auth.router)
app.include_router(hospitals.router)
app.include_router(prices.router)
app.include_router(pets.router)
app.include_router(disputes.router)
app.include_router(dashboard.router)


@app.get("/health")
async def health():
    try:
        async with async_session() as s:
            await s.execute(select(1))
        db_status = "ok"
    except Exception:
        db_status = "error"
    return {"status": "ok", "database": db_status, "version": "1.0.0"}


if settings.environment == "development":

    @app.get("/health/ai")
    async def health_ai():
        return {"ai_available": bool(os.getenv("DASHSCOPE_API_KEY"))}

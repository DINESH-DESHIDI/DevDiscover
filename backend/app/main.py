"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import collection, health, issues, problems, repositories
from app.config import get_logger, get_settings, setup_logging
from app.services.weaviate_service import get_weaviate_service
from app.workers.scheduler import get_scheduler

settings = get_settings()
setup_logging(settings.log_level)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    missing = settings.missing_credentials()
    if missing:
        logger.warning("Missing recommended credentials in .env: %s", ", ".join(missing))

    weaviate_service = get_weaviate_service()
    if weaviate_service.is_configured:
        try:
            weaviate_service.connect()
            weaviate_service.ensure_collections()
        except Exception as exc:
            logger.error("Weaviate Cloud startup initialization failed: %s", exc)

    scheduler = get_scheduler()
    scheduler.start()
    yield
    scheduler.stop()
    weaviate_service.close()
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Backend API for the Student Developer Discovery Platform.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-Admin-Key"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"error": "validation_error", "detail": exc.errors()},
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "internal_server_error", "detail": "An unexpected error occurred."},
        )

    app.include_router(health.router)
    app.include_router(problems.router)
    app.include_router(repositories.router)
    app.include_router(issues.router)
    app.include_router(collection.router)

    return app


app = create_app()

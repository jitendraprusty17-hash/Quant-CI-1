import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from backend.app.api.collections import router as collections_router
from backend.app.api.evaluation import router as evaluation_router
from backend.app.api.health import router as health_router
from backend.app.api.history_preview import router as history_preview_router
from backend.app.api.intelligence import router as intelligence_router
from backend.app.api.oauth import router as oauth_router
from backend.app.api.optimization import router as optimization_router
from backend.app.api.project_review import router as project_review_router
from backend.app.api.repositories import router as repositories_router
from backend.app.api.source_jobs import router as source_jobs_router
from backend.app.api.static_analysis import router as static_analysis_router
from backend.app.api.test_discovery import router as test_discovery_router
from backend.app.api.test_impact import router as test_impact_router
from backend.app.api.uploads import router as uploads_router
from backend.app.api.worker_status import router as worker_status_router
from backend.app.continuous.limits import RepositoryBodyLimit
from backend.app.continuous.source_job_worker import source_job_worker
from backend.app.core.config import Settings, get_settings
from backend.app.database import database_url, postgres_engine
from backend.app.uploads.storage import UploadStore

logger = logging.getLogger("quantci")

BROWSER_POLICY = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "font-src 'self' data:; img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; "
    "frame-ancestors 'none'; frame-src 'none'; form-action 'self'"
)


async def cleanup_worker(store):
    while True:
        await asyncio.sleep(300)
        await asyncio.to_thread(store.cleanup_expired)


def create_app(settings: Settings | None = None) -> FastAPI:
    configuration = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        tasks = []

        if configuration.source_worker_enabled:
            engine = getattr(app.state, "live_engine", None)

            if engine is None:
                url = database_url()

                if not url:
                    raise RuntimeError("Source worker requires PostgreSQL")

                engine = postgres_engine(url)

            tasks.append(
                asyncio.create_task(
                    source_job_worker(
                        engine,
                        app.state.upload_lock,
                        configuration.source_worker_poll_seconds,
                    )
                )
            )

        tasks.append(asyncio.create_task(cleanup_worker(app.state.upload_store)))

        app.state.background_tasks = tasks

        try:
            yield

        finally:
            for task in tasks:
                task.cancel()

            await asyncio.gather(
                *tasks,
                return_exceptions=True,
            )

    app = FastAPI(
        lifespan=lifespan,
        title=configuration.app_name,
        version=configuration.app_version,
        docs_url=("/docs" if configuration.environment != "production" else None),
        redoc_url=None,
        openapi_url=(
            "/openapi.json" if configuration.environment != "production" else None
        ),
    )

    app.state.settings = configuration
    app.state.upload_lock = asyncio.Lock()
    app.state.workflow_scan_lock = asyncio.Lock()
    app.state.review_lock = asyncio.Lock()
    app.state.upload_store = UploadStore()

    app.add_middleware(RepositoryBodyLimit)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(configuration.cors_origins),
        allow_methods=[
            "GET",
            "POST",
            "PATCH",
            "DELETE",
            "OPTIONS",
        ],
        allow_headers=[
            "Content-Type",
            "Authorization",
            "X-Upload-Token",
            "X-Filename",
        ],
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = uuid4().hex
        started = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception as exc:  # noqa: BLE001
            logger.error(
                json.dumps(
                    {
                        "event": "request_failed",
                        "request_id": request_id,
                        "error_type": type(exc).__name__,
                    }
                )
            )

            response = JSONResponse(
                status_code=500,
                content={"detail": "An unexpected error occurred"},
            )

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )
        if configuration.environment == "production" or request.url.path not in {
            "/docs",
            "/docs/oauth2-redirect",
            "/redoc",
        }:
            response.headers["Content-Security-Policy"] = BROWSER_POLICY
        response.headers["Cache-Control"] = "no-store"

        logger.info(
            json.dumps(
                {
                    "event": "request_completed",
                    "request_id": request_id,
                    "method": request.method,
                    "path": getattr(request.scope.get("route"), "path", "unmatched"),
                    "status": response.status_code,
                    "duration_ms": round(
                        (time.perf_counter() - started) * 1000,
                        2,
                    ),
                }
            )
        )

        return response

    @app.exception_handler(ValueError)
    async def value_error_handler(
        request: Request,
        exc: ValueError,
    ):
        return JSONResponse(
            status_code=400,
            content={"detail": "Invalid request data"},
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error_handler(
        request: Request,
        exc: SQLAlchemyError,
    ):
        return JSONResponse(
            status_code=503,
            content={"detail": "Repository storage is temporarily unavailable"},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request,
        exc: RequestValidationError,
    ):
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {key: error[key] for key in ("loc", "msg", "type")}
                    for error in exc.errors()
                ]
            },
        )

    app.include_router(source_jobs_router, prefix="/api/v1")

    app.include_router(
        health_router,
        prefix="/api/v1",
    )

    app.include_router(
        worker_status_router,
        prefix="/api/v1",
    )

    app.include_router(
        oauth_router,
        prefix="/api/v1",
    )

    app.include_router(
        uploads_router,
        prefix="/api/v1",
    )

    app.include_router(
        intelligence_router,
        prefix="/api/v1",
    )

    app.include_router(
        project_review_router,
        prefix="/api/v1",
    )

    app.include_router(
        static_analysis_router,
        prefix="/api/v1",
    )

    app.include_router(
        test_discovery_router,
        prefix="/api/v1",
    )

    app.include_router(
        test_impact_router,
        prefix="/api/v1",
    )

    app.include_router(
        evaluation_router,
        prefix="/api/v1",
    )

    app.include_router(
        optimization_router,
    )

    app.include_router(
        history_preview_router,
        prefix="/api/v1",
    )

    app.include_router(
        repositories_router,
        prefix="/api/v1",
    )

    app.include_router(
        collections_router,
        prefix="/api/v1",
    )

    frontend = Path(__file__).resolve().parents[2] / "frontend/dist"

    if (frontend / "index.html").is_file():
        app.mount(
            "/assets",
            StaticFiles(directory=frontend / "assets"),
            name="assets",
        )

        if (frontend / "build.json").is_file():

            @app.get(
                "/build.json",
                include_in_schema=False,
            )
            def frontend_build():
                return FileResponse(frontend / "build.json")

        @app.get(
            "/",
            include_in_schema=False,
        )
        @app.get(
            "/app",
            include_in_schema=False,
        )
        @app.get(
            "/app/{page:path}",
            include_in_schema=False,
        )
        def frontend_page():
            return FileResponse(frontend / "index.html")

    return app


app = create_app()

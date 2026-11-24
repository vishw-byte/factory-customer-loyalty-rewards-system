from contextlib import asynccontextmanager
import logging
import time
import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.api.v1.router import api_router
from app.db.session import dispose_engine

logger = logging.getLogger("app.observability")


class RequestObservabilityMiddleware(BaseHTTPMiddleware):
    """
    Production Observability Middleware:
    - Attaches a unique X-Request-ID (UUIDv4) to request state and response headers.
    - Measures request duration and attaches X-Process-Time (ms).
    - Emits structured access logs without logging sensitive headers, payloads, or credentials.
    """

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.perf_counter()

        response = await call_next(request)

        process_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time_ms}ms"

        logger.info(
            f"req_id={request_id} method={request.method} path={request.url.path} "
            f"status={response.status_code} latency={process_time_ms}ms"
        )
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager handling startup and shutdown events."""
    # Startup phase
    yield
    # Shutdown phase: clean connection disposal
    await dispose_engine()


def create_application() -> FastAPI:
    """Factory function for FastAPI application."""
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version="1.0.0",
        openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
        docs_url=f"{settings.API_V1_PREFIX}/docs",
        redoc_url=f"{settings.API_V1_PREFIX}/redoc",
        lifespan=lifespan,
    )

    # Add Observability Middleware (Request ID & Latency Timing)
    application.add_middleware(RequestObservabilityMiddleware)

    # Configure CORS
    if settings.BACKEND_CORS_ORIGINS:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=settings.BACKEND_CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # Root health-check endpoint
    @application.get("/health", tags=["Health"])
    async def root_health():
        return {"status": "ok", "app": settings.PROJECT_NAME}

    # Include API v1 router
    application.include_router(api_router, prefix=settings.API_V1_PREFIX)

    return application


app = create_application()

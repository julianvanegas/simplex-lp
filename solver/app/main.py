"""API REST de SimpleX LP: composición de las capas.

Ejecutar desde la carpeta `solver/` (lee la configuración de `.env`):

    uvicorn app.main:app --reload --port 8000 --env-file .env

Capas (cada una solo depende de las de abajo):

- `api/`: rutas HTTP, documentación OpenAPI, control de tráfico y mensajes de error en español.
- `services/`: casos de uso; unen el dominio con el contrato.
- `mappers/` y `schemas/`: traducción entre el dominio y el contrato JSON.
- `domain/`: matemática exacta del método; no importa nada fuera de su paquete.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from .api.docs import DESCRIPTION, TAGS
from .api.errors import internal_error_handler, solve_failed_handler, validation_error_handler
from .api.routes import router
from .api.traffic import RATE_LIMIT_HEADERS, ConcurrencyLimit, RateLimit, RequestGuard, SlidingWindowLimiter
from .config import Settings
from .services.solve_service import SolveFailed

LIMITED_PATHS = ("/api/solve",)
"""Rutas que hacen cálculo: las únicas con límite de solicitudes y de concurrencia."""


def build_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    app = FastAPI(
        title="SimpleX LP · Solver",
        description=DESCRIPTION,
        version="1.0.0",
        openapi_tags=TAGS,
        docs_url="/docs" if settings.enable_docs else None,
        redoc_url="/redoc" if settings.enable_docs else None,
        openapi_url="/openapi.json" if settings.enable_docs else None,
    )
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(SolveFailed, solve_failed_handler)
    app.add_exception_handler(Exception, internal_error_handler)
    app.include_router(router)

    # Starlette envuelve en orden inverso: el último middleware agregado es el más externo.
    # CORS va por fuera para que también los 413/415/429/503 lleguen al navegador con sus encabezados.
    app.add_middleware(ConcurrencyLimit, max_concurrent=settings.max_concurrent_requests, paths=LIMITED_PATHS)
    app.add_middleware(
        RateLimit,
        limiter=SlidingWindowLimiter(settings.rate_limit_requests, settings.rate_limit_window_seconds),
        paths=LIMITED_PATHS,
        trusted_proxy_hops=settings.trusted_proxy_hops,
    )
    app.add_middleware(RequestGuard, max_body_bytes=settings.max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_origin_regex=settings.allowed_origin_regex,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=list(RATE_LIMIT_HEADERS),
        max_age=600,
    )
    return app


app = build_app()

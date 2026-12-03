"""Punto de entrada: arma el servicio uniendo las capas (raíz de composición).

Ejecutar desde la carpeta `ai-assistant/` (lee AI_API_KEY y el resto de `.env`):

    uvicorn app.main:build_app --factory --reload --port 8001 --env-file .env
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.docs import DESCRIPTION, TAGS
from .api.errors import register_error_handlers
from .api.routes import build_router
from .api.traffic import RATE_LIMIT_HEADERS, ConcurrencyLimit, RateLimit, RequestGuard, SlidingWindowLimiter
from .application.answers import AnswerInterpreter, ModelAnswerInterpreter, NoAnswerInterpreter
from .application.ports import LanguageModel
from .application.questions import (FallbackQuestionWriter, ModelQuestionWriter, QuestionWriter,
                                    TemplateQuestionWriter)
from .application.use_cases import CompleteProblem, FormulateProblem
from .config import Settings
from .infrastructure.groq_model import GroqModel

logging.basicConfig(level=logging.INFO)

MODEL_PATHS = ("/api/formulate", "/api/complete")
"""Rutas que llaman al modelo: las únicas con límite de solicitudes y de concurrencia."""


def create_app(settings: Settings, formulation_model: LanguageModel, questions: QuestionWriter,
               interpreter: AnswerInterpreter) -> FastAPI:
    docs = settings.enable_docs
    app = FastAPI(title="SimpleX LP · Asistente IA", description=DESCRIPTION, version="1.0.0", openapi_tags=TAGS,
                  docs_url="/docs" if docs else None, redoc_url="/redoc" if docs else None,
                  openapi_url="/openapi.json" if docs else None)
    register_error_handlers(app)
    app.include_router(build_router(FormulateProblem(formulation_model, questions),
                                    CompleteProblem(questions, interpreter, settings.max_rounds)))

    # Starlette envuelve en orden inverso: el último middleware agregado es el más externo.
    # CORS va por fuera para que también los 413/415/429/503 lleguen al navegador con sus encabezados.
    app.add_middleware(ConcurrencyLimit, max_concurrent=settings.max_concurrent_requests, paths=MODEL_PATHS)
    app.add_middleware(RateLimit, paths=MODEL_PATHS, trusted_proxy_hops=settings.trusted_proxy_hops,
                       limiter=SlidingWindowLimiter(settings.rate_limit_requests, settings.rate_limit_window_seconds))
    app.add_middleware(RequestGuard, max_body_bytes=settings.max_body_bytes)
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.allowed_origins),
                       allow_origin_regex=settings.allowed_origin_regex,
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
                       expose_headers=list(RATE_LIMIT_HEADERS), max_age=600)
    return app


def build_app() -> FastAPI:
    """Fábrica que usa uvicorn: lee la configuración y conecta los modelos de Groq."""
    settings = Settings.from_env()
    small_model = _small_model(settings)
    questions = _question_writer(small_model)
    interpreter = ModelAnswerInterpreter(small_model) if small_model else NoAnswerInterpreter()
    return create_app(settings, _formulation_model(settings), questions, interpreter)


def _formulation_model(settings: Settings) -> GroqModel:
    return GroqModel(api_key=settings.ai_api_key, model=settings.analyzer_model, base_url=settings.ai_base_url,
                     max_completion_tokens=settings.max_completion_tokens, timeout=settings.ai_timeout_seconds,
                     strict=True, reasoning_effort=settings.reasoning_effort)


def _small_model(settings: Settings) -> GroqModel | None:
    """Modelo pequeño para redactar preguntas e interpretar respuestas. None: solo plantillas."""
    if not settings.question_model:
        return None
    return GroqModel(api_key=settings.ai_api_key, model=settings.question_model, base_url=settings.ai_base_url,
                     max_completion_tokens=settings.question_max_tokens, timeout=settings.ai_timeout_seconds,
                     strict=True, reasoning_effort=settings.reasoning_effort)


def _question_writer(small_model: LanguageModel | None) -> QuestionWriter:
    templates = TemplateQuestionWriter()
    return FallbackQuestionWriter(ModelQuestionWriter(small_model), templates) if small_model else templates

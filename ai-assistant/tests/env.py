"""Variables de entorno de las pruebas: las mismas de `.env.example`, con una clave falsa."""

from app.config import Settings

TEST_ENV = {
    "AI_API_KEY": "prueba",
    "ANALYZER_MODEL": "openai/gpt-oss-120b",
    "QUESTION_MODEL": "openai/gpt-oss-20b",
    "REASONING_EFFORT": "low",
    "MAX_COMPLETION_TOKENS": "2000",
    "QUESTION_MAX_TOKENS": "800",
    "AI_BASE_URL": "https://api.groq.com/openai/v1",
    "AI_TIMEOUT_SECONDS": "60",
    "MAX_ROUNDS": "8",
    "ALLOWED_ORIGINS": "http://localhost:3000",
    "ALLOWED_ORIGIN_REGEX": "",
    "ENABLE_DOCS": "true",
    "RATE_LIMIT_REQUESTS": "10",
    "RATE_LIMIT_WINDOW_SECONDS": "60",
    "MAX_CONCURRENT_REQUESTS": "4",
    "MAX_BODY_BYTES": "32768",
    "TRUSTED_PROXY_HOPS": "0",
}


def make_settings(**overrides) -> Settings:
    values = {
        "ai_api_key": "prueba",
        "analyzer_model": "openai/gpt-oss-120b",
        "question_model": "openai/gpt-oss-20b",
        "reasoning_effort": "low",
        "max_completion_tokens": 2000,
        "question_max_tokens": 800,
        "ai_base_url": "https://api.groq.com/openai/v1",
        "ai_timeout_seconds": 60.0,
        "max_rounds": 8,
        "allowed_origins": ("http://localhost:3000",),
        "allowed_origin_regex": None,
        "enable_docs": True,
        "rate_limit_requests": 10,
        "rate_limit_window_seconds": 60,
        "max_concurrent_requests": 4,
        "max_body_bytes": 32_768,
        "trusted_proxy_hops": 0,
    }
    return Settings(**{**values, **overrides})

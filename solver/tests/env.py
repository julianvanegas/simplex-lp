"""Variables de entorno de las pruebas: las mismas de `.env.example`."""

from app.config import Settings

TEST_ENV = {
    "ALLOWED_ORIGINS": "http://localhost:3000",
    "ALLOWED_ORIGIN_REGEX": "",
    "ENABLE_DOCS": "true",
    "RATE_LIMIT_REQUESTS": "60",
    "RATE_LIMIT_WINDOW_SECONDS": "60",
    "MAX_CONCURRENT_REQUESTS": "8",
    "MAX_BODY_BYTES": "65536",
    "TRUSTED_PROXY_HOPS": "0",
}


def make_settings(**overrides) -> Settings:
    values = {
        "allowed_origins": ("http://localhost:3000",),
        "allowed_origin_regex": None,
        "enable_docs": True,
        "rate_limit_requests": 60,
        "rate_limit_window_seconds": 60,
        "max_concurrent_requests": 8,
        "max_body_bytes": 65_536,
        "trusted_proxy_hops": 0,
    }
    return Settings(**{**values, **overrides})

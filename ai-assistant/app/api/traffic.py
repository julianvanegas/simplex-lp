"""Control de tráfico como middlewares ASGI, sin dependencias externas.

- `RequestGuard`: solo JSON en los POST y un tope al tamaño del cuerpo (415 y 413).
- `RateLimit`: ventana deslizante de solicitudes por cliente (429 con `Retry-After`).
- `ConcurrencyLimit`: tope de solicitudes atendidas a la vez (503 en vez de hacer cola).

Los contadores viven en memoria, por proceso: bastan con una sola instancia.
Con varias instancias, cada una lleva su cuenta.
Todas las respuestas de error tienen la forma `{"detail": "..."}` del resto de la API.
"""

from __future__ import annotations

import json
import math
import time
from collections import deque
from collections.abc import Awaitable, Callable, Iterable, MutableMapping
from dataclasses import dataclass
from typing import Any

Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]

RATE_LIMIT_HEADERS = ("Retry-After", "X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset")
"""Encabezados que el navegador debe poder leer: se exponen en CORS."""


TOO_LARGE = "La solicitud es demasiado grande."


async def send_error(send: Send, status: int, detail: str, headers: Iterable[tuple[str, str]] = ()) -> None:
    body = json.dumps({"detail": detail}, ensure_ascii=False).encode()
    raw_headers = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(body)).encode()),
        *((name.lower().encode(), value.encode()) for name, value in headers),
    ]
    await send({"type": "http.response.start", "status": status, "headers": raw_headers})
    await send({"type": "http.response.body", "body": body})


def _header(scope: Scope, name: bytes) -> str | None:
    for key, value in scope.get("headers", []):
        if key == name:
            return value.decode("latin-1")
    return None


def client_ip(scope: Scope, trusted_proxy_hops: int) -> str:
    """IP del cliente. Detrás de N proxies propios, es la N-ésima de `X-Forwarded-For` contando desde la derecha.

    Las de la izquierda las puede escribir el cliente, así que no se usan.
    """
    if trusted_proxy_hops > 0:
        forwarded = [part.strip() for part in (_header(scope, b"x-forwarded-for") or "").split(",") if part.strip()]
        if len(forwarded) >= trusted_proxy_hops:
            return forwarded[-trusted_proxy_hops]
    client = scope.get("client")
    return client[0] if client else "desconocido"


def _matches(scope: Scope, paths: tuple[str, ...]) -> bool:
    return scope["type"] == "http" and scope["method"] != "OPTIONS" and scope["path"] in paths


# Tipo y tamaño del cuerpo


class _BodyTooLarge(Exception):
    pass


class RequestGuard:
    """Rechaza cuerpos que no son JSON (415) o que pasan de `max_body_bytes` (413)."""

    def __init__(self, app: ASGIApp, *, max_body_bytes: int) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in ("POST", "PUT", "PATCH"):
            await self.app(scope, receive, send)
            return

        content_type = (_header(scope, b"content-type") or "").split(";")[0].strip().lower()
        if content_type != "application/json":
            await send_error(send, 415, "La solicitud debe enviarse en formato JSON.")
            return
        length = _header(scope, b"content-length")
        if length is not None and (not length.isdigit() or int(length) > self.max_body_bytes):
            await send_error(send, 413, TOO_LARGE)
            return

        # Sin Content-Length (envío por partes) se cuenta lo que va llegando.
        received = 0
        started = False

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_body_bytes:
                    raise _BodyTooLarge
            return message

        async def tracked_send(message: Message) -> None:
            nonlocal started
            started = started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, limited_receive, tracked_send)
        except _BodyTooLarge:
            if not started:
                await send_error(send, 413, TOO_LARGE)


# Límite de solicitudes


@dataclass(frozen=True)
class RateDecision:
    """Si la solicitud pasa y los datos de los encabezados `X-RateLimit-*`."""

    allowed: bool
    limit: int
    remaining: int
    reset_after: float
    """Segundos hasta que se libera el cupo más antiguo."""


class SlidingWindowLimiter:
    """Permite `limit` solicitudes por clave en cualquier ventana de `window` segundos."""

    PRUNE_EVERY = 1000

    def __init__(self, limit: int, window: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit = limit
        self.window = window
        self.clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._calls = 0

    def hit(self, key: str) -> RateDecision:
        """Cuenta una solicitud de `key` si cabe en la ventana; si no, la rechaza sin contarla."""
        now = self.clock()
        hits = self._hits.setdefault(key, deque())
        while hits and hits[0] <= now - self.window:
            hits.popleft()
        self._prune(now)
        if len(hits) >= self.limit:
            return RateDecision(False, self.limit, 0, hits[0] + self.window - now)
        hits.append(now)
        return RateDecision(True, self.limit, self.limit - len(hits), hits[0] + self.window - now)

    def _prune(self, now: float) -> None:
        """Olvida a los clientes inactivos para que la memoria no crezca sin límite."""
        self._calls += 1
        if self._calls % self.PRUNE_EVERY:
            return
        for key in [key for key, hits in self._hits.items() if not hits or hits[-1] <= now - self.window]:
            del self._hits[key]


class RateLimit:
    """Aplica el límite a las rutas indicadas y añade los encabezados `X-RateLimit-*`."""

    def __init__(
        self, app: ASGIApp, *, limiter: SlidingWindowLimiter, paths: tuple[str, ...], trusted_proxy_hops: int = 0
    ) -> None:
        self.app = app
        self.limiter = limiter
        self.paths = paths
        self.trusted_proxy_hops = trusted_proxy_hops

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if not _matches(scope, self.paths):
            await self.app(scope, receive, send)
            return

        decision = self.limiter.hit(client_ip(scope, self.trusted_proxy_hops))
        headers = [
            ("X-RateLimit-Limit", str(decision.limit)),
            ("X-RateLimit-Remaining", str(decision.remaining)),
            ("X-RateLimit-Reset", str(math.ceil(decision.reset_after))),
        ]
        if not decision.allowed:
            retry_after = str(max(1, math.ceil(decision.reset_after)))
            await send_error(
                send,
                429,
                f"Demasiadas solicitudes. Intenta de nuevo en {retry_after} segundos.",
                [("Retry-After", retry_after), *headers],
            )
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                message["headers"] = [*message.get("headers", []), *((k.lower().encode(), v.encode()) for k, v in headers)]
            await send(message)

        await self.app(scope, receive, send_with_headers)


# Concurrencia


class ConcurrencyLimit:
    """Atiende a lo sumo `max_concurrent` solicitudes a la vez en las rutas indicadas."""

    def __init__(self, app: ASGIApp, *, max_concurrent: int, paths: tuple[str, ...]) -> None:
        self.app = app
        self.max_concurrent = max_concurrent
        self.paths = paths
        self.active = 0

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if not _matches(scope, self.paths):
            await self.app(scope, receive, send)
            return
        if self.active >= self.max_concurrent:
            await send_error(
                send, 503, "El servidor está ocupado. Intenta de nuevo en unos segundos.", [("Retry-After", "2")]
            )
            return
        self.active += 1
        try:
            await self.app(scope, receive, send)
        finally:
            self.active -= 1

"""Adaptador del puerto `LanguageModel` para Groq (API compatible con OpenAI)."""

import json
import logging

import httpx

from ..application.ports import ModelUnavailable, QuotaExceeded

logger = logging.getLogger(__name__)


class GroqModel:
    """Un modelo de Groq.

    `strict` usa salida estructurada con esquema (gpt-oss); si es False se usa el modo JSON,
    que es lo que admiten los modelos pequeños como llama-3.1-8b-instant.
    `reasoning_effort` solo aplica a modelos que razonan; None lo omite.
    """

    def __init__(self, api_key: str, model: str, base_url: str, max_completion_tokens: int, timeout: float,
                 strict: bool = True, reasoning_effort: str | None = None):
        self._client = httpx.Client(
            base_url=base_url, timeout=timeout, headers={"Authorization": f"Bearer {api_key}"})
        self._model = model
        self._strict = strict
        self._reasoning_effort = reasoning_effort
        self._max_completion_tokens = max_completion_tokens

    def complete_json(self, system: str, user: str, schema: dict) -> dict:
        body = {
            "model": self._model,
            # El sistema va primero y no cambia: así Groq lo guarda en caché.
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": self._response_format(schema),
            "max_completion_tokens": self._max_completion_tokens,
            "temperature": 0,
        }
        if self._reasoning_effort:
            body["reasoning_effort"] = self._reasoning_effort
        try:
            response = self._client.post("/chat/completions", json=body)
        except httpx.HTTPError as error:
            raise ModelUnavailable(f"No se pudo conectar con Groq: {error}") from None
        if response.status_code == 429:
            retry_after = response.headers.get("retry-after")
            raise QuotaExceeded(int(float(retry_after)) if retry_after else None)
        if response.status_code >= 400:
            raise ModelUnavailable(f"Groq respondió {response.status_code}: {response.text[:300]}")
        payload = response.json()
        self._log_usage(payload.get("usage", {}))
        try:
            return json.loads(payload["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError, json.JSONDecodeError):
            raise ModelUnavailable("Groq devolvió una respuesta que no es JSON.") from None

    def _response_format(self, schema: dict) -> dict:
        if self._strict:
            return {"type": "json_schema", "json_schema": {"name": "respuesta", "strict": True, "schema": schema}}
        return {"type": "json_object"}

    def _log_usage(self, usage: dict) -> None:
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        logger.info("%s · tokens: entrada=%s (en caché %s) salida=%s", self._model,
                    usage.get("prompt_tokens"), cached, usage.get("completion_tokens"))

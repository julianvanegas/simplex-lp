# SimpleX LP · Asistente IA

Servicio que asiste al usuario con el planteamiento de un problema de programación lineal en lenguaje natural (español o inglés). Entrega el problema formulado: sentido, coeficientes de la función objetivo y restricciones con su lado derecho.

## Contenido

- [Funcionalidades](#funcionalidades)
- [Arquitectura](#arquitectura)
- [Tecnologías](#tecnologías)
- [Requisitos](#requisitos)
- [Configuración](#configuración)
- [Ejecución](#ejecución)
- [Pruebas](#pruebas)
- [Despliegue](#despliegue)

## Funcionalidades

- `POST /api/formulate` recibe el enunciado y devuelve el problema formulado o las preguntas para completarlo.
- `POST /api/complete` recibe las respuestas y completa la plantilla. Repregunta lo que no entiende; tras `MAX_ROUNDS` rondas devuelve `incomplete`.
- `GET /api/health` informa si el servicio está activo.
- Sin estado: el cliente envía la plantilla en cada turno.
- Saneamiento de la entrada antes del modelo. Límites de tamaño de la petición, de solicitudes por cliente y de llamadas simultáneas al modelo.

Respuestas, errores y ejemplos de cada ruta: `/docs` (Swagger) y `/redoc`.

## Arquitectura

Arquitectura hexagonal. Cada capa importa solo las permitidas; `tests/test_architecture.py` lo verifica.

```text
app/
├── domain/           Plantilla, lectura de números y problema formulado, sin dependencias
├── application/      Casos de uso, instrucciones para los modelos y puertos (LanguageModel, QuestionWriter, AnswerInterpreter)
├── infrastructure/   GroqModel: adaptador del puerto LanguageModel con la API de Groq
├── api/              Rutas, contrato HTTP, documentación OpenAPI, control de tráfico y errores
├── config.py         Variables de entorno
└── main.py           Composición de la app
validacion/           Casos para evaluar la formulación con el modelo real
```

- `gpt-oss-120b` llena la plantilla, una vez por problema. `gpt-oss-20b` redacta las preguntas e interpreta las respuestas que Python no lee; si falla, se usan preguntas de plantilla.
- Python marca como faltante cada número que no aparece en el enunciado, valida las respuestas y genera el problema formulado.
- Otro proveedor compatible con OpenAI requiere una clase que implemente `LanguageModel`, conectada en `main.py`.

## Tecnologías

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Podman](https://img.shields.io/badge/Podman-OCI-892CA0?logo=podman&logoColor=white)](https://podman.io)
[![Groq](https://img.shields.io/badge/Groq-gpt--oss-F55036)](https://console.groq.com)

- FastAPI y Uvicorn: API.
- Podman (recomendado) o Docker: imagen de contenedor (`Containerfile`), según la especificación OCI.
- Pydantic 2: contrato y validación.
- `openai/gpt-oss-120b` y `openai/gpt-oss-20b` en [Groq](https://console.groq.com), llamados con httpx.
- pytest: pruebas.

## Requisitos

- Python 3.11 o superior.
- Podman (recomendado) o Docker, para la imagen de contenedor.
- Una clave de [Groq](https://console.groq.com) (`AI_API_KEY`).

## Configuración

Variables de entorno (ver [`.env.example`](.env.example)). Sin ellas, o con un valor inválido, el servicio no arranca.

| Variable | Valor en `.env.example` | Uso |
| --- | --- | --- |
| `AI_API_KEY` | — | Clave de Groq |
| `ANALYZER_MODEL` | `openai/gpt-oss-120b` | Modelo que formula, con salida estructurada estricta |
| `QUESTION_MODEL` | `openai/gpt-oss-20b` | Modelo que redacta las preguntas e interpreta las respuestas; vacío para usar solo plantillas |
| `REASONING_EFFORT` | `low` | Razonamiento de los modelos: `low`, `medium` o `high`; más bajo gasta menos tokens |
| `MAX_COMPLETION_TOKENS` | `2000` | Tope de la respuesta del modelo que formula |
| `QUESTION_MAX_TOKENS` | `800` | Tope de la respuesta del modelo de preguntas |
| `AI_BASE_URL` | `https://api.groq.com/openai/v1` | API compatible con OpenAI que atiende a los modelos |
| `AI_TIMEOUT_SECONDS` | `60` | Tiempo máximo de espera de cada llamada a un modelo |
| `MAX_ROUNDS` | `8` | Rondas de respuestas del usuario antes de devolver `incomplete` |
| `ALLOWED_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Orígenes que pueden llamar al servicio (CORS), separados por comas |
| `ALLOWED_ORIGIN_REGEX` | vacío | Expresión regular de orígenes variables, como las vistas previas de cada rama; vacío para ninguno |
| `RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS` | `10` / `60` | Cupo compartido de `formulate` y `complete` por cliente |
| `MAX_CONCURRENT_REQUESTS` | `4` | Llamadas simultáneas al modelo |
| `MAX_BODY_BYTES` | `32768` | Tamaño máximo del cuerpo |
| `TRUSTED_PROXY_HOPS` | `0` | Proxies inversos propios delante del servicio |
| `ENABLE_DOCS` | `true` | Publica `/docs`, `/redoc` y `/openapi.json` |

## Ejecución

Sin contenedor, desde `ai-assistant/`:

```bash
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env              # y escribir AI_API_KEY
uvicorn app.main:build_app --factory --reload --port 8001 --env-file .env
```

`.env` está ignorado por Git.

Con Podman (recomendado):

```bash
podman build -t simplex-lp-ai-assistant:1.0.0 -f Containerfile .
podman run --rm -p 8001:8000 --env-file .env simplex-lp-ai-assistant:1.0.0
```

Con Docker:

```bash
docker build -t simplex-lp-ai-assistant:1.0.0 -f Containerfile .
docker run --rm -p 8001:8000 --env-file .env simplex-lp-ai-assistant:1.0.0
```

La imagen escucha en el puerto de la variable `PORT` (`8000` por defecto) y no incluye `.env`: las variables se pasan al ejecutar.

Servicio en `http://localhost:8001`; documentación en `http://localhost:8001/docs`.

## Pruebas

```bash
pytest
```

Usan un modelo falso, sin llamar a Groq. Cubren el flujo por la API, el saneamiento y la validación de la entrada, el control de tráfico, los errores del modelo, la documentación y la arquitectura.

Evaluación con el modelo real: `validacion/validar.py` envía los 11 problemas de `validacion/casos.json`, responde las preguntas y compara el resultado con el esperado. Consume cuota de Groq.

```bash
python validacion/validar.py                         # servicio local
python validacion/validar.py --url https://<url-del-servicio>
```

## Despliegue

Como contenedor, con la imagen construida desde `Containerfile`, en cualquier plataforma que ejecute contenedores. El contenedor recibe las variables de `.env.example`; respecto a la ejecución local cambian `AI_API_KEY`, `ALLOWED_ORIGINS` (URL pública del frontend) y, con un proxy inverso delante, `TRUSTED_PROXY_HOPS=1`. Escucha en el puerto de `PORT`.

También se despliega con el `compose.yaml` de la raíz, junto con los demás servicios; el contenedor recibe las variables de `ai-assistant/.env`.

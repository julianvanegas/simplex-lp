# SimpleX LP · Solver

API REST que resuelve problemas de programación lineal con aritmética exacta, por el método de la Gran M y por el simplex revisado.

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

- `POST /api/solve` resuelve un problema de Max o Min de hasta 20 variables y 20 restricciones. Devuelve la forma estándar, el paso a paso de los dos métodos, la solución, la sensibilidad, el método gráfico (con dos variables) y la comparación entre los métodos.
- `GET /api/health` informa si el servicio está activo.
- Límites de tamaño de la petición, de solicitudes por cliente y de cálculos simultáneos.

Respuestas, errores y ejemplos de cada ruta: `/docs` (Swagger) y `/redoc`.

## Arquitectura

Arquitectura por capas. Cada capa importa solo las inferiores; `tests/test_architecture.py` lo verifica.

```text
app/
├── api/        Rutas, documentación OpenAPI, control de tráfico y errores
├── services/   Caso de uso: resolver por los dos métodos
├── mappers/    Traducción entre el contrato y el dominio
├── schemas/    Contrato: modelos Pydantic de los que sale /openapi.json
├── domain/     Matemática exacta, sin FastAPI ni Pydantic
├── config.py   Variables de entorno
└── main.py     Composición de la app
```

- La Gran M y el simplex revisado comparten el recorrido del simplex. Difieren en cómo obtienen el tablero de la base siguiente, según la estrategia `BaseChange`: `TableauPivoting` pivotea y `BasisInversion` reconstruye desde B⁻¹.
- Si un método falla, el resultado sale del otro y el que falló llega en `null`. Si fallan los dos, la API responde 500.
- Aritmética exacta con `Fraction` y una M simbólica, sin bibliotecas de optimización.

## Tecnologías

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Podman](https://img.shields.io/badge/Podman-OCI-892CA0?logo=podman&logoColor=white)](https://podman.io)

- FastAPI y Uvicorn: API.
- Podman (recomendado) o Docker: imagen de contenedor (`Containerfile`), según la especificación OCI.
- Pydantic 2: contrato y validación.
- pytest y httpx: pruebas. scipy: verificación de resultados en las pruebas.

## Requisitos

- Python 3.11 o superior.
- Podman (recomendado) o Docker, para la imagen de contenedor.

## Configuración

Variables de entorno (ver [`.env.example`](.env.example)). Sin ellas, o con un valor inválido, el servicio no arranca.

| Variable | Valor en `.env.example` | Uso |
| --- | --- | --- |
| `ALLOWED_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Orígenes que pueden llamar a la API (CORS), separados por comas |
| `ALLOWED_ORIGIN_REGEX` | vacío | Expresión regular de orígenes variables, como las vistas previas de cada rama; vacío para ninguno |
| `RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS` | `60` / `60` | Cálculos por cliente en la ventana |
| `MAX_CONCURRENT_REQUESTS` | `8` | Cálculos simultáneos |
| `MAX_BODY_BYTES` | `65536` | Tamaño máximo del cuerpo |
| `TRUSTED_PROXY_HOPS` | `0` | Proxies inversos propios delante del servicio |
| `ENABLE_DOCS` | `true` | Publica `/docs`, `/redoc` y `/openapi.json` |

## Ejecución

Sin contenedor, desde `solver/`:

```bash
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000 --env-file .env
```

`.env` está ignorado por Git.

Con Podman (recomendado):

```bash
podman build -t simplex-lp-solver:1.0.0 -f Containerfile .
podman run --rm -p 8000:8000 --env-file .env simplex-lp-solver:1.0.0
```

Con Docker:

```bash
docker build -t simplex-lp-solver:1.0.0 -f Containerfile .
docker run --rm -p 8000:8000 --env-file .env simplex-lp-solver:1.0.0
```

La imagen escucha en el puerto de la variable `PORT` (`8000` por defecto) y no incluye `.env`: las variables se pasan al ejecutar.

API en `http://localhost:8000`; documentación en `http://localhost:8000/docs`.

## Pruebas

```bash
pytest
```

Cubren el motor (contra scipy y contra las respuestas de `tests/data/examples.json`), la API, la seguridad, los fallos de un método y la arquitectura.

## Despliegue

Como contenedor, con la imagen construida desde `Containerfile`, en cualquier plataforma que ejecute contenedores. El contenedor recibe las variables de `.env.example`; respecto a la ejecución local cambian `ALLOWED_ORIGINS` (URL pública del frontend) y, con un proxy inverso delante, `TRUSTED_PROXY_HOPS=1`. Escucha en el puerto de `PORT`.

También se despliega con el `compose.yaml` de la raíz, junto con los demás servicios; el contenedor recibe las variables de `solver/.env`.

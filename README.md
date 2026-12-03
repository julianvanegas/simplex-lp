# SimpleX LP

Aplicación web que resuelve problemas de programación lineal por el método de la Gran M y por el simplex revisado, con el paso a paso de cada método, el método gráfico, el análisis de sensibilidad y la comparación entre los dos métodos.

## Contenido

- [Funcionalidades](#funcionalidades)
- [Arquitectura](#arquitectura)
- [Tecnologías](#tecnologías)
- [Requisitos](#requisitos)
- [Configuración](#configuración)
- [Ejecución](#ejecución)
- [Pruebas](#pruebas)
- [Despliegue](#despliegue)
- [Colaboradores](#colaboradores)

## Funcionalidades

- Problemas de Max o Min con hasta 20 variables y 20 restricciones ≤, ≥ o =, con validación por campo.
- Resolución por la Gran M y por el simplex revisado, con aritmética exacta.
- Pestañas de resultados: Solución, Paso a paso (los dos métodos), Gráfico (dos variables), Sensibilidad y Comparación.
- Detección de problemas infactibles, no acotados, con óptimos múltiples y degenerados.
- Valores en fracciones o en decimales.
- Importación y exportación del problema en JSON; exportación del paso a paso a PDF.
- Asistente IA: asiste al usuario con el planteamiento del problema en lenguaje natural.

## Arquitectura

Tres servicios independientes que se comunican por HTTP:

![Diagrama de componentes: el Frontend usa la API de cálculo del Solver y la API de formulación del Asistente IA; el Asistente IA usa Groq](docs/arquitectura.svg)

```text
.
├── frontend/       Interfaz web (ver frontend/README.md)
├── solver/         API de cálculo (ver solver/README.md)
├── ai-assistant/   Asistente para el planteamiento del problema (ver ai-assistant/README.md)
├── docs/           Diagramas
└── compose.yaml    Orquestación de los tres servicios como contenedores
```

Detalle de cada servicio: [frontend](frontend/README.md), [Solver](solver/README.md) y [Asistente IA](ai-assistant/README.md).

## Tecnologías

[![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Podman](https://img.shields.io/badge/Podman-OCI-892CA0?logo=podman&logoColor=white)](https://podman.io)
[![Groq](https://img.shields.io/badge/Groq-gpt--oss-F55036)](https://console.groq.com)

- Frontend: Next.js 16, React 19 y TypeScript 5.
- Solver: FastAPI y Pydantic 2.
- Asistente IA: FastAPI, Pydantic 2 y los modelos `gpt-oss` de Groq.
- Imágenes de contenedor OCI de los tres servicios, orquestadas con `compose.yaml` en Podman (recomendado) o Docker.

## Requisitos

- Podman (recomendado) o Docker, con Compose.
- Una clave de [Groq](https://console.groq.com), para el Asistente IA.
- Sin contenedores: Python 3.11 o superior y Node.js 20.9 o superior.

## Configuración

Cada servicio se configura con variables de entorno, descritas en su README. `compose.yaml` pasa a cada contenedor su propio archivo: `solver/.env`, `ai-assistant/.env` y `frontend/.env.local`. Estas deben coincidir entre servicios:

| Variable | Servicio | Valor |
| --- | --- | --- |
| `ALLOWED_ORIGINS` | Solver y Asistente IA | URL del frontend |
| `SOLVER_URL` | Frontend | URL del Solver |
| `ASSISTANT_URL` | Frontend | URL del Asistente IA |

## Ejecución

Desde la raíz del repositorio:

```bash
cp solver/.env.example solver/.env
cp ai-assistant/.env.example ai-assistant/.env    # y escribir AI_API_KEY
cp frontend/.env.example frontend/.env.local
```

Con Podman (recomendado):

```bash
podman compose up -d --build
```

Con Docker:

```bash
docker compose up -d --build
```

Aplicación en `http://localhost:3000`, Solver en `http://localhost:8000` y Asistente IA en `http://localhost:8001`.

| Acción | Podman (recomendado) | Docker |
| --- | --- | --- |
| Ver los registros | `podman compose logs -f` | `docker compose logs -f` |
| Detener y eliminar los contenedores | `podman compose down` | `docker compose down` |

`podman compose` delega en un proveedor de Compose: `podman-compose` o `docker-compose`.

Cada servicio también se ejecuta por separado, con o sin contenedor; los comandos están en su README: [frontend](frontend/README.md#ejecución), [Solver](solver/README.md#ejecución) y [Asistente IA](ai-assistant/README.md#ejecución).

Sin el Asistente IA, la aplicación funciona y el chat queda sin servicio.

## Pruebas

```bash
cd solver && pytest
cd ai-assistant && pytest
cd frontend && npm test
```

## Despliegue

Cada servicio se despliega como contenedor, con la imagen construida desde su `Containerfile`, en cualquier plataforma que ejecute contenedores.

| Servicio | Contexto de construcción | Puerto del contenedor |
| --- | --- | --- |
| Solver | `solver/` | `PORT` (`8000` en la imagen) |
| Asistente IA | `ai-assistant/` | `PORT` (`8000` en la imagen) |
| Frontend | `frontend/` | `PORT` (`3000` en la imagen) |

Cada contenedor recibe las variables del `.env.example` de su servicio. Valores que cambian respecto a la ejecución local:

| Servicio | Variables |
| --- | --- |
| Solver | `ALLOWED_ORIGINS` (URL pública del frontend) y, con un proxy inverso delante, `TRUSTED_PROXY_HOPS=1` |
| Asistente IA | `AI_API_KEY`, `ALLOWED_ORIGINS` (URL pública del frontend) y, con un proxy inverso delante, `TRUSTED_PROXY_HOPS=1` |
| Frontend | `SOLVER_URL` y `ASSISTANT_URL` (URL públicas de los servicios) |

Si la plataforma asigna el puerto, se define `PORT` con ese valor.

`compose.yaml` levanta los tres servicios en un mismo host con Podman o Docker, como en [Ejecución](#ejecución).

## Colaboradores

[![Contributors](https://img.shields.io/github/contributors/julianvanegas/simplex-lp)](https://github.com/julianvanegas/simplex-lp/graphs/contributors)

<a href="https://github.com/julianvanegas/simplex-lp/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=julianvanegas/simplex-lp" alt="Colaboradores de SimpleX LP" />
</a>

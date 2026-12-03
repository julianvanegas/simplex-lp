# SimpleX LP · Frontend

Interfaz web de SimpleX LP. Recibe un problema de programación lineal y muestra su resolución por la Gran M y por el simplex revisado, el método gráfico, el análisis de sensibilidad y la comparación entre los dos métodos.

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

- Formulario de Max o Min con hasta 20 variables y 20 restricciones, validación por campo y ejemplos.
- Pestañas de resultados: Solución, Paso a paso (Gran M y simplex revisado), Gráfico (dos variables, con recorrido animado), Sensibilidad y Comparación.
- Valores en fracciones o en decimales.
- Importación y exportación del problema en JSON; exportación del paso a paso a PDF.
- Chat del Asistente IA: asiste al usuario con el planteamiento del problema en lenguaje natural y lo carga en el formulario.
- Avisos cuando un servicio no responde, rechaza el problema o un método falla.

## Arquitectura

Lógica separada de la presentación: funciones puras en `lib/`, estado en `hooks/` y componentes de presentación.

```text
src/
├── app/              Página y estilos globales de Next.js
├── lib/              Lógica pura con su prueba al lado: contratos, clientes de los servicios, validación, números, gráfico y avisos
├── hooks/            Estado de la página: borrador, cálculo, PDF, chat y recorrido del gráfico
├── components/
│   ├── problem/      Planteamiento del problema
│   ├── results/      Una vista por pestaña de resultados
│   ├── assistant/    Chat del Asistente IA
│   ├── math/         Tipografía de fórmulas
│   └── ui/           Piezas sin lógica del problema
├── data/             Ejemplos con su respuesta guardada
└── styles/           Un archivo CSS por zona y los tokens de diseño
```

- `lib/contract.ts` sigue el `/openapi.json` del Solver. `lib/assistantClient.ts` sigue el del Asistente IA y traduce su problema formulado al formato del formulario (`toProblem`).
- Los ejemplos de `data/examples.json` se muestran con su respuesta guardada, sin llamar al Solver.
- Si un método falla, Solución muestra el resultado del otro; Paso a paso y Comparación indican cuál falló.

## Tecnologías

[![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org)
[![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![Podman](https://img.shields.io/badge/Podman-OCI-892CA0?logo=podman&logoColor=white)](https://podman.io)

- Next.js 16, React 19 y TypeScript 5, sin bibliotecas de componentes ni de gráficos.
- Vitest: pruebas. ESLint: análisis estático.
- Podman (recomendado) o Docker: imagen de contenedor (`Containerfile`), según la especificación OCI.

## Requisitos

- Node.js 20.9 o superior.
- Podman (recomendado) o Docker, para la imagen de contenedor.

## Configuración

Variables de entorno en `.env.local` (ver [`.env.example`](.env.example)). Sin ellas, la página no carga.

| Variable | Valor en `.env.example` | Uso |
| --- | --- | --- |
| `SOLVER_URL` | `http://localhost:8000` | Dirección del Solver |
| `ASSISTANT_URL` | `http://localhost:8001` | Dirección del Asistente IA |

El servidor las lee al ejecutar y las entrega al navegador: la misma imagen sirve en cualquier entorno y no llevan secretos.

## Ejecución

Sin contenedor, desde `frontend/`:

```bash
npm install
cp .env.example .env.local
npm run dev
```

Con Podman (recomendado):

```bash
podman build -t simplex-lp-frontend:1.0.0 -f Containerfile .
podman run --rm -p 3000:3000 --env-file .env.local simplex-lp-frontend:1.0.0
```

Con Docker:

```bash
docker build -t simplex-lp-frontend:1.0.0 -f Containerfile .
docker run --rm -p 3000:3000 --env-file .env.local simplex-lp-frontend:1.0.0
```

La imagen no incluye `.env.local`: las variables se pasan al ejecutar. La imagen usa la salida `standalone` de Next.js y escucha en el puerto de la variable `PORT` (`3000` por defecto).

Aplicación en `http://localhost:3000`. Requiere el Solver para resolver problemas que no son ejemplos, y el Asistente IA para el chat.

En Windows, si PowerShell bloquea `npm` («running scripts is disabled on this system»), se usa `npm.cmd`.

## Pruebas

```bash
npm test
npm run lint
```

Cubren la lógica de `src/lib/`: validación, números, archivos JSON, geometría y recorrido del gráfico, avisos, notas de sensibilidad y clientes de los servicios.

## Despliegue

Como contenedor, con la imagen construida desde `Containerfile`, en cualquier plataforma que ejecute contenedores. El contenedor recibe `SOLVER_URL` y `ASSISTANT_URL` con las URL públicas de los servicios. Escucha en el puerto de `PORT`.

También se despliega con el `compose.yaml` de la raíz, junto con los demás servicios; el contenedor recibe las variables de `frontend/.env.local`.

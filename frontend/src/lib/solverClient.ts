import examplesFile from "@/data/examples.json";
import type { Problem, SolveResponse } from "./contract";
import { isBusy, readDetail } from "./http";
import { serviceUrl } from "./serviceUrls";

/** Ejemplo de la app: el problema y la respuesta de la API guardada para mostrarlo sin llamarla. */
export interface Example {
  id: string;
  title: string;
  description: string;
  problem: Problem;
  response: SolveResponse;
}

export const examples = (examplesFile as unknown as { examples: Example[] }).examples;

/** Un servidor gratuito dormido puede tardar casi un minuto en despertar. */
const TIMEOUT_MS = 60_000;

/**
 * Por qué no se pudo calcular: `unavailable`, sin respuesta (servidor apagado, sin red o tiempo agotado);
 * `invalid`, 422 (el servidor rechazó el problema); `busy`, 429 o 503 (demasiadas solicitudes o servidor
 * ocupado); `server`, cualquier otro error del servidor.
 */
export type SolveErrorKind = "unavailable" | "invalid" | "busy" | "server";

/** El cálculo no se pudo hacer. `message` trae el detalle del servidor cuando lo hay. */
export class SolveError extends Error {
  constructor(
    readonly kind: SolveErrorKind,
    message = "",
  ) {
    super(message);
    this.name = "SolveError";
  }
}

function sameNumbers(a: number[], b: number[]): boolean {
  return a.length === b.length && a.every((value, index) => value === b[index]);
}

export function sameProblem(a: Problem, b: Problem): boolean {
  return (
    a.sense === b.sense &&
    sameNumbers(a.objective, b.objective) &&
    a.constraints.length === b.constraints.length &&
    a.constraints.every((constraint, i) => {
      const other = b.constraints[i];
      return (
        constraint.relation === other.relation &&
        constraint.rhs === other.rhs &&
        sameNumbers(constraint.coefficients, other.coefficients)
      );
    })
  );
}

/** Respuesta guardada para un ejemplo idéntico al problema, si existe. */
export function storedResponse(problem: Problem): SolveResponse | null {
  return examples.find((example) => sameProblem(example.problem, problem))?.response ?? null;
}

/**
 * Punto único de acceso al cálculo.
 *
 * Los ejemplos se resuelven con la respuesta guardada en `examples.json`, sin llamar al servidor.
 * Los problemas propios, importados o del asistente IA se envían a `POST /api/solve`.
 * Las respuestas guardadas se mantienen a mano: cuando cambia la API, hay que actualizarlas.
 */
export async function solveProblem(problem: Problem): Promise<SolveResponse> {
  const stored = storedResponse(problem);
  if (stored) return stored;

  let response: Response;
  try {
    response = await fetch(`${serviceUrl("solver")}/api/solve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(problem),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    throw new SolveError("unavailable");
  }

  if (response.ok) return (await response.json()) as SolveResponse;

  const detail = await readDetail(response);
  if (response.status === 422) throw new SolveError("invalid", detail);
  if (isBusy(response.status)) throw new SolveError("busy", detail);
  throw new SolveError("server", detail);
}

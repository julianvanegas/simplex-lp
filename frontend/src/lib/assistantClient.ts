import type { Problem } from "./contract";
import { isBusy, readDetail } from "./http";
import { serviceUrl } from "./serviceUrls";

/** Un servicio gratuito dormido puede tardar casi un minuto en despertar. */
const TIMEOUT_MS = 90_000;

/**
 * Plantilla con nombres que arma el Asistente IA. El cliente la guarda y la devuelve en cada turno.
 * `variables` sigue el orden de x1…xn en el problema final, así que dice qué representa cada x.
 */
export type AssistantTemplate = { variables: string[] } & Record<string, unknown>;

export interface AssistantQuestion {
  id: string;
  text: string;
}

/** Problema que entrega el Asistente IA cuando la plantilla está completa. */
export interface FormulatedProblem {
  sense: "max" | "min";
  objective: number[];
  constraints: { coefficients: number[]; relation: "<=" | ">=" | "="; rhs: number }[];
}

export interface AssistantOutcome {
  status: "complete" | "needs_input" | "incomplete";
  template: AssistantTemplate;
  questions: AssistantQuestion[];
  problem: FormulatedProblem | null;
}

/** Lleva el problema formulado al formato del formulario y de la API de cálculo. */
export function toProblem(formulated: FormulatedProblem): Problem {
  return {
    sense: formulated.sense,
    objective: [...formulated.objective],
    constraints: formulated.constraints.map(({ coefficients, relation, rhs }) => ({
      coefficients: [...coefficients],
      relation,
      rhs,
    })),
  };
}

export interface AssistantAnswer {
  id: string;
  value: string;
  /** La pregunta que se le hizo; ayuda al asistente a interpretar respuestas en frase. */
  question: string;
}

export class AssistantError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "AssistantError";
  }
}

/** Mensajes propios; en 429 y 503 se prefiere el del servidor, que dice el motivo y cuánto esperar. */
const MESSAGES: Record<number, string> = {
  422: "No pude formular ese problema. Revisa que tenga variables, un objetivo y restricciones.",
  429: "Asistente IA está recibiendo demasiadas solicitudes. Intenta de nuevo en unos minutos.",
  503: "El modelo de Asistente IA no está disponible en este momento. Intenta de nuevo más tarde.",
};

async function post(path: string, body: unknown): Promise<AssistantOutcome> {
  let response: Response;
  try {
    response = await fetch(`${serviceUrl("assistant")}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    throw new AssistantError("No pude conectar con Asistente IA. Revisa tu conexión e intenta de nuevo.");
  }
  if (!response.ok) {
    const detail = isBusy(response.status) ? await readDetail(response) : "";
    throw new AssistantError(detail || MESSAGES[response.status] || "Asistente IA tuvo un error. Intenta de nuevo.");
  }
  return (await response.json()) as AssistantOutcome;
}

/** Primer turno: el texto del problema se convierte en plantilla. */
export function formulate(problem: string): Promise<AssistantOutcome> {
  return post("/api/formulate", { problem, language: "es" });
}

/** Turnos siguientes: las respuestas llenan los datos que faltaban. */
export function complete(
  template: AssistantTemplate,
  answers: AssistantAnswer[],
  round: number,
  problem: string,
): Promise<AssistantOutcome> {
  return post("/api/complete", { template, answers, round, problem, language: "es" });
}

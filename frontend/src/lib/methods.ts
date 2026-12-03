import type { BigMResult, RevisedResult, SolveResponse } from "./contract";

/** Métodos con que el servidor resuelve el problema. */
export type SolveMethod = "bigm" | "revised";

/**
 * Nombres de cada método: el corto va en botones y encabezados de tabla; el completo, en la explicación
 * de la comparación y en los títulos del PDF; `inSentence`, dentro de una frase ("por el método…").
 */
export const METHODS: Record<SolveMethod, { short: string; full: string; inSentence: string }> = {
  bigm: { short: "Gran M", full: "Método de la Gran M", inSentence: "el método de la Gran M" },
  revised: { short: "Simplex Revisado", full: "Método Simplex Revisado", inSentence: "el método simplex revisado" },
};

export const METHOD_ORDER: SolveMethod[] = ["bigm", "revised"];

/** Recorrido de un método en la respuesta; null si no se pudo resolver por ese método. */
export function methodResult(response: SolveResponse, method: SolveMethod): BigMResult | RevisedResult | null {
  return method === "bigm" ? response.bigM : response.revised;
}

/**
 * Método del que sale el resultado: la Gran M o, si falló, el simplex revisado. Es la misma regla del Solver,
 * y también el método con que abre el paso a paso.
 */
export function resultMethod(response: SolveResponse): SolveMethod {
  return METHOD_ORDER.find((method) => methodResult(response, method)) ?? "bigm";
}

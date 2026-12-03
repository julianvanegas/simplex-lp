import type { Problem, Rational, SolveResponse } from "./contract";
import { methodResult, resultMethod } from "./methods";

/**
 * Avisos que corresponden a un resultado, como datos. El componente decide cómo escribirlos;
 * aquí solo se decide cuáles aplican, para poder probarlo sin dibujar nada.
 */
export type ResultNotice =
  | { kind: "infeasible"; artificials: string[] }
  | { kind: "unbounded"; entering: string; sense: Problem["sense"] }
  | { kind: "multiple-segment"; first: Rational[]; second: Rational[] }
  | { kind: "multiple-ray"; point: Rational[]; ray: Rational[] }
  | { kind: "degenerate-final" }
  | { kind: "degenerate-process"; iterations: number[] };

export type NoticeTone = "error" | "info";

/** Los errores explican por qué no hay solución; las advertencias acompañan a una solución. */
export function noticeTone(notice: ResultNotice): NoticeTone {
  return notice.kind === "infeasible" || notice.kind === "unbounded" ? "error" : "info";
}

/**
 * Avisos del resultado, en el orden en que se muestran: infactible o no acotado, óptimos múltiples
 * (segmento o rayo) y degeneración (en el óptimo o durante el recorrido).
 */
export function resultNotices(problem: Problem, response: SolveResponse): ResultNotice[] {
  const notices: ResultNotice[] = [];
  const method = methodResult(response, resultMethod(response));
  const last = method?.iterations.at(-1)?.decision;
  if (last?.type === "infeasible") notices.push({ kind: "infeasible", artificials: last.artificials });
  if (last?.type === "unbounded") notices.push({ kind: "unbounded", entering: last.entering, sense: problem.sense });

  if (response.multipleOptima && response.solution) {
    const point = response.solution.variables.map((variable) => variable.value);
    notices.push(
      response.alternateSolution
        ? { kind: "multiple-segment", first: point, second: response.alternateSolution.variables.map((v) => v.value) }
        : { kind: "multiple-ray", point, ray: response.optimalRay ?? [] },
    );
  }

  if (response.degenerate) notices.push({ kind: "degenerate-final" });
  else if (method && method.degenerateIterations.length > 0) {
    notices.push({ kind: "degenerate-process", iterations: method.degenerateIterations });
  }
  return notices;
}

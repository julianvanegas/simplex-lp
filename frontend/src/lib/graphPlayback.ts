import type { BigMValue, Decision, Problem, Rational, SolveResponse } from "./contract";
import { resultMethod } from "./methods";
import { isZero, negateBigM } from "./numbers";

/** Un paso del recorrido animado en el gráfico: el punto de la base y la decisión de esa iteración. */
export interface PlaybackStep {
  index: number;
  decision: Decision;
  x1: Rational;
  x2: Rational;
  /** Valor de Z en la tabla; incluye M mientras haya artificiales positivas. */
  z: BigMValue;
  /** Artificiales básicas con valor positivo: el punto aún no es factible. */
  artificials: string[];
  samePointAsNext: boolean;
}

/** Base de una iteración: cada variable básica con su valor, y el valor de la función que se maximiza. */
interface BasisState {
  index: number;
  decision: Decision;
  basic: { name: string; value: Rational }[];
  objective: BigMValue;
}

/** Bases que recorre el método del que sale el resultado. */
function basisStates(response: SolveResponse): BasisState[] {
  if (resultMethod(response) === "bigm" && response.bigM) {
    return response.bigM.iterations.map(({ index, decision, tableau }) => ({
      index,
      decision,
      basic: tableau.rows.map((row) => ({ name: row.basic, value: row.rhs })),
      objective: tableau.objectiveRow.rhs,
    }));
  }
  return (response.revised?.iterations ?? []).map(({ index, decision, basis, values, objective }) => ({
    index,
    decision,
    basic: basis.map((name, i) => ({ name, value: values[i] })),
    objective,
  }));
}

/** Convierte las iteraciones del Simplex en los puntos que recorre el gráfico. */
export function buildPlaybackSteps(problem: Problem, response: SolveResponse): PlaybackStep[] {
  const artificialNames = new Set(
    response.standardForm.variables
      .filter((variable) => variable.kind === "artificial")
      .map((variable) => variable.name),
  );
  const steps = basisStates(response).map(({ index, decision, basic, objective }) => {
    const valueOf = (name: string) => basic.find((entry) => entry.name === name)?.value ?? "0";
    return {
      index,
      decision,
      x1: valueOf("x1"),
      x2: valueOf("x2"),
      z: problem.sense === "min" ? negateBigM(objective) : objective,
      artificials: basic
        .filter((entry) => artificialNames.has(entry.name) && !isZero(entry.value))
        .map((entry) => entry.name),
      samePointAsNext: false,
    };
  });
  return steps.map((step, index) => {
    const next = steps[index + 1];
    return { ...step, samePointAsNext: Boolean(next) && next.x1 === step.x1 && next.x2 === step.x2 };
  });
}

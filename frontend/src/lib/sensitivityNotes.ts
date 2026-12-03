/**
 * Lo que dice el informe de sensibilidad, como datos. El componente decide cómo escribirlo;
 * aquí solo se decide qué efecto tiene cada cambio, para poder probarlo sin dibujar nada.
 */
import type { Rational, Sensitivity, Solution } from "./contract";
import { isZero, negate } from "./numbers";

type VariableSensitivity = Sensitivity["variables"][number];
type ConstraintSensitivity = Sensitivity["constraints"][number];

/** Cuánto puede subir o bajar un dato sin cambiar la base óptima; null es sin límite. */
export interface Allowable {
  increase: Rational | null;
  decrease: Rational | null;
}

export interface VariableNote extends Allowable {
  name: string;
  /** Cambio de Z por cada unidad que sube el coeficiente objetivo; null si no la cambia. */
  zChange: Rational | null;
}

export interface ConstraintNote extends Allowable {
  shadowPrice: Rational;
  /** Efecto en Z de una unidad más en el lado derecho, con el tamaño del cambio. */
  effect: { direction: "none" } | { direction: "increases" | "decreases"; amount: Rational };
}

/** Datos con que se explica una variable de decisión en el análisis de sensibilidad. */
export function variableNote(variable: VariableSensitivity): VariableNote {
  return {
    name: variable.name,
    zChange: isZero(variable.finalValue) ? null : variable.finalValue,
    increase: variable.allowableIncrease,
    decrease: variable.allowableDecrease,
  };
}

/** Datos con que se explica una restricción: su precio sombra y si Z sube, baja o no cambia. */
export function constraintNote(constraint: ConstraintSensitivity): ConstraintNote {
  const price = constraint.shadowPrice;
  const decreases = price.startsWith("-");
  return {
    shadowPrice: price,
    effect: isZero(price)
      ? { direction: "none" }
      : { direction: decreases ? "decreases" : "increases", amount: decreases ? negate(price) : price },
    increase: constraint.allowableIncrease,
    decrease: constraint.allowableDecrease,
  };
}

/** Índices (desde 0) de las restricciones activas con precio sombra distinto de cero. */
export function criticalConstraints(sensitivity: Sensitivity, solution: Solution | null): number[] {
  return sensitivity.constraints.flatMap((constraint, index) => {
    const row = solution?.constraints.find((item) => item.index === index + 1);
    const critical = !isZero(constraint.shadowPrice) && (!row || isZero(row.amount));
    return critical ? [index] : [];
  });
}

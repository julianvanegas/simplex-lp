import type { Problem, StandardForm } from "@/lib/contract";
import { formatBigM, formatRational, isZero, type NumberFormat } from "@/lib/numbers";
import { LinearExpression, RELATION_SYMBOL, Variable, VariableList } from "@/components/math/Math";
import { Heading } from "@/components/ui/Heading";

/**
 * Forma estándar y base inicial. Son las mismas para la Gran M y el simplex revisado,
 * así que las comparten los dos métodos del paso a paso.
 */

const KIND_LABEL = { slack: "holgura", excess: "exceso", artificial: "artificial" } as const;

/**
 * Base inicial, justo antes de la iteración 0. Es la misma en los dos métodos; solo el tablero de la Gran M
 * necesita restar M en el renglón (0) para dejar en 0 las artificiales básicas.
 */
export function InitialBasis({ form, explainPricing }: { form: StandardForm; explainPricing: boolean }) {
  return (
    <p className="initial-basis">
      Base inicial: <VariableList names={form.initialBasis} />.
      {explainPricing && form.pricedOutRows.length > 0 && (
        <>
          {" "}Para que las artificiales básicas queden con coeficiente 0 en el renglón (0), se le resta <var>M</var> por{" "}
          {form.pricedOutRows.length === 1 ? "la ecuación" : "las ecuaciones"}{" "}
          {form.pricedOutRows.map((row) => `(${row})`).join(", ")}.
        </>
      )}
    </p>
  );
}

/** Forma estándar del problema. Es la misma para la Gran M y el simplex revisado. */
export function StandardFormView({ form, problem, format }: { format: NumberFormat; form: StandardForm; problem: Problem }) {
  const added = form.variables.filter((variable) => variable.kind !== "decision");

  const flipped = form.constraints.filter((constraint) => constraint.flipped);
  const objectiveTerms = form.objective
    .filter((term) => !isZero(term.coef.c) || !isZero(term.coef.m))
    .map((term) => ({ name: term.var, coefficient: formatBigM(term.coef, format) }));

  return (
    <section className="standard-form">
      <Heading>Forma estándar</Heading>
      <ul className="prep-notes">
        {form.minToMax && (
          <li>
            Minimizar <var>Z</var> equivale a maximizar −<var>Z</var>, así que se cambian los signos de los costos.
          </li>
        )}
        {flipped.map((constraint) => (
          <li key={constraint.index}>
            La restricción ({constraint.index}) tiene lado derecho negativo: se multiplica por −1 y{" "}
            {RELATION_SYMBOL[constraint.originalRelation]} pasa a {RELATION_SYMBOL[constraint.normalizedRelation]}.
          </li>
        ))}
        {added.map((variable) => (
          <li key={variable.name}>
            <Variable name={variable.name} /> es la variable de {KIND_LABEL[variable.kind as keyof typeof KIND_LABEL]} de
            la restricción ({variable.constraint}).
          </li>
        ))}
      </ul>
      <div className="math model-display">
        <p>
          Maximizar {form.objectiveTarget === "-Z" && "−"}<var>Z</var> = <LinearExpression terms={objectiveTerms} />
        </p>
        {form.constraints.map((constraint) => (
          <p key={constraint.index}>
            <span className="equation-number">({constraint.index})</span>
            <LinearExpression
              terms={constraint.terms.map((term) => ({
                name: term.var,
                coefficient: formatRational(term.coef, format),
              }))}
            />{" "}
            = {formatRational(constraint.rhs, format)}
          </p>
        ))}
        <p>
          <VariableList names={form.variables.map((variable) => variable.name).slice(0, problem.objective.length)} />
          {added.length > 0 && <>, <VariableList names={added.map((variable) => variable.name)} /></>} ≥ 0
        </p>
      </div>
    </section>
  );
}

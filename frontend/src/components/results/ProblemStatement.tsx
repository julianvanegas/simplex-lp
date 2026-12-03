import type { Problem } from "@/lib/contract";
import { formatInput } from "@/lib/numbers";
import { LinearExpression, RELATION_SYMBOL, VariableList } from "@/components/math/Math";

/** Número con el signo − tipográfico y coma decimal: 3, 0,5, −2. */
const signed = (value: number) => (value < 0 ? `−${formatInput(-value)}` : formatInput(value));

/** Términos de una combinación lineal de x₁…xₙ, sin los coeficientes 0. */
const termsOf = (coefficients: number[]) =>
  coefficients
    .map((value, j) => ({ name: `x${j + 1}`, coefficient: signed(value) }))
    .filter((_, j) => coefficients[j] !== 0);

/** Enunciado del problema, para que el PDF se entienda sin la página. */
export function ProblemStatement({ problem }: { problem: Problem }) {
  const names = problem.objective.map((_, j) => `x${j + 1}`);
  return (
    <div className="print-problem math">
      <p>
        {problem.sense === "max" ? "Maximizar" : "Minimizar"} <var>Z</var> ={" "}
        <LinearExpression terms={termsOf(problem.objective)} />
      </p>
      <p>Sujeto a</p>
      <ol>
        {problem.constraints.map((constraint, i) => (
          <li key={i}>
            <LinearExpression terms={termsOf(constraint.coefficients)} /> {RELATION_SYMBOL[constraint.relation]}{" "}
            {signed(constraint.rhs)}
          </li>
        ))}
      </ol>
      <p>
        <VariableList names={names} /> ≥ 0
      </p>
    </div>
  );
}

import type { ReactNode } from "react";
import type { Problem, Solution, SolveResponse } from "@/lib/contract";
import { formatRational, type NumberFormat } from "@/lib/numbers";
import { RELATION_SYMBOL, Variable } from "@/components/math/Math";
import { ResultNotices } from "@/components/results/ResultNotices";
import { Heading } from "@/components/ui/Heading";
import { ScrollBox } from "@/components/ui/ScrollBox";

const CONSTRAINT_KIND_LABEL = { slack: "Holgura", excess: "Exceso", equality: "Igualdad" } as const;

function SolutionBlock({
  title,
  solution,
  format,
  notices,
}: {
  title?: string;
  solution: Solution;
  format: NumberFormat;
  /** Advertencias sobre la solución, justo después del valor de Z. */
  notices?: ReactNode;
}) {
  return (
    <div className="solution-block">
      {title && <Heading>{title}</Heading>}
      <p className="z-value math">
        <var>Z</var> = {formatRational(solution.z, format)}
      </p>
      {notices}
      <div className="solution-tables">
        <ScrollBox>
          <table className="data-table">
            <caption>Variables de decisión</caption>
            <thead>
              <tr><th scope="col">Variable</th><th scope="col" className="num">Valor</th></tr>
            </thead>
            <tbody>
              {solution.variables.map((variable) => (
                <tr key={variable.name}>
                  <th scope="row"><Variable name={variable.name} /></th>
                  <td className="num">{formatRational(variable.value, format)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollBox>
        <ScrollBox>
          <table className="data-table">
            <caption>Restricciones</caption>
            <thead>
              <tr>
                <th scope="col">Restricción</th>
                <th scope="col" className="num">Lado izquierdo</th>
                <th scope="col" className="num">Lado derecho</th>
                <th scope="col">Tipo</th>
                <th scope="col" className="num">Holgura o exceso</th>
              </tr>
            </thead>
            <tbody>
              {solution.constraints.map((constraint) => (
                <tr key={constraint.index}>
                  <th scope="row">({constraint.index})</th>
                  <td className="num">{formatRational(constraint.lhs, format)}</td>
                  <td className="num">
                    <span className="math">{RELATION_SYMBOL[constraint.relation]}</span> {formatRational(constraint.rhs, format)}
                  </td>
                  <td>{CONSTRAINT_KIND_LABEL[constraint.kind]}</td>
                  <td className="num">{formatRational(constraint.amount, format)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollBox>
      </div>
    </div>
  );
}

/**
 * Pestaña Solución: valor de Z, avisos y tablas de cada solución óptima.
 * Sin solución, el aviso de error explica por qué no hay valores; le sigue cualquier advertencia del proceso.
 */
export function SolutionView({ problem, response, format }: { problem: Problem; response: SolveResponse; format: NumberFormat }) {
  if (!response.solution) {
    return <ResultNotices problem={problem} response={response} format={format} tones={["error", "info"]} />;
  }
  return (
    <>
      <SolutionBlock
        title={response.alternateSolution ? "Primera solución óptima" : undefined}
        solution={response.solution}
        format={format}
        notices={<ResultNotices problem={problem} response={response} format={format} tones={["info"]} />}
      />
      {response.alternateSolution && (
        <SolutionBlock title="Otra solución óptima" solution={response.alternateSolution} format={format} />
      )}
    </>
  );
}

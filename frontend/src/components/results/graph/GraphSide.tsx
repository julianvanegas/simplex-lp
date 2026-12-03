import { Fragment } from "react";
import type { ApplicableGraphical, Problem } from "@/lib/contract";
import { formatDecimal, formatRational, type NumberFormat } from "@/lib/numbers";
import { Formula, LinearExpression, LineName, RELATION_SYMBOL, twoVariableTerms, Variable, VariableList } from "@/components/math/Math";
import { ScrollBox } from "@/components/ui/ScrollBox";

/** Columna junto al gráfico: qué tiene de especial la región, las restricciones y la tabla de vértices. */
export function GraphSide({
  problem,
  graph,
  format,
  showOptimum,
  highlighted,
  onHover,
}: {
  problem: Problem;
  graph: ApplicableGraphical;
  format: NumberFormat;
  showOptimum: boolean;
  /** Vértice resaltado en el gráfico y en la tabla. */
  highlighted: string | undefined;
  onHover: (label: string | null) => void;
}) {
  const summary = graph.regionEmpty
    ? (
        <>
          No hay región factible: las restricciones no tienen puntos en común con{" "}
          <Formula><VariableList names={["x1", "x2"]} /> ≥ 0</Formula>.
        </>
      )
    : graph.status === "unbounded"
      ? "La función objetivo puede mejorar sin límite en una dirección factible."
    : graph.regionBounded
      ? null
      : "La región factible no está acotada: continúa más allá del área dibujada.";

  return (
    <div className="graph-side">
      {summary && <p className="graph-note">{summary}</p>}
      <ol className="constraint-key math">
        {problem.constraints.map(({ coefficients: [a, b], relation, rhs }, index) => (
          <li key={index} value={index + 1}>
            <LinearExpression terms={twoVariableTerms(formatDecimal(a), formatDecimal(b))} /> {RELATION_SYMBOL[relation]} {formatDecimal(rhs)}
          </li>
        ))}
      </ol>
      {graph.vertices.length > 0 && (
        <ScrollBox>
          <table className="data-table">
            <caption>Vértices de la región factible</caption>
            <thead>
              <tr>
                <th scope="col">Vértice</th>
                <th scope="col" className="num"><Variable name="x1" /></th>
                <th scope="col" className="num"><Variable name="x2" /></th>
                <th scope="col" className="num"><var>Z</var></th>
                <th scope="col">Rectas</th>
              </tr>
            </thead>
            <tbody>
              {graph.vertices.map((vertex) => (
                <tr
                  key={vertex.label}
                  className={[vertex.optimal && showOptimum ? "row-optimal" : "", highlighted === vertex.label ? "row-hover" : ""].join(" ").trim() || undefined}
                  onMouseEnter={() => onHover(vertex.label)}
                  onMouseLeave={() => onHover(null)}
                >
                  <th scope="row">{vertex.label}{vertex.optimal && showOptimum && <span className="optimal-tag"> óptimo</span>}</th>
                  <td className="num">{formatRational(vertex.x1, format)}</td>
                  <td className="num">{formatRational(vertex.x2, format)}</td>
                  <td className="num">{formatRational(vertex.z, format)}</td>
                  <td>
                    {vertex.lines.map((line, index) => (
                      <Fragment key={line}>{index > 0 && ", "}<LineName line={line} /></Fragment>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollBox>
      )}
    </div>
  );
}

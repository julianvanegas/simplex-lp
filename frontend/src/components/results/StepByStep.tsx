import { Fragment, type ReactNode } from "react";
import type {
  BigMResult,
  BigMValue,
  Iteration,
  PivotDecision,
  Problem,
  RowOperation,
  SolveResponse,
} from "@/lib/contract";
import {
  formatBigM,
  formatRational,
  negateBigM,
  type NumberFormat,
} from "@/lib/numbers";
import { BasicSolution, CycleNote, IterationArticle, PivotFacts, StepNote } from "@/components/results/Iteration";
import { ANCHOR_PREFIX, IterationBar, iterationId } from "@/components/results/IterationBar";
import { Formula, NoValue, Variable, VariableList } from "@/components/math/Math";
import { ScrollBox } from "@/components/ui/ScrollBox";
import { InitialBasis } from "@/components/results/StandardForm";

interface StepProps {
  format: NumberFormat;
}

function Operation({ operation, format }: StepProps & { operation: RowOperation }) {
  const name = (row: number) => `(${row})`;
  if (operation.kind === "scale") {
    return (
      <li>
        {name(operation.target)} ← {formatRational(operation.factor, format)} × {name(operation.source)}
      </li>
    );
  }
  const factor = formatBigM(operation.factor, format);
  const needsParens = /\s/.test(factor) || factor.startsWith("−");
  return (
    <li>
      {name(operation.target)} ← {name(operation.target)} + {needsParens ? `(${factor})` : factor} × {name(operation.source)}
    </li>
  );
}

function pivotOf(iteration: Iteration): PivotDecision | null {
  const decision = iteration.decision;
  return decision.type === "pivot" || decision.type === "alternate-pivot" ? decision : null;
}

function TableauTable({
  iteration,
  columns,
  sense,
  format,
}: StepProps & { iteration: Iteration; columns: string[]; sense: Problem["sense"] }) {
  const { tableau, decision } = iteration;
  const pivot = pivotOf(iteration);
  const enteringColumn = pivot?.enteringColumn ?? (decision.type === "unbounded" ? decision.enteringColumn : -1);
  const value = (v: BigMValue) => formatBigM(v, format);
  const columnClass = (j: number) => (j === enteringColumn ? "col-in" : undefined);

  return (
    <ScrollBox label={`Tabla de la iteración ${iteration.index}`} fadeStart={false}>
      <table className="tableau">
        <thead>
          <tr>
            <th scope="col" className="sticky-a">Ec.</th>
            <th scope="col" className="sticky-b">VB</th>
            <th scope="col"><var>Z</var></th>
            {columns.map((name, j) => (
              <th scope="col" key={name} className={columnClass(j)}><Variable name={name} /></th>
            ))}
            <th scope="col" className="rhs">Lado der.</th>
            <th scope="col">Razón</th>
          </tr>
        </thead>
        <tbody>
          <tr className="row-zero">
            <th scope="row" className="sticky-a">(0)</th>
            <th scope="row" className="sticky-b">{sense === "min" && "−"}<var>Z</var></th>
            <td>{tableau.objectiveRow.zCoefficient === 1 ? "1" : "−1"}</td>
            {tableau.objectiveRow.coefficients.map((coefficient, j) => (
              <td key={columns[j]} className={columnClass(j)}>{value(coefficient)}</td>
            ))}
            <td className="rhs">{value(tableau.objectiveRow.rhs)}</td>
            <td />
          </tr>
          {tableau.rows.map((row) => {
            const isPivotRow = pivot?.pivotRow === row.equation;
            return (
              <tr key={row.equation} className={isPivotRow ? "row-out" : undefined}>
                <th scope="row" className="sticky-a">({row.equation})</th>
                <th scope="row" className="sticky-b"><Variable name={row.basic} /></th>
                <td>0</td>
                {row.coefficients.map((coefficient, j) => {
                  const isPivot = isPivotRow && j === enteringColumn;
                  return (
                    <td key={columns[j]} className={isPivot ? "pivot-cell" : columnClass(j)}>
                      {formatRational(coefficient, format)}
                    </td>
                  );
                })}
                <td className="rhs">{formatRational(row.rhs, format)}</td>
                <td className={isPivotRow ? "ratio-min" : undefined}>
                  {row.ratio === null ? <NoValue /> : formatRational(row.ratio, format)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </ScrollBox>
  );
}

function DecisionSummary({ iteration, format }: StepProps & { iteration: Iteration }) {
  const { decision } = iteration;
  if (decision.type === "pivot" || decision.type === "alternate-pivot") {
    return (
      <>
        {decision.type === "alternate-pivot" && decision.firstOptimal && (
          <p className="verdict">
            Esta tabla ya es óptima. <Variable name={decision.entering} /> no es básica y tiene coeficiente 0 en el renglón (0):
            al entrar, <var>Z</var> no cambia y se llega a otra solución óptima.
          </p>
        )}
        <PivotFacts
          facts={[
            {
              kind: "in",
              label: "Entra",
              value: <Variable name={decision.entering} />,
              note: <>coeficiente <Formula>{formatBigM(decision.enteringCost, format)}</Formula></>,
            },
            {
              kind: "out",
              label: "Sale",
              value: <Variable name={decision.leaving} />,
              note: <>razón mínima <Formula>{formatRational(decision.minRatio, format)}</Formula></>,
            },
            {
              kind: "pivot",
              label: "Pivote",
              value: <Formula>{formatRational(decision.pivotValue, format)}</Formula>,
              note: <>ecuación ({decision.pivotRow})</>,
            },
          ]}
        />
        {decision.rule === "bland" && <StepNote>Regla de Bland activa: entra la variable elegible de menor subíndice.</StepNote>}
        {decision.enteringTie.length > 0 && (
          <StepNote>
            Empate para entrar entre <VariableList names={decision.enteringTie} />: se elige la de menor subíndice.
          </StepNote>
        )}
        {decision.leavingTie.length > 0 && (
          <StepNote>
            Empate en la razón mínima entre <VariableList names={decision.leavingTie} />: sale la de menor subíndice y la otra
            queda básica con valor 0.
          </StepNote>
        )}
      </>
    );
  }
  if (decision.type === "optimal" || decision.type === "alternate-optimal") {
    return (
      <p className="verdict">
        {decision.type === "alternate-optimal" ? "Otra solución óptima: " : "Solución óptima: "}
        ningún coeficiente del renglón (0) es negativo.
      </p>
    );
  }
  if (decision.type === "infeasible") {
    return (
      <p className="verdict verdict-stop">
        No hay más mejoras y <VariableList names={decision.artificials} /> sigue con valor positivo: el problema es infactible.
      </p>
    );
  }
  return (
    <p className="verdict verdict-stop">
      Debería entrar <Variable name={decision.entering} />, pero ningún coeficiente de su columna es positivo: no hay razón
      mínima y el problema no está acotado.
    </p>
  );
}

export function StepByStep({
  problem,
  response,
  result,
  format,
  expandOperations = false,
  methodSwitch,
}: StepProps & {
  problem: Problem;
  response: SolveResponse;
  result: BigMResult;
  expandOperations?: boolean;
  /** Selector del método, que va en la barra de iteraciones. */
  methodSwitch?: ReactNode;
}) {
  const columns = response.standardForm.variables.map((variable) => variable.name);
  return (
    <div className="steps">
      <IterationBar
        indices={result.iterations.map((iteration) => iteration.index)}
        idPrefix={ANCHOR_PREFIX.bigM}
        methodSwitch={methodSwitch}
        showKey={result.iterations.some((iteration) => pivotOf(iteration) !== null)}
      />
      <InitialBasis form={response.standardForm} explainPricing />
      {result.iterations.map((iteration) => {
        const objective = iteration.tableau.objectiveRow.rhs;
        const z = problem.sense === "min" ? negateBigM(objective) : objective;
        return (
          <IterationArticle
            key={iteration.index}
            id={iterationId(ANCHOR_PREFIX.bigM, iteration.index)}
            index={iteration.index}
            tags={[
              ...(iteration.index === 0 ? ["Tabla inicial"] : []),
              ...(iteration.phase === "alternate" ? ["Solución alternativa"] : []),
            ]}
          >
            {result.cycleDetectedAt === iteration.index && (
              <CycleNote />
            )}
            {iteration.operations && (
              <details className="operations" open={expandOperations || undefined}>
                <summary>Operaciones de fila aplicadas</summary>
                <ul className="math">
                  {iteration.operations.map((operation, index) => (
                    <Operation key={index} operation={operation} format={format} />
                  ))}
                </ul>
              </details>
            )}
            <TableauTable iteration={iteration} columns={columns} sense={problem.sense} format={format} />
            <BasicSolution z={<><var>Z</var> = {formatBigM(z, format)}</>}>
              {iteration.tableau.rows.map((row, index) => (
                <Fragment key={row.equation}>
                  {index > 0 && ", "}
                  <Variable name={row.basic} /> = {formatRational(row.rhs, format)}
                </Fragment>
              ))}
            </BasicSolution>
            <DecisionSummary iteration={iteration} format={format} />
          </IterationArticle>
        );
      })}
    </div>
  );
}

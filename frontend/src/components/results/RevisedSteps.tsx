import { Fragment, type ReactNode } from "react";
import type { Problem, RevisedIteration, RevisedResult, SolveResponse } from "@/lib/contract";
import { formatBigM, formatRational, negateBigM, type NumberFormat } from "@/lib/numbers";
import { BasicSolution, CycleNote, IterationArticle, PivotFacts } from "@/components/results/Iteration";
import { ANCHOR_PREFIX, IterationBar, iterationId } from "@/components/results/IterationBar";
import { B_INV, C_B, J, REDUCED_COST, X_B } from "@/components/results/revisedSymbols";
import { Formula, NoValue, Sym, Variable, VariableList } from "@/components/math/Math";
import { InitialBasis } from "@/components/results/StandardForm";
import { ScrollBox } from "@/components/ui/ScrollBox";

interface RevisedProps {
  format: NumberFormat;
}

/** Simplex revisado paso a paso: cada iteración se calcula a partir de B⁻¹. */
export function RevisedSteps({
  problem,
  response,
  result: revised,
  format,
  methodSwitch,
}: RevisedProps & { problem: Problem; response: SolveResponse; result: RevisedResult; methodSwitch?: ReactNode }) {
  return (
    <div className="steps revised">
      <IterationBar
        indices={revised.iterations.map((iteration) => iteration.index)}
        idPrefix={ANCHOR_PREFIX.revised}
        methodSwitch={methodSwitch}
        showKey={revised.iterations.some((iteration) => iteration.decision.type === "pivot" || iteration.decision.type === "alternate-pivot")}
      />
      <InitialBasis form={response.standardForm} explainPricing={false} />
      {revised.iterations.map((iteration) => (
        <RevisedStep
          key={iteration.index}
          iteration={iteration}
          cycle={revised.cycleDetectedAt === iteration.index}
          sense={problem.sense}
          format={format}
        />
      ))}
    </div>
  );
}

function RevisedStep({
  iteration,
  cycle,
  sense,
  format,
}: RevisedProps & { iteration: RevisedIteration; cycle: boolean; sense: Problem["sense"] }) {
  const { decision } = iteration;
  const pivot = decision.type === "pivot" || decision.type === "alternate-pivot" ? decision : null;
  const entering = pivot?.entering ?? (decision.type === "unbounded" ? decision.entering : null);
  const direction = iteration.enteringColumn;
  const z = sense === "min" ? negateBigM(iteration.objective) : iteration.objective;

  return (
    <IterationArticle
      id={iterationId(ANCHOR_PREFIX.revised, iteration.index)}
      index={iteration.index}
      tags={iteration.phase === "alternate" ? ["Solución alternativa"] : []}
    >
      {cycle && <CycleNote />}
      <ScrollBox label={`B⁻¹ y vectores de la iteración ${iteration.index} del simplex revisado`} fadeStart={false}>
        <table className="tableau">
          <thead>
            <tr>
              <th scope="col" className="sticky-a">VB</th>
              <th scope="col" className="sticky-b">{C_B}</th>
              <th scope="col" colSpan={iteration.basis.length}>{B_INV}</th>
              <th scope="col" className="rhs">{X_B} = {B_INV}<var>b</var></th>
              {/* Sin variable que entra (tabla óptima), d y la razón quedan vacías, pero las columnas se mantienen. */}
              <th scope="col" className={direction ? "col-in" : undefined}>
                <var>d</var> = {B_INV}<Sym sub={entering ? <Variable name={entering} /> : J}>a</Sym>
              </th>
              <th scope="col">Razón</th>
            </tr>
          </thead>
          <tbody>
            {iteration.basis.map((name, i) => {
              const leaving = pivot?.leaving === name;
              const ratio = iteration.ratios?.[i];
              return (
                <tr key={name} className={leaving ? "row-out" : undefined}>
                  <th scope="row" className="sticky-a"><Variable name={name} /></th>
                  <td className="sticky-b">{formatBigM(iteration.basicCosts[i], format)}</td>
                  {iteration.inverse[i].map((value, j) => (
                    <td key={j}>{formatRational(value, format)}</td>
                  ))}
                  <td className="rhs">{formatRational(iteration.values[i], format)}</td>
                  {direction ? (
                    <td className={leaving ? "pivot-cell" : "col-in"}>{formatRational(direction[i], format)}</td>
                  ) : (
                    <td><NoValue /></td>
                  )}
                  <td className={leaving ? "ratio-min" : undefined}>
                    {ratio == null ? <NoValue /> : formatRational(ratio, format)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </ScrollBox>
      <BasicSolution
        z={<><var>Z</var> = {sense === "min" ? "−" : ""}{C_B}·{X_B} = {formatBigM(z, format)}</>}
      >
          {REDUCED_COST} <span className="prose">de las no básicas:</span>{" "}
          {iteration.reducedCosts.map((reduced, index) => (
            <Fragment key={reduced.var}>
              {index > 0 && ", "}
              {reduced.var === entering ? (
                <strong>
                  <Variable name={reduced.var} />: {formatBigM(reduced.cost, format)}
                </strong>
              ) : (
                <>
                  <Variable name={reduced.var} />: {formatBigM(reduced.cost, format)}
                </>
              )}
            </Fragment>
          ))}
      </BasicSolution>
      <RevisedDecision iteration={iteration} format={format} />
    </IterationArticle>
  );
}

function RevisedDecision({ iteration, format }: RevisedProps & { iteration: RevisedIteration }) {
  const { decision } = iteration;
  if (decision.type === "pivot" || decision.type === "alternate-pivot") {
    return (
      <PivotFacts
        facts={[
          {
            kind: "in",
            label: "Entra",
            value: <Variable name={decision.entering} />,
            note: <Formula>{REDUCED_COST} = {formatBigM(decision.enteringCost, format)}</Formula>,
          },
          {
            kind: "out",
            label: "Sale",
            value: <Variable name={decision.leaving} />,
            note: <>razón mínima <Formula>{formatRational(decision.minRatio, format)}</Formula></>,
          },
          {
            kind: "pivot",
            label: "Nueva base",
            note: (
              <>
                se reemplaza la columna de <Variable name={decision.leaving} /> en <var>B</var> y se calcula la nueva{" "}
                <Formula>{B_INV}</Formula>
              </>
            ),
          },
        ]}
      />
    );
  }
  if (decision.type === "optimal" || decision.type === "alternate-optimal") {
    return <p className="verdict">Ningún costo reducido es negativo: la base actual es óptima.</p>;
  }
  if (decision.type === "infeasible") {
    return (
      <p className="verdict verdict-stop">
        Ningún costo reducido es negativo, pero <VariableList names={decision.artificials} /> sigue con valor positivo: el
        problema es infactible.
      </p>
    );
  }
  return (
    <p className="verdict verdict-stop">
      Debería entrar <Variable name={decision.entering} />, pero <Formula><var>d</var> = {B_INV}<Sym sub={J}>a</Sym></Formula> no tiene componentes positivas: no hay
      razón mínima y el problema no está acotado.
    </p>
  );
}

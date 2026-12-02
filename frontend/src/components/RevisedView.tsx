import { Fragment } from "react";
import type { MethodComparison, Problem, RevisedIteration, SolveResponse } from "@/lib/contract";
import { formatBigM, formatRational, negateBigM, type NumberFormat } from "@/lib/numbers";
import { Variable, VariableList } from "./Math";

interface RevisedProps {
  format: NumberFormat;
}

/** HU-17: el simplex revisado (HU-11) paso a paso y su comparación con la Gran M. */
export function RevisedView({
  problem,
  response,
  format,
}: RevisedProps & { problem: Problem; response: SolveResponse }) {
  const revised = response.revised;
  if (!revised) {
    return <p className="empty">El servidor no envió la comparación con el simplex revisado.</p>;
  }
  return (
    <div className="steps revised">
      <ComparisonSummary revised={revised} response={response} format={format} />
      <nav className="iteration-nav" aria-label="Ir a una iteración del simplex revisado">
        {revised.iterations.map((iteration) => (
          <a key={iteration.index} href={`#revisado-${iteration.index}`}>{iteration.index}</a>
        ))}
      </nav>
      {revised.iterations.map((iteration) => (
        <RevisedStep key={iteration.index} iteration={iteration} sense={problem.sense} format={format} />
      ))}
    </div>
  );
}

const STATUS_LABEL = { optimal: "Óptimo", infeasible: "Infactible", unbounded: "No acotado" } as const;

function yesNo(value: boolean) {
  return value ? "Sí" : "No";
}

function ComparisonSummary({
  revised,
  response,
  format,
}: RevisedProps & { revised: MethodComparison; response: SolveResponse }) {
  const bigMBases = response.iterations.map((iteration) => iteration.basis);
  const rows = Math.max(bigMBases.length, revised.iterations.length);
  return (
    <section className="comparison">
      <h2>Comparación con la Gran M</h2>
      <p>
        El simplex revisado no actualiza el tablero completo: en cada iteración guarda solo la inversa de la base, B⁻¹, y con
        ella calcula x<sub>B</sub> = B⁻¹b, los costos reducidos z<sub>j</sub> − c<sub>j</sub> = c<sub>B</sub>B⁻¹a<sub>j</sub> −
        c<sub>j</sub> y la columna d = B⁻¹a<sub>j</sub> de la variable que entra.
      </p>
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">Criterio</th>
            <th scope="col">Gran M (tablero)</th>
            <th scope="col">Simplex revisado</th>
            <th scope="col">¿Coinciden?</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Estado final</th>
            <td>{STATUS_LABEL[response.status]}</td>
            <td>{STATUS_LABEL[revised.status]}</td>
            <td>{yesNo(revised.sameStatus)}</td>
          </tr>
          <tr>
            <th scope="row">Valor óptimo de <var>Z</var></th>
            <td>{response.solution ? formatRational(response.solution.z, format) : "—"}</td>
            <td>{revised.solution ? formatRational(revised.solution.z, format) : "—"}</td>
            <td>{yesNo(revised.sameSolution)}</td>
          </tr>
          <tr>
            <th scope="row">Iteraciones (tablas)</th>
            <td>{response.iterations.length}</td>
            <td>{revised.iterations.length}</td>
            <td>{yesNo(response.iterations.length === revised.iterations.length)}</td>
          </tr>
          <tr>
            <th scope="row">Bases visitadas</th>
            <td colSpan={2}>Ver la tabla siguiente</td>
            <td>{yesNo(revised.sameBases)}</td>
          </tr>
        </tbody>
      </table>
      <table className="data-table">
        <caption>Base en cada iteración</caption>
        <thead>
          <tr>
            <th scope="col">Iteración</th>
            <th scope="col">Gran M</th>
            <th scope="col">Simplex revisado</th>
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: rows }, (_, index) => (
            <tr key={index}>
              <th scope="row">{index}</th>
              <td>{bigMBases[index] ? <VariableList names={bigMBases[index]} /> : "—"}</td>
              <td>{revised.iterations[index] ? <VariableList names={revised.iterations[index].basis} /> : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className={revised.sameSolution && revised.sameStatus ? "verdict" : "verdict verdict-stop"}>
        {revised.sameSolution && revised.sameStatus
          ? "Los dos métodos llegan al mismo resultado."
          : "Los dos métodos no llegan al mismo resultado."}{" "}
        {revised.sameBases
          ? "Además recorren las mismas bases: el revisado hace los mismos pivoteos, pero sin actualizar todo el tablero."
          : "Recorren bases distintas porque los empates se pueden resolver de otra manera."}
      </p>
    </section>
  );
}

function RevisedStep({
  iteration,
  sense,
  format,
}: RevisedProps & { iteration: RevisedIteration; sense: Problem["sense"] }) {
  const { decision } = iteration;
  const pivot = decision.type === "pivot" || decision.type === "alternate-pivot" ? decision : null;
  const entering = pivot?.entering ?? (decision.type === "unbounded" ? decision.entering : null);
  const direction = iteration.enteringColumn;
  const z = sense === "min" ? negateBigM(iteration.objective) : iteration.objective;

  return (
    <article id={`revisado-${iteration.index}`} className="iteration">
      <h2>
        Iteración {iteration.index}
        {iteration.index === 0 && <span> Base inicial</span>}
        {iteration.phase === "alternate" && <span> Solución alternativa</span>}
      </h2>
      <div
        className="table-scroll"
        tabIndex={0}
        role="group"
        aria-label={`B⁻¹ y vectores de la iteración ${iteration.index} del simplex revisado`}
      >
        <table className="tableau">
          <thead>
            <tr>
              <th scope="col" className="sticky-a">VB</th>
              <th scope="col" className="sticky-b">c<sub>B</sub></th>
              <th scope="col" colSpan={iteration.basis.length}>B⁻¹</th>
              <th scope="col" className="rhs">x<sub>B</sub> = B⁻¹b</th>
              {direction && (
                <th scope="col" className="col-in">
                  d = B⁻¹a<sub>{entering && <Variable name={entering} />}</sub>
                </th>
              )}
              {direction && <th scope="col">Razón</th>}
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
                  {direction && (
                    <td className={leaving ? "pivot-cell" : "col-in"}>{formatRational(direction[i], format)}</td>
                  )}
                  {direction && (
                    <td className={leaving ? "ratio-min" : undefined}>
                      {ratio == null ? "—" : formatRational(ratio, format)}
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="basic-solution math">
        <span>
          z<sub>j</sub> − c<sub>j</sub> de las no básicas:{" "}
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
        </span>
        <span className="current-z">
          <var>Z</var> = {sense === "min" ? "−" : ""}c<sub>B</sub>·x<sub>B</sub> = {formatBigM(z, format)}
        </span>
      </p>
      <RevisedDecision iteration={iteration} format={format} />
    </article>
  );
}

function RevisedDecision({ iteration, format }: RevisedProps & { iteration: RevisedIteration }) {
  const { decision } = iteration;
  if (decision.type === "pivot" || decision.type === "alternate-pivot") {
    return (
      <dl className="pivot-facts">
        <div className="fact-in">
          <dt>Entra</dt>
          <dd>
            <Variable name={decision.entering} /> <small>z<sub>j</sub> − c<sub>j</sub> = {formatBigM(decision.enteringCost, format)}</small>
          </dd>
        </div>
        <div className="fact-out">
          <dt>Sale</dt>
          <dd>
            <Variable name={decision.leaving} /> <small>razón mínima {formatRational(decision.minRatio, format)}</small>
          </dd>
        </div>
        <div className="fact-pivot">
          <dt>Nueva base</dt>
          <dd>
            <small>se reemplaza la columna de <Variable name={decision.leaving} /> en B y se calcula la nueva B⁻¹</small>
          </dd>
        </div>
      </dl>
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
      Debería entrar <Variable name={decision.entering} />, pero d = B⁻¹a<sub>j</sub> no tiene componentes positivas: no hay
      razón mínima y el problema no está acotado.
    </p>
  );
}

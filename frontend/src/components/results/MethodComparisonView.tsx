import type { BigMResult, MethodComparison, RevisedResult, SolveResponse } from "@/lib/contract";
import { METHOD_ORDER, METHODS, methodResult } from "@/lib/methods";
import { formatRational, type NumberFormat } from "@/lib/numbers";
import { B_INV, C_B, J, REDUCED_COST, X_B } from "@/components/results/revisedSymbols";
import { Formula, NoValue, Sym, VariableList } from "@/components/math/Math";
import { Alert } from "@/components/ui/Alert";

interface ComparisonProps {
  format: NumberFormat;
}

/** Comparación de la Gran M y el simplex revisado sobre el mismo problema. */
export function MethodComparisonView({ response, format }: ComparisonProps & { response: SolveResponse }) {
  const { bigM, revised, comparison } = response;
  if (bigM && revised && comparison) {
    return <ComparisonSummary bigM={bigM} revised={revised} comparison={comparison} format={format} />;
  }
  const failed = METHOD_ORDER.filter((method) => !methodResult(response, method));
  return (
    <Alert tone="info" title="No hay comparación entre los métodos">
      <p>No se pudo resolver por {failed.map((method) => METHODS[method].inSentence).join(" ni por ")}.</p>
    </Alert>
  );
}

const STATUS_LABEL = { optimal: "Óptimo", infeasible: "Infactible", unbounded: "No acotado" } as const;

function ComparisonSummary({
  bigM,
  revised,
  comparison,
  format,
}: ComparisonProps & { bigM: BigMResult; revised: RevisedResult; comparison: MethodComparison }) {
  const bigMBases = bigM.iterations.map((iteration) => iteration.basis);
  const rows = Math.max(bigMBases.length, revised.iterations.length);
  return (
    <section className="comparison">
      <p>El mismo problema se resolvió con dos métodos, a partir de la misma forma estándar:</p>
      <ul className="prep-notes">
        <li>
          <strong>{METHODS.bigm.full}:</strong> en cada pivoteo actualiza el tablero completo con operaciones entre filas.
        </li>
        <li>
          <strong>{METHODS.revised.full}:</strong> no actualiza el tablero completo. En cada iteración guarda solo la inversa de
          la base, <Formula>{B_INV}</Formula>, y con ella calcula <Formula>{X_B} = {B_INV}<var>b</var></Formula>, los costos
          reducidos <Formula>{REDUCED_COST} = {C_B}{B_INV}<Sym sub={J}>a</Sym> − <Sym sub={J}>c</Sym></Formula> y la columna{" "}
          <Formula><var>d</var> = {B_INV}<Sym sub={J}>a</Sym></Formula> de la variable que entra.
        </li>
      </ul>
      <table className="data-table">
        <caption>Resultado de cada método</caption>
        <thead>
          <tr>
            <th scope="col">Criterio</th>
            {METHOD_ORDER.map((method) => <th key={method} scope="col">{METHODS[method].short}</th>)}
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Estado final</th>
            <td>{STATUS_LABEL[bigM.status]}</td>
            <td>{STATUS_LABEL[revised.status]}</td>
          </tr>
          <tr>
            <th scope="row">Valor óptimo de <var>Z</var></th>
            <td>{bigM.solution ? formatRational(bigM.solution.z, format) : <NoValue />}</td>
            <td>{revised.solution ? formatRational(revised.solution.z, format) : <NoValue />}</td>
          </tr>
          <tr>
            <th scope="row">Iteraciones</th>
            <td>{bigM.iterations.length}</td>
            <td>{revised.iterations.length}</td>
          </tr>
        </tbody>
      </table>
      <table className="data-table">
        <caption>Base en cada iteración</caption>
        <thead>
          <tr>
            <th scope="col">Iteración</th>
            {METHOD_ORDER.map((method) => <th key={method} scope="col">{METHODS[method].short}</th>)}
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: rows }, (_, index) => (
            <tr key={index}>
              <th scope="row">{index}</th>
              <td>{bigMBases[index] ? <VariableList names={bigMBases[index]} /> : <NoValue />}</td>
              <td>{revised.iterations[index] ? <VariableList names={revised.iterations[index].basis} /> : <NoValue />}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className={comparison.sameSolution && comparison.sameStatus ? "verdict" : "verdict verdict-stop"}>
        {comparison.sameSolution && comparison.sameStatus
          ? "Los dos métodos llegan al mismo resultado."
          : "Los dos métodos no llegan al mismo resultado."}{" "}
        {comparison.sameBases
          ? "Además recorren las mismas bases: hacen los mismos pivoteos, aunque cada uno guarda datos distintos."
          : "Recorren bases distintas porque los empates se pueden resolver de otra manera."}
      </p>
    </section>
  );
}

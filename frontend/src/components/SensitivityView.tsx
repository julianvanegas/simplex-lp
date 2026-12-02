import type { SolveResponse } from "@/lib/contract";
import { formatSolver, isZero, negate } from "@/lib/numbers";
import { Variable } from "./Math";

type SensitivityData = NonNullable<SolveResponse["sensitivity"]>;
type VariableSensitivity = SensitivityData["variables"][number];
type ConstraintSensitivity = SensitivityData["constraints"][number];

function formatAllowable(value: string | null): string {
  return value === null ? "sin límite" : formatSolver(value);
}

function interpretVariable(variable: VariableSensitivity): string {
  const effect = isZero(variable.finalValue)
    ? "subir su coeficiente objetivo una unidad no cambia Z"
    : `subir su coeficiente objetivo una unidad cambia Z en ${formatSolver(variable.finalValue)}`;

  return (
    `Dentro del rango permisible, ${effect}. El coeficiente puede aumentar ` +
    `${formatAllowable(variable.allowableIncrease)} o disminuir ` +
    `${formatAllowable(variable.allowableDecrease)} sin cambiar la base óptima.`
  );
}

function interpretConstraint(constraint: ConstraintSensitivity): string {
  let effect: string;
  if (isZero(constraint.shadowPrice)) {
    effect =
      "su precio sombra es 0: una unidad adicional en el lado derecho no cambia Z dentro del rango permisible.";
  } else {
    const decreasesZ = constraint.shadowPrice.startsWith("-");
    const magnitude = decreasesZ ? negate(constraint.shadowPrice) : constraint.shadowPrice;
    effect =
      `su precio sombra es ${formatSolver(constraint.shadowPrice)}: ` +
      `una unidad adicional permitida en el lado derecho ${decreasesZ ? "disminuye" : "aumenta"} ` +
      `Z en ${formatSolver(magnitude)}.`;
  }

  return (
    `${effect} El lado derecho puede aumentar ${formatAllowable(constraint.allowableIncrease)} ` +
    `o disminuir ${formatAllowable(constraint.allowableDecrease)} sin cambiar la base óptima.`
  );
}

export function SensitivityView({ response }: { response: SolveResponse }) {
  const { sensitivity } = response;
  if (!sensitivity) {
    return (
      <p className="empty">
        El análisis de sensibilidad parte de una solución óptima, y este problema no tiene ninguna.
      </p>
    );
  }
  const criticalResources = sensitivity.constraints.filter((constraint, index) => {
    const solutionConstraint = response.solution?.constraints.find(
      (row) => row.index === index + 1,
    );
    return (
      !isZero(constraint.shadowPrice) &&
      (!solutionConstraint || isZero(solutionConstraint.amount))
    );
  });

  return (
    <div className="sensitivity">
      <h2>Informe de sensibilidad</h2>
      <p className="hint">
        Valores sobre la <var>Z</var> original, con el formato de Solver de Excel. 1E+30 significa sin límite.
      </p>
      <section aria-labelledby="critical-resources-title">
        <h3 id="critical-resources-title">Resumen de recursos críticos</h3>
        {criticalResources.length > 0 ? (
          <p>
            Las restricciones {criticalResources.map((constraint) => constraint.name).join(", ")} son
            críticas: tienen precio sombra distinto de cero y su cambio puede modificar Z dentro del
            rango permisible.
          </p>
        ) : (
          <p>No hay restricciones activas con precio sombra distinto de cero.</p>
        )}
      </section>
      <div className="table-scroll">
        <table className="data-table solver-table">
          <caption>Celdas de variables</caption>
          <thead>
            <tr>
              <th scope="col">Nombre</th>
              <th scope="col" className="num">Valor final</th>
              <th scope="col" className="num">Costo reducido</th>
              <th scope="col" className="num">Coeficiente objetivo</th>
              <th scope="col" className="num">Aumento permisible</th>
              <th scope="col" className="num">Reducción permisible</th>
            </tr>
          </thead>
          <tbody>
            {sensitivity.variables.map((variable) => (
              <tr key={variable.name}>
                <th scope="row"><Variable name={variable.name} /></th>
                <td className="num">{formatSolver(variable.finalValue)}</td>
                <td className="num">{formatSolver(variable.reducedCost)}</td>
                <td className="num">{formatSolver(variable.objectiveCoefficient)}</td>
                <td className="num">{formatSolver(variable.allowableIncrease)}</td>
                <td className="num">{formatSolver(variable.allowableDecrease)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <section aria-labelledby="variable-interpretations-title">
        <h3 id="variable-interpretations-title">Interpretación de los coeficientes objetivo</h3>
        <ul>
          {sensitivity.variables.map((variable) => (
            <li key={variable.name}>
              <Variable name={variable.name} />: {interpretVariable(variable)}
            </li>
          ))}
        </ul>
      </section>
      <div className="table-scroll">
        <table className="data-table solver-table">
          <caption>Restricciones</caption>
          <thead>
            <tr>
              <th scope="col">Nombre</th>
              <th scope="col" className="num">Valor final</th>
              <th scope="col" className="num">Precio sombra</th>
              <th scope="col" className="num">Lado derecho</th>
              <th scope="col" className="num">Aumento permisible</th>
              <th scope="col" className="num">Reducción permisible</th>
            </tr>
          </thead>
          <tbody>
            {sensitivity.constraints.map((constraint, index) => (
              <tr key={constraint.name}>
                <th scope="row">Restricción {index + 1}</th>
                <td className="num">{formatSolver(constraint.finalValue)}</td>
                <td className="num">{formatSolver(constraint.shadowPrice)}</td>
                <td className="num">{formatSolver(constraint.rhs)}</td>
                <td className="num">{formatSolver(constraint.allowableIncrease)}</td>
                <td className="num">{formatSolver(constraint.allowableDecrease)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <section aria-labelledby="constraint-interpretations-title">
        <h3 id="constraint-interpretations-title">Interpretación por restricción</h3>
        <ul>
          {sensitivity.constraints.map((constraint) => (
            <li key={constraint.name}>
              {constraint.name}: {interpretConstraint(constraint)}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

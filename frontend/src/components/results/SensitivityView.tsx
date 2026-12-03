import type { ReactNode } from "react";
import type { Sense, SolveResponse } from "@/lib/contract";
import { formatSensitivity, type NumberFormat } from "@/lib/numbers";
import {
  constraintNote,
  criticalConstraints,
  variableNote,
  type ConstraintNote,
  type VariableNote,
} from "@/lib/sensitivityNotes";
import { InfoTip } from "@/components/ui/InfoTip";
import { Heading, HeadingLevel } from "@/components/ui/Heading";
import { Formula, Variable } from "@/components/math/Math";
import { ScrollBox } from "@/components/ui/ScrollBox";

/** Valor dentro de un texto, en letra de fórmula. */
function value(amount: string, format: NumberFormat): ReactNode {
  return <Formula>{formatSensitivity(amount, format)}</Formula>;
}

function formatAllowable(amount: string | null, format: NumberFormat): ReactNode {
  return amount === null ? "sin límite" : value(amount, format);
}

/** Número de restricción como en el resto de la app: (1), (2)… */
function constraintLabel(index: number): string {
  return `(${index + 1})`;
}

/** "(1)", "(1) y (3)", "(1), (2) y (3)". */
function joinLabels(labels: string[]): string {
  return labels.length > 1 ? `${labels.slice(0, -1).join(", ")} y ${labels.at(-1)}` : labels[0];
}

function VariableText({ note, format }: { note: VariableNote; format: NumberFormat }) {
  return (
    <>
      Dentro del rango permisible, subir su coeficiente objetivo una unidad{" "}
      {note.zChange === null ? <>no cambia <var>Z</var></> : <>cambia <var>Z</var> en {value(note.zChange, format)}</>}. El
      coeficiente puede aumentar {formatAllowable(note.increase, format)} o disminuir {formatAllowable(note.decrease, format)} sin
      cambiar la base óptima.
    </>
  );
}

function ConstraintText({ note, format }: { note: ConstraintNote; format: NumberFormat }) {
  const { effect } = note;
  return (
    <>
      {effect.direction === "none" ? (
        <>
          su precio sombra es <Formula>0</Formula>: una unidad más en el lado derecho no cambia <var>Z</var> dentro del
          rango permisible.
        </>
      ) : (
        <>
          su precio sombra es {value(note.shadowPrice, format)}: una unidad más en el lado derecho{" "}
          {effect.direction === "decreases" ? "disminuye" : "aumenta"} <var>Z</var> en {value(effect.amount, format)}.
        </>
      )}{" "}
      El lado derecho puede aumentar {formatAllowable(note.increase, format)} o disminuir{" "}
      {formatAllowable(note.decrease, format)} sin que cambie su precio sombra.
    </>
  );
}

export function SensitivityView({
  response,
  sense,
  format,
}: {
  response: SolveResponse;
  sense: Sense;
  format: NumberFormat;
}) {
  const { sensitivity } = response;
  if (!sensitivity) {
    return (
      <p className="empty">
        El análisis de sensibilidad parte de una solución óptima, y este problema no tiene ninguna.
      </p>
    );
  }
  const criticalResources = criticalConstraints(sensitivity, response.solution);
  const criticalText = joinLabels(criticalResources.map(constraintLabel));

  return (
    <div className="sensitivity">
      {/* Al minimizar, el paso a paso trabaja con −Z; el informe, con la Z que escribió el usuario. */}
      {sense === "min" && (
        <div className="corner-tip">
          <InfoTip
            id="sensitivity-help"
            label="Información del informe de sensibilidad"
            text={
              <>
                Los valores corresponden a la <var>Z</var> original (minimizar), no a −<var>Z</var> del paso a paso.
              </>
            }
          />
        </div>
      )}
      <section aria-labelledby="critical-resources-title">
        <Heading id="critical-resources-title">Resumen de recursos críticos</Heading>
        {criticalResources.length > 0 ? (
          <p>
            {criticalResources.length === 1 ? `La restricción ${criticalText} es crítica: tiene` : `Las restricciones ${criticalText} son críticas: tienen`}{" "}
            precio sombra distinto de cero y su cambio puede modificar <var>Z</var> dentro del rango permisible.
          </p>
        ) : (
          <p>No hay restricciones activas con precio sombra distinto de cero.</p>
        )}
      </section>
      <section className="sensitivity-group" aria-labelledby="decision-variables-title">
        <Heading id="decision-variables-title">Variables de decisión</Heading>
        <ScrollBox>
          <table className="data-table solver-table" aria-labelledby="decision-variables-title">
            <thead>
              <tr>
                <th scope="col">Variable</th>
                <th scope="col" className="num">Valor</th>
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
                  <td className="num">{formatSensitivity(variable.finalValue, format)}</td>
                  <td className="num">{formatSensitivity(variable.reducedCost, format)}</td>
                  <td className="num">{formatSensitivity(variable.objectiveCoefficient, format)}</td>
                  <td className="num">{formatSensitivity(variable.allowableIncrease, format)}</td>
                  <td className="num">{formatSensitivity(variable.allowableDecrease, format)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollBox>
        <HeadingLevel>
          <section aria-labelledby="variable-interpretations-title">
            <Heading id="variable-interpretations-title">Interpretación por variable</Heading>
            <ul>
              {sensitivity.variables.map((variable) => (
                <li key={variable.name}>
                  <Variable name={variable.name} />: <VariableText note={variableNote(variable)} format={format} />
                </li>
              ))}
            </ul>
          </section>
        </HeadingLevel>
      </section>
      <section className="sensitivity-group" aria-labelledby="constraints-title">
        <Heading id="constraints-title">Restricciones</Heading>
        <ScrollBox>
          <table className="data-table solver-table" aria-labelledby="constraints-title">
            <thead>
              <tr>
                <th scope="col">Restricción</th>
                <th scope="col" className="num">Lado izquierdo</th>
                <th scope="col" className="num">Precio sombra</th>
                <th scope="col" className="num">Lado derecho</th>
                <th scope="col" className="num">Aumento permisible</th>
                <th scope="col" className="num">Reducción permisible</th>
              </tr>
            </thead>
            <tbody>
              {sensitivity.constraints.map((constraint, index) => (
                <tr key={constraint.name}>
                  <th scope="row">{constraintLabel(index)}</th>
                  <td className="num">{formatSensitivity(constraint.finalValue, format)}</td>
                  <td className="num">{formatSensitivity(constraint.shadowPrice, format)}</td>
                  <td className="num">{formatSensitivity(constraint.rhs, format)}</td>
                  <td className="num">{formatSensitivity(constraint.allowableIncrease, format)}</td>
                  <td className="num">{formatSensitivity(constraint.allowableDecrease, format)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollBox>
        <HeadingLevel>
          <section aria-labelledby="constraint-interpretations-title">
            <Heading id="constraint-interpretations-title">Interpretación por restricción</Heading>
            <ul>
              {sensitivity.constraints.map((constraint, index) => (
                <li key={constraint.name}>
                  Restricción {constraintLabel(index)}: <ConstraintText note={constraintNote(constraint)} format={format} />
                </li>
              ))}
            </ul>
          </section>
        </HeadingLevel>
      </section>
    </div>
  );
}

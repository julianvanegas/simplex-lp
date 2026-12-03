import { type ChangeEvent, type CSSProperties, type Ref } from "react";
import type { Relation, Sense } from "@/lib/contract";
import { MAX_DIMENSION, type ProblemDraft } from "@/lib/validation";
import { RELATION_SYMBOL, Variable } from "@/components/math/Math";

type ConstraintDraft = ProblemDraft["constraints"][number];

const RELATIONS: Relation[] = ["<=", ">=", "="];

/** Atributos comunes de una celda del formulario; `field` es el id que usan los errores para enlazarla. */
function cellProps(field: string, label: string, value: string, invalid: ReadonlySet<string>) {
  return {
    id: `field-${field}`,
    className: "cell",
    type: "text" as const,
    value,
    autoComplete: "off",
    spellCheck: false,
    "aria-label": label,
    "aria-invalid": invalid.has(field) || undefined,
    size: 5,
  };
}

/**
 * Las ecuaciones del problema en una sola cuadrícula: función objetivo, restricciones, no negatividad
 * y el botón de agregar fila. Cada fila ocupa las mismas columnas, así los términos quedan alineados.
 */
export function Equations({
  draft,
  invalid,
  addButtonRef,
  onChange,
  onAddRow,
  onRemoveRow,
}: {
  draft: ProblemDraft;
  /** Campos con error, marcados con `aria-invalid`. */
  invalid: ReadonlySet<string>;
  addButtonRef: Ref<HTMLButtonElement>;
  onChange: (draft: ProblemDraft) => void;
  onAddRow: () => void;
  onRemoveRow: (index: number) => void;
}) {
  const variableNames = draft.objective.map((_, j) => `x${j + 1}`);

  const setObjective = (j: number) => (event: ChangeEvent<HTMLInputElement>) => {
    const objective = [...draft.objective];
    objective[j] = event.target.value;
    onChange({ ...draft, objective });
  };

  const setConstraint = (i: number) => (constraint: ConstraintDraft) =>
    onChange({ ...draft, constraints: draft.constraints.map((current, index) => (index === i ? constraint : current)) });

  return (
    <div className="equation-scroll">
      <div className="equations" style={{ "--variables": draft.objective.length } as CSSProperties}>
        <select
          className="row-label"
          aria-label="Tipo de optimización"
          value={draft.sense}
          onChange={(event) => onChange({ ...draft, sense: event.target.value as Sense })}
        >
          <option value="max">Maximizar</option>
          <option value="min">Minimizar</option>
        </select>
        <span className="row-marker"><var>Z</var> =</span>
        {draft.objective.map((value, j) => (
          <span className="term" key={variableNames[j]}>
            {j > 0 && <span className="plus">+</span>}
            <input
              {...cellProps(`c-${j}`, `Coeficiente de x${j + 1} en la función objetivo`, value, invalid)}
              onChange={setObjective(j)}
            />
            <Variable name={variableNames[j]} />
          </span>
        ))}
        <span />
        <span />
        <span />
        <span className="row-space" />

        {draft.constraints.map((constraint, i) => (
          <ConstraintRow
            key={i}
            index={i}
            constraint={constraint}
            variableNames={variableNames}
            invalid={invalid}
            removable={draft.constraints.length > 1}
            onChange={setConstraint(i)}
            onRemove={() => onRemoveRow(i)}
          />
        ))}

        <span className="row-empty" />
        <span />
        {variableNames.map((name, j) => (
          <span className="term term-fixed" key={name}>
            {j > 0 && <span className="plus">,</span>}
            <span className="cell-blank" />
            <Variable name={name} />
          </span>
        ))}
        <span className="relation relation-fixed">≥</span>
        <span className="cell cell-fixed">0</span>
        <span />

        <span className="row-empty" />
        <button
          ref={addButtonRef}
          type="button"
          className="button-quiet row-add"
          disabled={draft.constraints.length >= MAX_DIMENSION}
          onClick={onAddRow}
        >
          Agregar restricción
        </button>
      </div>
    </div>
  );
}

function ConstraintRow({
  index: i,
  constraint,
  variableNames,
  invalid,
  removable,
  onChange,
  onRemove,
}: {
  index: number;
  constraint: ConstraintDraft;
  variableNames: string[];
  invalid: ReadonlySet<string>;
  removable: boolean;
  onChange: (constraint: ConstraintDraft) => void;
  onRemove: () => void;
}) {
  const setCoefficient = (j: number) => (event: ChangeEvent<HTMLInputElement>) => {
    const coefficients = [...constraint.coefficients];
    coefficients[j] = event.target.value;
    onChange({ ...constraint, coefficients });
  };

  return (
    <>
      {i === 0 ? <span className="row-label subject-label">Sujeto a</span> : <span className="row-empty" />}
      <span className="row-marker row-number">({i + 1})</span>
      {constraint.coefficients.map((value, j) => (
        <span className="term" key={variableNames[j]}>
          {j > 0 && <span className="plus">+</span>}
          <input
            {...cellProps(`a-${i}-${j}`, `Coeficiente de x${j + 1} en la restricción ${i + 1}`, value, invalid)}
            onChange={setCoefficient(j)}
          />
          <Variable name={variableNames[j]} />
        </span>
      ))}
      <select
        className="relation"
        aria-label={`Relación de la restricción ${i + 1}`}
        value={constraint.relation}
        onChange={(event) => onChange({ ...constraint, relation: event.target.value as Relation })}
      >
        {RELATIONS.map((relation) => (
          <option key={relation} value={relation}>
            {RELATION_SYMBOL[relation]}
          </option>
        ))}
      </select>
      <input
        {...cellProps(`b-${i}`, `Lado derecho de la restricción ${i + 1}`, constraint.rhs, invalid)}
        onChange={(event) => onChange({ ...constraint, rhs: event.target.value })}
      />
      {removable ? (
        <button
          type="button"
          className="icon-button icon-button-sm row-remove"
          aria-label={`Quitar la restricción ${i + 1}`}
          title="Quitar restricción"
          onClick={onRemove}
        >
          <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
            <path d="M3.5 3.5l9 9m0-9l-9 9" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
          </svg>
        </button>
      ) : (
        <span />
      )}
    </>
  );
}

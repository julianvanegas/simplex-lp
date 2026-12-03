import { Fragment, type ReactNode } from "react";
import type { Relation } from "@/lib/contract";

export const RELATION_SYMBOL: Record<Relation, string> = { "<=": "≤", ">=": "≥", "=": "=" };

/**
 * Símbolo de fórmula en itálica, con subíndice o exponente opcional: c_B, B⁻¹, a_j.
 * El subíndice va recto (índices como B o 1); si es una letra, se pasa como <var>.
 */
export function Sym({ children, sub, sup }: { children: string; sub?: ReactNode; sup?: ReactNode }) {
  return (
    <>
      <var>
        {children}
        {sub !== undefined && <sub>{sub}</sub>}
      </var>
      {sup !== undefined && <sup>{sup}</sup>}
    </>
  );
}

/** Fórmula o valor numérico dentro de un texto: va en la letra de fórmula, con cifras alineadas. */
export function Formula({ children }: { children: ReactNode }) {
  return <span className="math formula">{children}</span>;
}

/**
 * Texto plano (mensajes de validación, del archivo o del servidor) con las reglas de fórmula:
 * cada variable (x1, S2, A3) va con su subíndice y en itálica, y "restricción 2" se escribe "restricción (2)"
 * como en el resto de la app.
 */
export function MathText({ text }: { text: string }) {
  const parts = text.split(/\b([xSAR]\d+)\b|(?<=[Rr]estricci[oó]n )(\d+)\b/);
  return (
    <>
      {parts.map((part, index) => {
        if (part === undefined || part === "") return null;
        if (index % 3 === 1) return <Variable key={index} name={part} />;
        if (index % 3 === 2) return <Fragment key={index}>({part})</Fragment>;
        return <Fragment key={index}>{part}</Fragment>;
      })}
    </>
  );
}

/**
 * Celda sin valor (una razón que no existe, un Z que no se alcanzó): se ve vacía,
 * pero el lector de pantalla dice "No aplica" en lugar de saltarla en silencio.
 */
export function NoValue() {
  return <span className="visually-hidden">No aplica</span>;
}

/** Muestra un nombre como x1, S2 o R3 con su subíndice. */
export function Variable({ name }: { name: string }) {
  const match = /^([A-Za-z]+)(\d+)$/.exec(name);
  if (!match) return <var>{name}</var>;
  return (
    <var>
      {match[1]}
      <sub>{match[2]}</sub>
    </var>
  );
}

export function VariableList({ names }: { names: string[] }) {
  return (
    <>
      {names.map((name, index) => (
        <Fragment key={name}>
          {index > 0 && (index === names.length - 1 ? " y " : ", ")}
          <Variable name={name} />
        </Fragment>
      ))}
    </>
  );
}

/** Convierte "x1=0" en la etiqueta del eje y "R2" en el número de restricción. */
export function LineName({ line }: { line: string }) {
  if (line === "x1=0") return <><Variable name="x1" /> = 0</>;
  if (line === "x2=0") return <><Variable name="x2" /> = 0</>;
  return <>({line.slice(1)})</>;
}

interface Term {
  name: string;
  /** Coeficiente ya formateado, con signo − si es negativo. */
  coefficient: string;
}

/** Términos a·x₁ + b·x₂ de una recta del gráfico, sin los coeficientes 0. */
export function twoVariableTerms(a: string, b: string): Term[] {
  return [
    { name: "x1", coefficient: a },
    { name: "x2", coefficient: b },
  ].filter((term) => term.coefficient !== "0");
}

/** Escribe una combinación lineal: 3x₁ − x₂ + S₁. */
export function LinearExpression({ terms }: { terms: Term[] }) {
  if (terms.length === 0) return <>0</>;
  return (
    <>
      {terms.map((term, index) => {
        const composite = /\s/.test(term.coefficient);
        const negative = term.coefficient.startsWith("−") && !composite;
        const magnitude = negative ? term.coefficient.slice(1) : term.coefficient;
        const shown = magnitude === "1" ? "" : composite ? `(${magnitude})` : magnitude;
        const sign = negative ? "−" : "+";
        return (
          <Fragment key={term.name}>
            {index > 0 ? ` ${sign} ` : negative ? "−" : ""}
            {shown}
            <Variable name={term.name} />
          </Fragment>
        );
      })}
    </>
  );
}

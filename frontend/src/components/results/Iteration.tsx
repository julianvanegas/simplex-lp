import type { ReactNode } from "react";
import { Heading, HeadingTag } from "@/components/ui/Heading";

/** Una iteración del paso a paso, con su título y etiquetas ("Tabla inicial", "Solución alternativa"). */
export function IterationArticle({
  id,
  index,
  tags = [],
  children,
}: {
  id: string;
  index: number;
  tags?: string[];
  children: ReactNode;
}) {
  return (
    <article id={id} className="iteration">
      <Heading>
        Iteración {index}
        {tags.map((tag) => (
          <HeadingTag key={tag}>{tag}</HeadingTag>
        ))}
      </Heading>
      {children}
    </article>
  );
}

/** Valores de la iteración en letra de fórmula, con Z alineada a la derecha. */
export function BasicSolution({ children, z }: { children: ReactNode; z: ReactNode }) {
  return (
    <p className="basic-solution math">
      <span>{children}</span>
      <span className="current-z">{z}</span>
    </p>
  );
}

export interface PivotFact {
  kind: "in" | "out" | "pivot";
  label: string;
  value?: ReactNode;
  /** Dato secundario en letra pequeña, como la razón mínima. */
  note?: ReactNode;
}

/** Qué entra, qué sale y el pivote, con los mismos colores de la tabla. */
export function PivotFacts({ facts }: { facts: PivotFact[] }) {
  return (
    <dl className="pivot-facts">
      {facts.map((fact) => (
        <div key={fact.kind} className={`fact-${fact.kind}`}>
          <dt>{fact.label}</dt>
          <dd>
            {fact.value}
            {fact.value !== undefined && fact.note !== undefined && " "}
            {fact.note !== undefined && <small>{fact.note}</small>}
          </dd>
        </div>
      ))}
    </dl>
  );
}

/** Nota breve del paso a paso (regla de Bland, empates, ciclo): explica la decisión, no es una advertencia. */
export function StepNote({ children }: { children: ReactNode }) {
  return <p className="tie-note">{children}</p>;
}

/** Nota de la iteración en que se repite una base; la usan los dos métodos. */
export function CycleNote() {
  return <StepNote>Se detectó un ciclo: esta base ya había aparecido. Desde aquí se aplica la regla de Bland.</StepNote>;
}

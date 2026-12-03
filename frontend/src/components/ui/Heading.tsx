"use client";

import { createContext, useContext, type ReactNode } from "react";

/**
 * Nivel de los títulos de una sección. Por omisión es 3: h1 es la app y h2 las zonas
 * (planteamiento, resultados, asistente), así que las secciones de una pestaña empiezan en h3.
 */
const LevelContext = createContext(3);

/** Baja un nivel los títulos de su contenido; por ejemplo, las iteraciones bajo el nombre del método en el PDF. */
export function HeadingLevel({ children }: { children: ReactNode }) {
  const level = useContext(LevelContext);
  return <LevelContext.Provider value={Math.min(level + 1, 6)}>{children}</LevelContext.Provider>;
}

/** Título con el nivel que le corresponde según dónde está, para no fijar h2, h3… a mano. */
export function Heading({ id, className, children }: { id?: string; className?: string; children: ReactNode }) {
  const Tag = `h${useContext(LevelContext)}` as "h3";
  return (
    <Tag id={id} className={className}>
      {children}
    </Tag>
  );
}

/** Etiqueta secundaria de un título, como "Tabla inicial" junto a "Iteración 0". */
export function HeadingTag({ children }: { children: ReactNode }) {
  return <span className="heading-tag">{children}</span>;
}

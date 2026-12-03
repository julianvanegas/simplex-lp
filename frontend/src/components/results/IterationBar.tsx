import type { ReactNode } from "react";

/** Prefijo de los anclajes de cada método: #gran-m-3, #sx-rev-3. */
export const ANCHOR_PREFIX = { bigM: "gran-m", revised: "sx-rev" } as const;

/** Id de la iteración `index`; lo usan el menú (enlace) y la iteración (destino). */
export function iterationId(prefix: string, index: number): string {
  return `${prefix}-${index}`;
}

/** Fila "Método:" con el selector; su etiqueta visible es el nombre accesible del grupo. */
export function MethodRow({ idPrefix, children }: { idPrefix: string; children: ReactNode }) {
  return (
    <div className="method-row" role="group" aria-labelledby={`${idPrefix}-method-label`}>
      <span id={`${idPrefix}-method-label`} className="bar-label">Método:</span>
      {children}
    </div>
  );
}

/**
 * Controles del paso a paso: selector del método (salvo en el PDF), menú de iteraciones y leyenda de colores.
 * Solo el menú de iteraciones y la leyenda quedan fijos arriba al hacer scroll; el método se desplaza con la página.
 * Las etiquetas visibles ("Método:", "Iteraciones:") son también el nombre accesible de cada grupo.
 */
export function IterationBar({
  indices,
  idPrefix,
  methodSwitch,
  showKey,
}: {
  indices: number[];
  idPrefix: string;
  /** Selector del método; no va en el PDF, que muestra los dos métodos seguidos. */
  methodSwitch?: ReactNode;
  /** false si ninguna iteración pivotea: no hay columnas ni filas marcadas que explicar. */
  showKey: boolean;
}) {
  return (
    <>
      {methodSwitch && <MethodRow idPrefix={idPrefix}>{methodSwitch}</MethodRow>}
      <div className="iteration-bar">
        <span id={`${idPrefix}-nav-label`} className="bar-label">Iteraciones:</span>
        <nav className="iteration-nav" aria-labelledby={`${idPrefix}-nav-label`}>
          {indices.map((index) => (
            <a key={index} href={`#${iterationId(idPrefix, index)}`} aria-label={`Iteración ${index}`}>{index}</a>
          ))}
        </nav>
        {showKey && (
          <ul className="color-key" aria-label="Convención de colores">
            <li className="key-in">Columna que entra</li>
            <li className="key-out">Fila que sale</li>
            <li className="key-pivot">Pivote</li>
          </ul>
        )}
      </div>
    </>
  );
}

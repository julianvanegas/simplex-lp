"use client";

import { useState } from "react";
import { flushSync } from "react-dom";

/**
 * Exportar PDF con la impresión del navegador. Mientras `printing` es true se dibuja el informe completo
 * (todas las secciones seguidas) y el CSS de impresión oculta el resto de la página.
 *
 * En escritorio `window.print()` espera a que se cierre el diálogo, pero en móviles vuelve enseguida y la
 * vista previa se arma después. Por eso el informe y el título (nombre sugerido del archivo) se mantienen
 * hasta el evento `afterprint`, que todos los navegadores emiten al terminar.
 */
export function usePrintReport(fileName: string) {
  const [printing, setPrinting] = useState(false);
  const print = () => {
    if (printing) return;
    // flushSync dibuja el informe antes de abrir el diálogo de impresión.
    flushSync(() => setPrinting(true));
    const title = document.title;
    document.title = fileName;
    window.addEventListener(
      "afterprint",
      () => {
        document.title = title;
        setPrinting(false);
      },
      { once: true },
    );
    window.print();
  };
  return { printing, print };
}

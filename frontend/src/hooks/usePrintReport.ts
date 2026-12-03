"use client";

import { useState } from "react";
import { flushSync } from "react-dom";

/**
 * Exportar PDF con la impresión del navegador. Mientras `printing` es true se dibuja el informe completo
 * (todas las secciones seguidas) y el CSS de impresión oculta el resto de la página.
 */
export function usePrintReport(fileName: string) {
  const [printing, setPrinting] = useState(false);
  const print = () => {
    // flushSync dibuja el informe antes de abrir el diálogo de impresión.
    flushSync(() => setPrinting(true));
    const title = document.title;
    document.title = fileName;
    window.print(); // Bloquea hasta que se cierra el diálogo.
    document.title = title;
    setPrinting(false);
  };
  return { printing, print };
}

"use client";

import { useEffect, useRef, useState, type ReactNode, type RefObject } from "react";

/**
 * Indica si un contenedor con desplazamiento horizontal tiene contenido oculto a la izquierda o a la derecha.
 * Con eso el borde correspondiente se desvanece y el usuario sabe que puede desplazarse.
 */
export function useOverflowEdges(ref: RefObject<HTMLElement | null>) {
  const [edges, setEdges] = useState({ start: false, end: false });
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    const update = () => {
      const start = element.scrollLeft > 1;
      const end = element.scrollLeft + element.clientWidth < element.scrollWidth - 1;
      setEdges((current) => (current.start === start && current.end === end ? current : { start, end }));
    };
    update();
    element.addEventListener("scroll", update, { passive: true });
    const observer = new ResizeObserver(update);
    observer.observe(element);
    for (const child of element.children) observer.observe(child);
    return () => {
      element.removeEventListener("scroll", update);
      observer.disconnect();
    };
  }, [ref]);
  return edges;
}

/** Atributos que activan el desvanecido de los bordes en el CSS. */
export function fadeAttributes(edges: { start: boolean; end: boolean }, fadeStart = true) {
  return {
    "data-fade-start": (fadeStart && edges.start) || undefined,
    "data-fade-end": edges.end || undefined,
  };
}

/**
 * Contenedor de una tabla ancha. Si la tabla no cabe, se puede enfocar para desplazarla con el teclado
 * y el borde con contenido oculto se desvanece. `fadeStart` es false en tablas con columnas fijas a la izquierda.
 */
export function ScrollBox({
  label,
  fadeStart = true,
  children,
}: {
  label?: string;
  fadeStart?: boolean;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const edges = useOverflowEdges(ref);
  const scrollable = edges.start || edges.end;
  return (
    <div
      ref={ref}
      className="table-scroll"
      tabIndex={scrollable ? 0 : undefined}
      role={label ? "group" : undefined}
      aria-label={label}
      {...fadeAttributes(edges, fadeStart)}
    >
      {children}
    </div>
  );
}

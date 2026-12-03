"use client";

import { createContext, useContext, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { Alert } from "@/components/ui/Alert";

const ToastContainer = createContext<HTMLElement | null>(null);

/**
 * Zona única de notificaciones emergentes, abajo y centrada en el área del formulario.
 * Cualquier componente dentro de ella puede mostrar un `Toast`, que se dibuja aquí y se apila con los demás.
 */
export function ToastRegion({ children }: { children: ReactNode }) {
  const [container, setContainer] = useState<HTMLElement | null>(null);
  return (
    <ToastContainer.Provider value={container}>
      {children}
      <div ref={setContainer} className="toast-stack" />
    </ToastContainer.Provider>
  );
}

/**
 * Error o advertencia de la aplicación como notificación emergente que se puede cerrar.
 * Los avisos que son parte de un resultado no usan esto: van en línea, en su pestaña.
 */
export function Toast({
  tone = "error",
  title,
  children,
  onClose,
}: {
  tone?: "error" | "info";
  title: ReactNode;
  children: ReactNode;
  onClose: () => void;
}) {
  const container = useContext(ToastContainer);
  if (!container) return null;
  return createPortal(
    <Alert tone={tone} title={title} floating onClose={onClose}>
      {children}
    </Alert>,
    container,
  );
}

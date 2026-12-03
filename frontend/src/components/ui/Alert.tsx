import type { ReactNode } from "react";
import { Heading } from "@/components/ui/Heading";

/**
 * Aviso con título y texto, en tono `error` (rojo) o `info` (ámbar).
 * En línea va dentro de una pestaña de resultados; flotante es una notificación
 * emergente que se puede cerrar (ver `Toast`).
 */
export function Alert({
  tone,
  title,
  children,
  floating = false,
  onClose,
}: {
  tone: "error" | "info";
  title: ReactNode;
  children: ReactNode;
  floating?: boolean;
  onClose?: () => void;
}) {
  return (
    <section
      className={floating ? `toast toast-${tone}` : `notice notice-${tone}`}
      role={floating ? (tone === "error" ? "alert" : "status") : undefined}
    >
      <Heading className="alert-title">{title}</Heading>
      {children}
      {onClose && <CloseButton onClick={onClose} />}
    </section>
  );
}

function CloseButton({ onClick }: { onClick: () => void }) {
  return (
    <button type="button" className="icon-button toast-close" aria-label="Cerrar" title="Cerrar" onClick={onClick}>
      <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
        <path d="M3.5 3.5l9 9m0-9l-9 9" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      </svg>
    </button>
  );
}

"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";

interface InfoTipProps {
  id: string;
  label: string;
  /** Texto del globo; puede llevar formato, como variables en letra de fórmula. */
  text: ReactNode;
}

/**
 * Ícono de información con tooltip. Se abre con el cursor, el foco o un toque.
 * El texto siempre está en el documento para que `aria-describedby` lo encuentre.
 */
export function InfoTip({ id, label, text }: InfoTipProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) return;
    const closeOutside = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("pointerdown", closeOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [open]);

  return (
    <span
      ref={rootRef}
      className="info-tip"
      onPointerEnter={(event) => event.pointerType === "mouse" && setOpen(true)}
      onPointerLeave={(event) => event.pointerType === "mouse" && setOpen(false)}
    >
      <button
        type="button"
        className="icon-button info-button"
        aria-label={label}
        aria-describedby={id}
        onClick={() => setOpen(true)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
      >
        <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true">
          <circle cx="10" cy="10" r="8" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <circle cx="10" cy="6.25" r="1.1" />
          <path d="M9.2 8.8h1.6v5.4H9.2z" />
        </svg>
      </button>
      <span id={id} role="tooltip" className={open ? "info-pop info-pop-open" : "info-pop"}>
        <span>{text}</span>
      </span>
    </span>
  );
}

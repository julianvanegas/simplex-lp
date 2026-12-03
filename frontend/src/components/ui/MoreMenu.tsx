"use client";

import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";

export interface MoreMenuItem {
  label: string;
  onSelect: () => void;
  /** Si se indica, la opción es un interruptor: muestra su estado y el menú queda abierto al cambiarla. */
  checked?: boolean;
}

interface MoreMenuProps {
  items: MoreMenuItem[];
  /** Clase extra para ubicar el menú; por defecto va en la esquina superior derecha de su recuadro. */
  className?: string;
}

/** Botón de tres puntos que despliega las acciones secundarias. */
export function MoreMenu({ items, className }: MoreMenuProps) {
  const [open, setOpen] = useState(false);
  const menuId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const toggleRef = useRef<HTMLButtonElement>(null);
  const itemRefs = useRef<(HTMLButtonElement | null)[]>([]);

  useEffect(() => {
    if (!open) return;
    itemRefs.current[0]?.focus();
    const closeOutside = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", closeOutside);
    return () => document.removeEventListener("pointerdown", closeOutside);
  }, [open]);

  const closeAndReturn = () => {
    setOpen(false);
    toggleRef.current?.focus();
  };

  const onMenuKey = (event: KeyboardEvent) => {
    const current = itemRefs.current.findIndex((item) => item === document.activeElement);
    const targets: Record<string, number> = {
      ArrowDown: (current + 1) % items.length,
      ArrowUp: (current - 1 + items.length) % items.length,
      Home: 0,
      End: items.length - 1,
    };
    if (event.key === "Escape") {
      event.preventDefault();
      closeAndReturn();
    } else if (event.key === "Tab") {
      setOpen(false);
    } else if (event.key in targets) {
      event.preventDefault();
      itemRefs.current[targets[event.key]]?.focus();
    }
  };

  return (
    <div ref={rootRef} className={className ? `more-menu ${className}` : "more-menu"}>
      <button
        ref={toggleRef}
        type="button"
        className="icon-button more-toggle"
        aria-label="Más opciones"
        title="Más opciones"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        onClick={() => setOpen(!open)}
        onKeyDown={(event) => {
          if (event.key === "ArrowDown") {
            event.preventDefault();
            setOpen(true);
          }
        }}
      >
        <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
          <circle cx="3" cy="8" r="1.5" />
          <circle cx="8" cy="8" r="1.5" />
          <circle cx="13" cy="8" r="1.5" />
        </svg>
      </button>
      {open && (
        <div id={menuId} role="menu" aria-label="Más opciones" className="more-list" onKeyDown={onMenuKey}>
          {items.map((item, index) => (
            <button
              key={item.label}
              ref={(element) => { itemRefs.current[index] = element; }}
              type="button"
              role={item.checked === undefined ? "menuitem" : "menuitemcheckbox"}
              aria-checked={item.checked}
              tabIndex={-1}
              onClick={() => {
                if (item.checked === undefined) closeAndReturn();
                item.onSelect();
              }}
            >
              {item.label}
              {item.checked !== undefined && <span className="more-switch" aria-hidden="true" />}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

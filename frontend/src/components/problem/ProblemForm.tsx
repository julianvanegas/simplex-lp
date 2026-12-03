"use client";

import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { addConstraint, removeConstraint, type ValidationIssue } from "@/lib/validation";
import type { ProblemDraftController } from "@/hooks/useProblemDraft";
import { Equations } from "@/components/problem/Equations";
import { ModelControls } from "@/components/problem/ModelControls";
import { Toast } from "@/components/ui/Toasts";
import { MathText } from "@/components/math/Math";

interface ProblemFormProps {
  /** Borrador, errores y acciones del problema (`useProblemDraft`). */
  form: ProblemDraftController;
  loading: boolean;
  /** true: solo se ven los controles de arriba; las ecuaciones y los botones quedan ocultos. */
  collapsed: boolean;
  /** Solo existe cuando hay una solución en pantalla; sin ella no se muestra el botón de contraer. */
  onToggleCollapsed?: () => void;
  onSolve: () => void;
}

export function ProblemForm({ form, loading, collapsed, onToggleCollapsed, onSolve }: ProblemFormProps) {
  const {
    draft,
    exampleId,
    issues,
    showIssues,
    fileError,
    dismissFileError: onDismissFileError,
    saveFile: onSaveFile,
    openFile: onOpenFile,
    edit: onDraftChange,
    loadExample: onExampleChange,
    clear: onClear,
  } = form;
  const fileInput = useRef<HTMLInputElement>(null);
  const addButton = useRef<HTMLButtonElement>(null);
  // Elemento que recibe el foco después de agregar o quitar una fila, cuando ya está dibujada.
  const focusAfterRender = useRef<() => HTMLElement | null>(null);

  useEffect(() => {
    const target = focusAfterRender.current?.();
    focusAfterRender.current = null;
    target?.focus();
  });
  // Errores que el usuario cerró. La notificación vuelve si cambian o si intenta resolver otra vez.
  const [dismissedIssues, setDismissedIssues] = useState<string | null>(null);

  const readFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    // Se limpia para poder abrir de nuevo el mismo archivo después de editarlo.
    event.target.value = "";
    if (file) onOpenFile(await file.text());
  };
  const visibleIssues = showIssues ? issues : [];
  const invalid = new Set(visibleIssues.map((issue) => issue.field));
  const issuesKey = visibleIssues.map((issue) => issue.message).join("|");

  const addRow = () => {
    const next = addConstraint(draft);
    focusAfterRender.current = () => document.getElementById(`field-a-${next.constraints.length - 1}-0`);
    onDraftChange(next);
  };

  const removeRow = (i: number) => {
    focusAfterRender.current = () => addButton.current;
    onDraftChange(removeConstraint(draft, i));
  };

  return (
    <form
      className={onToggleCollapsed ? "sheet model model-collapsible" : "sheet model"}
      aria-labelledby="problem-title"
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        setDismissedIssues(null);
        onSolve();
      }}
    >
      <h2 id="problem-title" className="visually-hidden">Planteamiento del problema</h2>
      <ModelControls
        exampleId={exampleId}
        nText={draft.nText}
        nInvalid={invalid.has("n")}
        collapsed={collapsed}
        onExampleChange={onExampleChange}
        onNChange={(nText) => onDraftChange({ ...draft, nText })}
        onImport={() => fileInput.current?.click()}
        onExport={onSaveFile}
        onToggleCollapsed={onToggleCollapsed}
      />

      <div id="problem-body" hidden={collapsed}>
        <Equations
          draft={draft}
          invalid={invalid}
          addButtonRef={addButton}
          onChange={onDraftChange}
          onAddRow={addRow}
          onRemoveRow={removeRow}
        />

        {visibleIssues.length > 0 && issuesKey !== dismissedIssues && (
          <IssuesToast issues={visibleIssues} onClose={() => setDismissedIssues(issuesKey)} />
        )}
        {fileError && (
          <Toast title="No se pudo importar el archivo JSON" onClose={onDismissFileError}>
            <p><MathText text={fileError} /></p>
          </Toast>
        )}

        <div className="model-actions">
          <input
            ref={fileInput}
            type="file"
            accept=".json,application/json"
            hidden
            onChange={readFile}
          />
          <button type="button" className="button-quiet" onClick={onClear}>
            Limpiar
          </button>
          <button type="submit" className="button-main" disabled={loading}>
            {loading ? "Resolviendo…" : "Resolver"}
          </button>
        </div>
      </div>
    </form>
  );
}

/** Errores del formulario: los primeros ocho, cada uno con un enlace a su campo. */
function IssuesToast({ issues, onClose }: { issues: ValidationIssue[]; onClose: () => void }) {
  return (
    <Toast
      title={`Corrige ${issues.length === 1 ? "este dato" : `estos ${issues.length} datos`} para continuar`}
      onClose={onClose}
    >
      <ul>
        {issues.slice(0, 8).map((issue, index) => (
          <li key={`${issue.field}-${index}`}>
            <a href={`#field-${issue.field}`}><MathText text={issue.message} /></a>
          </li>
        ))}
      </ul>
      {issues.length > 8 && <p>Y {issues.length - 8} más, marcados en el formulario.</p>}
    </Toast>
  );
}

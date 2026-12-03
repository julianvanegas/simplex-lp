"use client";

import { useMemo, useState } from "react";
import type { Problem } from "@/lib/contract";
import { downloadProblem, parseProblemFile } from "@/lib/fileIO";
import { examples } from "@/lib/solverClient";
import {
  draftToProblem,
  emptyDraft,
  parseDimension,
  problemToDraft,
  resizeDraft,
  validateDraft,
  type ProblemDraft,
  type ValidationIssue,
} from "@/lib/validation";

/** Lo que el formulario necesita del borrador: datos, errores y acciones. */
export interface ProblemDraftController {
  draft: ProblemDraft;
  /** Ejemplo cargado; vacío si el problema es propio o se editó. */
  exampleId: string;
  issues: ValidationIssue[];
  /** Los errores se muestran después del primer intento de resolver o guardar. */
  showIssues: boolean;
  fileError: string | null;
  edit: (draft: ProblemDraft) => void;
  loadExample: (id: string) => void;
  /** Pone un problema completo que llega de un archivo o del asistente IA. */
  loadProblem: (problem: Problem) => void;
  clear: () => void;
  openFile: (text: string) => void;
  saveFile: () => void;
  dismissFileError: () => void;
  revealIssues: () => void;
}

/**
 * Borrador del problema que se edita en el formulario. `onChange` se llama con cada cambio del problema,
 * para descartar el resultado anterior, que ya no corresponde.
 */
export function useProblemDraft(onChange: () => void): ProblemDraftController {
  const [draft, setDraft] = useState<ProblemDraft>(() => problemToDraft(examples[0].problem));
  const [exampleId, setExampleId] = useState(examples[0].id);
  const [showIssues, setShowIssues] = useState(false);
  const [fileError, setFileError] = useState<string | null>(null);
  const issues = useMemo(() => validateDraft(draft), [draft]);

  /** Cambia el problema: limpia los errores de archivo y el resultado anterior. */
  const replace = (next: ProblemDraft, nextExampleId: string, hideIssues: boolean) => {
    setDraft(next);
    setExampleId(nextExampleId);
    if (hideIssues) setShowIssues(false);
    setFileError(null);
    onChange();
  };

  const loadProblem = (problem: Problem) => replace(problemToDraft(problem), "", true);

  return {
    draft,
    exampleId,
    issues,
    showIssues,
    fileError,
    edit: (next) => {
      const n = parseDimension(next.nText);
      replace(resizeDraft(next, n ?? next.objective.length, next.constraints.length), "", false);
    },
    loadExample: (id) => {
      const example = examples.find((item) => item.id === id);
      replace(example ? problemToDraft(example.problem) : draft, id, true);
    },
    loadProblem,
    clear: () => replace(emptyDraft(draft.objective.length, draft.constraints.length, draft.sense), "", true),
    openFile: (text) => {
      const result = parseProblemFile(text);
      if (result.ok) loadProblem(result.problem);
      else setFileError(result.message);
    },
    saveFile: () => {
      setFileError(null);
      // Solo se guardan problemas completos; si faltan datos, se marcan.
      if (issues.length > 0) setShowIssues(true);
      else downloadProblem(draftToProblem(draft), `${exampleId || "problema"}.json`);
    },
    dismissFileError: () => setFileError(null),
    revealIssues: () => setShowIssues(true),
  };
}

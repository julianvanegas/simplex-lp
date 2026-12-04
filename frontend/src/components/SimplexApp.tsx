"use client";

import { useEffect, useRef, useState } from "react";
import type { SolveError } from "@/lib/solverClient";
import { draftToProblem } from "@/lib/validation";
import { useProblemDraft } from "@/hooks/useProblemDraft";
import { useSolver, type SolvedState } from "@/hooks/useSolver";
import { formatRational } from "@/lib/numbers";
import { Toast, ToastRegion } from "@/components/ui/Toasts";
import { AssistantPanel } from "@/components/assistant/AssistantPanel";
import { Logo } from "@/components/ui/Logo";
import { MathText } from "@/components/math/Math";
import { ProblemForm } from "@/components/problem/ProblemForm";
import { ResultsPanel } from "@/components/results/ResultsPanel";
import { RobotIcon } from "@/components/ui/RobotIcon";
import { SiteFooter } from "@/components/ui/SiteFooter";

const SOLVE_ERROR_TITLES: Record<SolveError["kind"], string> = {
  unavailable: "No se pudo conectar con el servidor",
  invalid: "No se pudo resolver el problema",
  busy: "El servidor está recibiendo demasiadas solicitudes",
  server: "No se pudo resolver el problema",
};

/** Mensaje claro para cada forma en que puede fallar el cálculo. */
function SolveErrorToast({ error, onClose }: { error: SolveError; onClose: () => void }) {
  const bodies: Record<SolveError["kind"], string> = {
    unavailable: "Revisa tu conexión e intenta de nuevo. Mientras tanto, puedes ver los ejemplos.",
    invalid: error.message || "Revisa los datos del problema.",
    busy: error.message || "Espera unos segundos e intenta de nuevo.",
    server: error.message || "Intenta de nuevo más tarde.",
  };
  return (
    <Toast tone={error.kind === "busy" ? "info" : "error"} title={SOLVE_ERROR_TITLES[error.kind]} onClose={onClose}>
      <p><MathText text={bodies[error.kind]} /></p>
    </Toast>
  );
}

/** Frase corta que anuncia el lector de pantalla al terminar el cálculo; el panel completo no se lee solo. */
function outcomeAnnouncement(loading: boolean, solved: SolvedState | null): string {
  if (loading) return "Resolviendo…";
  if (!solved) return "";
  const { response } = solved;
  if (response.status === "infeasible") return "Resultado: el problema no tiene solución factible.";
  if (response.status === "unbounded") return "Resultado: el problema no está acotado.";
  return response.solution ? `Solución óptima: Z = ${formatRational(response.solution.z, "fraction")}.` : "";
}

export function SimplexApp() {
  const solver = useSolver();
  const form = useProblemDraft(solver.reset);
  const [assistantOpen, setAssistantOpen] = useState(false);
  // El planteamiento se contrae al mostrar una solución; sin solución siempre está expandido.
  const [formCollapsed, setFormCollapsed] = useState(false);
  const resultsRef = useRef<HTMLDivElement>(null);
  const { loading, error, solved } = solver;

  // Al terminar el cálculo, el foco pasa al resultado para que el teclado y el lector de pantalla sigan ahí.
  useEffect(() => {
    if (solved) resultsRef.current?.focus();
  }, [solved]);

  const solve = async () => {
    form.revealIssues();
    solver.reset();
    if (form.issues.length > 0) return;
    if (await solver.solve(draftToProblem(form.draft))) setFormCollapsed(true);
  };

  return (
    <div className={assistantOpen ? "workspace workspace-split" : "workspace"}>
      <ToastRegion>
        <div className="page">
          <header className="masthead">
            <Logo />
            <button
              type="button"
              className="assistant-toggle"
              aria-controls="assistant-panel"
              aria-expanded={assistantOpen}
              onClick={() => setAssistantOpen((open) => !open)}
            >
              <RobotIcon />
              Asistente IA
            </button>
          </header>

          <main>
            <ProblemForm
              form={form}
              loading={loading}
              collapsed={solved !== null && formCollapsed}
              onToggleCollapsed={solved ? () => setFormCollapsed((collapsed) => !collapsed) : undefined}
              onSolve={solve}
            />

            <p className="visually-hidden" role="status">{outcomeAnnouncement(loading, solved)}</p>
            <div ref={resultsRef} tabIndex={-1} className="results-anchor">
              {solved && <ResultsPanel problem={solved.problem} response={solved.response} />}
            </div>
            {error && <SolveErrorToast error={error} onClose={solver.reset} />}
          </main>

          <SiteFooter />
        </div>
        <AssistantPanel open={assistantOpen} onClose={() => setAssistantOpen(false)} onProblemReady={form.loadProblem} />
      </ToastRegion>
    </div>
  );
}

"use client";

import { useRef, useState, type KeyboardEvent } from "react";
import type { Problem, SolveResponse } from "@/lib/contract";
import { resultMethod, type SolveMethod } from "@/lib/methods";
import type { NumberFormat } from "@/lib/numbers";
import { usePrintReport } from "@/hooks/usePrintReport";
import { GraphView } from "@/components/results/graph/GraphView";
import { ProblemStatement } from "@/components/results/ProblemStatement";
import { MethodComparisonView } from "@/components/results/MethodComparisonView";
import { SensitivityView } from "@/components/results/SensitivityView";
import { SolutionView } from "@/components/results/SolutionView";
import { StepsView } from "@/components/results/StepsView";
import { Logo } from "@/components/ui/Logo";
import { MoreMenu } from "@/components/ui/MoreMenu";
import { fadeAttributes, useOverflowEdges } from "@/components/ui/ScrollBox";

type TabId = "solution" | "steps" | "graph" | "sensitivity" | "comparison";

/**
 * Nombre de cada sección: la pestaña usa el corto, igual en móvil, tableta y escritorio;
 * el título del PDF, donde sobra espacio, el completo.
 */
const SECTIONS: Record<TabId, { tab: string; title: string }> = {
  solution: { tab: "Solución", title: "Solución" },
  steps: { tab: "Paso a paso", title: "Paso a paso" },
  graph: { tab: "Gráfico", title: "Método gráfico" },
  sensitivity: { tab: "Sensibilidad", title: "Sensibilidad" },
  comparison: { tab: "Comparación", title: "Comparación de métodos" },
};

/** Resultado del problema: pestañas, menú de formato y exportación, e informe para el PDF. */
export function ResultsPanel({ problem, response }: { problem: Problem; response: SolveResponse }) {
  const [format, setFormat] = useState<NumberFormat>("fraction");
  // Sin elección del usuario, el paso a paso abre con el primer método que resolvió el problema.
  const [chosenMethod, setChosenMethod] = useState<SolveMethod | null>(null);
  const stepsMethod = chosenMethod ?? resultMethod(response);
  const { printing, print } = usePrintReport("SimpleX LP - solución paso a paso");
  // El método gráfico solo aparece cuando aplica (2 variables).
  const sections = (Object.keys(SECTIONS) as TabId[]).filter((id) => id !== "graph" || response.graphical.applicable);
  const [selected, setSelected] = useState<TabId>("solution");
  const active = sections.includes(selected) ? selected : "solution";
  const tabRefs = useRef<Partial<Record<TabId, HTMLButtonElement | null>>>({});
  // Si las pestañas no caben (móvil o con el asistente abierto), el borde con pestañas ocultas se desvanece.
  const tabListRef = useRef<HTMLDivElement>(null);
  const tabEdges = useOverflowEdges(tabListRef);

  const onTabKey = (event: KeyboardEvent, index: number) => {
    const delta = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (delta === 0) return;
    event.preventDefault();
    const next = sections[(index + delta + sections.length) % sections.length];
    setSelected(next);
    tabRefs.current[next]?.focus();
  };

  const renderSection = (id: TabId) => {
    switch (id) {
      case "solution":
        return <SolutionView problem={problem} response={response} format={format} />;
      case "steps":
        return (
          <StepsView
            problem={problem}
            response={response}
            format={format}
            printing={printing}
            method={stepsMethod}
            onMethodChange={setChosenMethod}
          />
        );
      case "graph":
        return <GraphView problem={problem} response={response} format={format} printable={printing} />;
      case "sensitivity":
        return <SensitivityView response={response} sense={problem.sense} format={format} />;
      case "comparison":
        return <MethodComparisonView response={response} format={format} />;
    }
  };

  return (
    <section className="results" aria-labelledby="results-title">
      <h2 id="results-title" className="visually-hidden">Resultados</h2>
      <div className="results-bar">
        <div
          ref={tabListRef}
          role="tablist"
          aria-label="Secciones del resultado"
          className="tabs"
          {...fadeAttributes(tabEdges)}
        >
          {sections.map((id, index) => (
            <button
              key={id}
              ref={(element) => { tabRefs.current[id] = element; }}
              id={`tab-${id}`}
              type="button"
              role="tab"
              aria-selected={active === id}
              aria-controls="result-panel"
              tabIndex={active === id ? 0 : -1}
              onClick={(event) => {
                setSelected(id);
                event.currentTarget.scrollIntoView({ block: "nearest", inline: "nearest" });
              }}
              onKeyDown={(event) => onTabKey(event, index)}
            >
              {SECTIONS[id].tab}
            </button>
          ))}
        </div>
        <MoreMenu
          className="more-menu-inline"
          items={[
            {
              label: "Usar fracciones",
              checked: format === "fraction",
              onSelect: () => setFormat(format === "fraction" ? "decimal" : "fraction"),
            },
            { label: "Exportar PDF", onSelect: print },
          ]}
        />
      </div>

      {printing && (
        <div className="sheet result-sheet print-report">
          <header className="print-header">
            <Logo />
          </header>
          <section className="print-section">
            <h2>Problema</h2>
            <ProblemStatement problem={problem} />
          </section>
          {sections.map((id) => (
            <section key={id} className={`print-section print-section-${id}`}>
              <h2>{SECTIONS[id].title}</h2>
              {renderSection(id)}
            </section>
          ))}
        </div>
      )}

      <div id="result-panel" role="tabpanel" aria-labelledby={`tab-${active}`} className="sheet result-sheet">
        {/* Mientras se imprime solo existe el informe, para no repetir el gráfico ni los anclajes. */}
        {!printing && renderSection(active)}
      </div>
    </section>
  );
}

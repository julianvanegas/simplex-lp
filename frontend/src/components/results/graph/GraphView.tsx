"use client";

import { useState } from "react";
import type { Problem, SolveResponse } from "@/lib/contract";
import type { NumberFormat } from "@/lib/numbers";
import { useGraphPlayback } from "@/hooks/useGraphPlayback";
import { GraphPlayer } from "@/components/results/graph/GraphPlayer";
import { GraphPlot } from "@/components/results/graph/GraphPlot";
import { GraphSide } from "@/components/results/graph/GraphSide";

interface GraphViewProps {
  problem: Problem;
  response: SolveResponse;
  format: NumberFormat;
  /** En el informe PDF se dibuja el gráfico final, sin los controles de la animación. */
  printable?: boolean;
}

/** Pestaña Gráfico: el dibujo con su recorrido y, al lado, las restricciones y los vértices. */
export function GraphView({ problem, response, format, printable = false }: GraphViewProps) {
  const [hovered, setHovered] = useState<string | null>(null);
  const playback = useGraphPlayback(problem, response);
  const graph = response.graphical;

  if (!graph.applicable) {
    return (
      <p className="empty">
        El método gráfico no aplica: este problema tiene {problem.objective.length} variables y solo se puede dibujar
        con 2.
      </p>
    );
  }

  // El vértice bajo el cursor o, si no hay ninguno, el del paso actual del recorrido.
  const { currentStep } = playback;
  const currentVertex = currentStep
    ? graph.vertices.find((vertex) => vertex.x1 === currentStep.x1 && vertex.x2 === currentStep.x2)?.label
    : undefined;
  const highlighted = hovered ?? currentVertex;

  return (
    <div className="graph">
      <div className="graph-main">
        <GraphPlot
          problem={problem}
          graph={graph}
          multipleOptima={response.multipleOptima}
          format={format}
          playback={playback}
          highlighted={highlighted}
          onHover={setHovered}
        />
        {!printable && <GraphPlayer playback={playback} format={format} />}
      </div>
      <GraphSide
        problem={problem}
        graph={graph}
        format={format}
        showOptimum={playback.showOptimum}
        highlighted={highlighted}
        onHover={setHovered}
      />
    </div>
  );
}

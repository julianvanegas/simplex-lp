import { useEffect, useMemo, useState } from "react";
import type { Problem, SolveResponse } from "@/lib/contract";
import { buildPlaybackSteps } from "@/lib/graphPlayback";

const STEP_DURATION_MS = 1800;

/**
 * Recorrido del Simplex sobre el gráfico. `stepIndex` en null muestra el gráfico sin recorrido;
 * al reproducir, avanza un paso cada `STEP_DURATION_MS` hasta el último.
 */
export function useGraphPlayback(problem: Problem, response: SolveResponse) {
  const steps = useMemo(() => buildPlaybackSteps(problem, response), [problem, response]);
  const [stepIndex, setStepIndex] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);
  const lastStep = steps.length - 1;

  useEffect(() => {
    if (!playing || stepIndex === null) return;
    const timer = setTimeout(() => {
      const next = Math.min(stepIndex + 1, lastStep);
      setStepIndex(next);
      if (next === lastStep) setPlaying(false);
    }, STEP_DURATION_MS);
    return () => clearTimeout(timer);
  }, [playing, stepIndex, lastStep]);

  const togglePlayback = () => {
    if (playing) {
      setPlaying(false);
      return;
    }
    setStepIndex(stepIndex === null || stepIndex >= lastStep ? 0 : stepIndex);
    setPlaying(lastStep > 0);
  };

  /** Un índice negativo vuelve al gráfico sin recorrido. */
  const goToStep = (index: number) => {
    setPlaying(false);
    setStepIndex(index < 0 ? null : Math.min(index, lastStep));
  };

  return {
    steps,
    stepIndex,
    playing,
    currentStep: stepIndex === null ? null : steps[stepIndex],
    atEnd: stepIndex !== null && stepIndex >= lastStep,
    /** El óptimo se resalta sin recorrido y en el último paso. */
    showOptimum: stepIndex === null || stepIndex === lastStep,
    togglePlayback,
    goToStep,
  };
}

export type GraphPlayback = ReturnType<typeof useGraphPlayback>;

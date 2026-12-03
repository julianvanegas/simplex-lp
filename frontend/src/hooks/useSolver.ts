"use client";

import { useRef, useState } from "react";
import type { Problem, SolveResponse } from "@/lib/contract";
import { SolveError, solveProblem } from "@/lib/solverClient";

export interface SolvedState {
  problem: Problem;
  response: SolveResponse;
}

/**
 * Estado del cálculo: cargando, error o resultado. Si el problema cambia mientras se resuelve,
 * `reset` invalida la petición en curso y su respuesta se descarta al llegar.
 */
export function useSolver() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<SolveError | null>(null);
  const [solved, setSolved] = useState<SolvedState | null>(null);
  const requestId = useRef(0);

  const reset = () => {
    requestId.current += 1;
    setLoading(false);
    setSolved(null);
    setError(null);
  };

  /** Resuelve el problema; devuelve true si llegó un resultado vigente. */
  const solve = async (problem: Problem): Promise<boolean> => {
    reset();
    const current = requestId.current;
    setLoading(true);
    try {
      const response = await solveProblem(problem);
      if (current !== requestId.current) return false;
      setSolved({ problem, response });
      return true;
    } catch (caught) {
      if (!(caught instanceof SolveError)) throw caught;
      if (current === requestId.current) setError(caught);
      return false;
    } finally {
      if (current === requestId.current) setLoading(false);
    }
  };

  return { loading, error, solved, solve, reset };
}

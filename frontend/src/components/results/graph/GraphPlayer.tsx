import { formatBigM, type NumberFormat } from "@/lib/numbers";
import type { PlaybackStep } from "@/lib/graphPlayback";
import type { GraphPlayback } from "@/hooks/useGraphPlayback";
import { Formula, Variable, VariableList } from "@/components/math/Math";

/** Controles del recorrido (anterior, reproducir, siguiente) y lo que pasa en el paso actual. */
export function GraphPlayer({ playback, format }: { playback: GraphPlayback; format: NumberFormat }) {
  const { currentStep, playing, stepIndex, atEnd } = playback;
  const playLabel = playing
    ? "Pausar"
    : stepIndex === null
      ? "Reproducir paso a paso"
      : atEnd
        ? "Reproducir de nuevo"
        : "Continuar";
  return (
    <div className="player">
      <div className="player-controls">
        <button
          type="button"
          className="button-step"
          aria-label="Anterior"
          title="Anterior"
          disabled={stepIndex === null}
          onClick={() => playback.goToStep((stepIndex ?? 0) - 1)}
        >
          <svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><path d="M2 2h2v10H2zM12 2v10L5 7z" /></svg>
        </button>
        <button type="button" className="button-play" aria-label={playLabel} title={playLabel} onClick={playback.togglePlayback}>
          <svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true">
            {playing ? <path d="M3 2h3v10H3zM8 2h3v10H8z" /> : <path d="M3 1.5v11L12 7z" />}
          </svg>
        </button>
        <button
          type="button"
          className="button-step"
          aria-label="Siguiente"
          title="Siguiente"
          disabled={atEnd}
          onClick={() => playback.goToStep(stepIndex === null ? 0 : stepIndex + 1)}
        >
          <svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><path d="M10 2h2v10h-2zM2 2v10l7-5z" /></svg>
        </button>
      </div>
      {currentStep && (
        <div className="player-status" role="status">
          <p className="math player-z"><var>Z</var> = {formatBigM(currentStep.z, format)}</p>
          <p>
            {currentStep.artificials.length > 0 && (
              <>
                Este punto aún no es factible: <VariableList names={currentStep.artificials} />{" "}
                {currentStep.artificials.length === 1 ? "sigue" : "siguen"} en la base.{" "}
              </>
            )}
            <StepExplanation step={currentStep} />
          </p>
        </div>
      )}
    </div>
  );
}

function StepExplanation({ step }: { step: PlaybackStep }) {
  const { decision } = step;
  switch (decision.type) {
    case "pivot":
      return (
        <>
          Entra <Variable name={decision.entering} /> y sale <Variable name={decision.leaving} />
          {step.samePointAsNext ? ", pero el punto no cambia porque la razón mínima es 0." : ": se avanza al siguiente punto."}
        </>
      );
    case "alternate-pivot":
      return (
        <>
          {decision.firstOptimal && "Solución óptima. "}Entra <Variable name={decision.entering} /> con coeficiente <Formula>0</Formula> y
          sale <Variable name={decision.leaving} />: <var>Z</var> no cambia.
        </>
      );
    case "optimal":
      return <>Solución óptima: ninguna variable mejora <var>Z</var>.</>;
    case "alternate-optimal":
      return <>Otra solución óptima, con el mismo valor de <var>Z</var>.</>;
    case "infeasible":
      return <>No hay más mejoras y quedan artificiales positivas: el problema es infactible.</>;
    case "unbounded":
      return <><Variable name={decision.entering} /> puede aumentar sin límite: el problema no está acotado.</>;
  }
}

import { Fragment, type ReactNode } from "react";
import type { Problem, SolveResponse } from "@/lib/contract";
import { METHOD_ORDER, METHODS, type SolveMethod } from "@/lib/methods";
import type { NumberFormat } from "@/lib/numbers";
import { ANCHOR_PREFIX, MethodRow } from "@/components/results/IterationBar";
import { RevisedSteps } from "@/components/results/RevisedSteps";
import { StandardFormView } from "@/components/results/StandardForm";
import { StepByStep } from "@/components/results/StepByStep";
import { Alert } from "@/components/ui/Alert";
import { Heading, HeadingLevel } from "@/components/ui/Heading";

/** Botones alternables para elegir con qué método se muestra el paso a paso. Su nombre es la etiqueta "Método:". */
function MethodSwitch({ value, onChange }: { value: SolveMethod; onChange: (method: SolveMethod) => void }) {
  return (
    <div className="method-switch">
      {METHOD_ORDER.map((method) => (
        <button key={method} type="button" aria-pressed={value === method} onClick={() => onChange(method)}>
          {METHODS[method].short}
        </button>
      ))}
    </div>
  );
}

function MethodFailed({ method }: { method: SolveMethod }) {
  return (
    <Alert tone="info" title={`No se pudo resolver por ${METHODS[method].inSentence}`}>
      <p>Su paso a paso no está disponible.</p>
    </Alert>
  );
}

/**
 * Pestaña Paso a paso. Los dos métodos parten de la misma forma estándar: se muestra una vez y después
 * se elige el método. En el PDF van los dos métodos, uno después del otro.
 */
export function StepsView({
  problem,
  response,
  format,
  printing,
  method,
  onMethodChange,
}: {
  problem: Problem;
  response: SolveResponse;
  format: NumberFormat;
  printing: boolean;
  /** Método elegido; lo guarda el panel para que no se pierda al cambiar de pestaña. */
  method: SolveMethod;
  onMethodChange: (method: SolveMethod) => void;
}) {
  const steps = (shown: SolveMethod, methodSwitch?: ReactNode): ReactNode => {
    if (shown === "bigm" && response.bigM) {
      return (
        <StepByStep
          problem={problem}
          response={response}
          result={response.bigM}
          format={format}
          expandOperations={printing}
          methodSwitch={methodSwitch}
        />
      );
    }
    if (shown === "revised" && response.revised) {
      return (
        <RevisedSteps
          problem={problem}
          response={response}
          result={response.revised}
          format={format}
          methodSwitch={methodSwitch}
        />
      );
    }
    return (
      <>
        {methodSwitch && <MethodRow idPrefix={ANCHOR_PREFIX[shown === "bigm" ? "bigM" : "revised"]}>{methodSwitch}</MethodRow>}
        <MethodFailed method={shown} />
      </>
    );
  };

  return (
    <>
      <StandardFormView form={response.standardForm} problem={problem} format={format} />
      {printing
        ? METHOD_ORDER.map((shown) => (
            <Fragment key={shown}>
              <Heading className="print-method">{METHODS[shown].full}</Heading>
              <HeadingLevel>{steps(shown)}</HeadingLevel>
            </Fragment>
          ))
        : // El selector va en la barra del paso a paso, junto al menú de iteraciones y la leyenda.
          steps(method, <MethodSwitch value={method} onChange={onMethodChange} />)}
    </>
  );
}

import type { ReactNode } from "react";
import type { Problem, Rational, SolveResponse } from "@/lib/contract";
import { formatRational, type NumberFormat } from "@/lib/numbers";
import { noticeTone, resultNotices, type NoticeTone, type ResultNotice } from "@/lib/resultNotices";
import { Formula, Variable, VariableList } from "@/components/math/Math";
import { Alert } from "@/components/ui/Alert";

/** Punto o dirección, como (2; 6), en letra de fórmula. */
function Point({ values, format }: { values: Rational[]; format: NumberFormat }) {
  return <Formula>({values.map((value) => formatRational(value, format)).join("; ")})</Formula>;
}

function noticeText(notice: ResultNotice, format: NumberFormat): { title: string; body: ReactNode } {
  switch (notice.kind) {
    case "infeasible":
      return {
        title: "El problema no tiene solución factible",
        body: (
          <>
            Ningún punto cumple todas las restricciones a la vez. Al terminar, <VariableList names={notice.artificials} />{" "}
            sigue en la base con valor positivo. Revisa si alguna restricción contradice a otra.
          </>
        ),
      };
    case "unbounded":
      return {
        title: "El problema no está acotado",
        body: (
          <>
            <var>Z</var> puede {notice.sense === "max" ? "crecer" : "disminuir"} sin límite al aumentar{" "}
            <Variable name={notice.entering} />, porque ninguna restricción la detiene. Probablemente falta una restricción
            en la formulación.
          </>
        ),
      };
    case "multiple-segment":
      return {
        title: "Hay infinitas soluciones óptimas",
        body: (
          <>
            <Point values={notice.first} format={format} /> y <Point values={notice.second} format={format} /> dan el
            mismo valor de <var>Z</var>, y también cualquier punto del segmento entre ellas.
          </>
        ),
      };
    case "multiple-ray":
      return {
        title: "Hay infinitas soluciones óptimas",
        body: (
          <>
            Desde <Point values={notice.point} format={format} /> se puede avanzar sin límite en la dirección{" "}
            <Point values={notice.ray} format={format} /> sin cambiar <var>Z</var>.
          </>
        ),
      };
    case "degenerate-final":
      return {
        title: "La solución óptima es degenerada",
        body: "Al menos una variable básica vale 0. Los precios sombra y los rangos pueden no ser únicos.",
      };
    case "degenerate-process":
      return {
        title: "Hubo degeneración durante el proceso",
        body: `Alguna variable básica valió 0 en ${notice.iterations.length === 1 ? "la iteración" : "las iteraciones"} ${notice.iterations.join(", ")}. La solución final no es degenerada.`,
      };
  }
}

/**
 * Avisos del resultado, siempre en la pestaña Solución. Son parte del resultado, no un error al escribir,
 * así que no flotan ni se cierran: los de error (infactible, no acotado) ocupan el lugar del valor de Z;
 * las advertencias (óptimos múltiples, degeneración) van después de Z.
 */
export function ResultNotices({
  problem,
  response,
  format,
  tones,
}: {
  problem: Problem;
  response: SolveResponse;
  format: NumberFormat;
  tones: NoticeTone[];
}) {
  const shown = resultNotices(problem, response).filter((notice) => tones.includes(noticeTone(notice)));
  if (shown.length === 0) return null;
  return (
    <div className="solution-notices">
      {shown.map((notice) => {
        const { title, body } = noticeText(notice, format);
        return (
          <Alert key={notice.kind} tone={noticeTone(notice)} title={title}>
            <p>{body}</p>
          </Alert>
        );
      })}
    </div>
  );
}

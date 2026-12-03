import type { ApplicableGraphical, Problem } from "@/lib/contract";
import { lineInBox, ticks, viewBox, type Point } from "@/lib/graphGeometry";
import { formatDecimal, formatRational, toNumber, type NumberFormat } from "@/lib/numbers";
import type { GraphPlayback } from "@/hooks/useGraphPlayback";
import { LinearExpression, twoVariableTerms } from "@/components/math/Math";

const WIDTH = 680;
const HEIGHT = 500;
const MARGIN = { left: 52, right: 28, top: 22, bottom: 46 };

/** Dibujo del método gráfico: región, rectas, vértices, recta de Z y, si se reproduce, el recorrido del Simplex. */
export function GraphPlot({
  problem,
  graph,
  multipleOptima,
  format,
  playback,
  highlighted,
  onHover,
}: {
  problem: Problem;
  graph: ApplicableGraphical;
  /** Óptimos múltiples según el resultado, cuando el gráfico no lo indica. */
  multipleOptima: boolean;
  format: NumberFormat;
  playback: GraphPlayback;
  /** Vértice resaltado en el gráfico y en la tabla. */
  highlighted: string | undefined;
  onHover: (label: string | null) => void;
}) {
  const { stepIndex, currentStep, showOptimum } = playback;
  const coords = [...graph.vertices, ...graph.infeasibleCorners, ...playback.steps].map(
    (point): Point => [toNumber(point.x1), toNumber(point.x2)],
  );
  const { maxX, maxY } = viewBox(
    graph.viewBounds ? [toNumber(graph.viewBounds.xMax), toNumber(graph.viewBounds.yMax)] : null,
    coords,
  );

  const plotWidth = WIDTH - MARGIN.left - MARGIN.right;
  const plotHeight = HEIGHT - MARGIN.top - MARGIN.bottom;
  const px = (x: number) => MARGIN.left + (x / maxX) * plotWidth;
  const py = (y: number) => MARGIN.top + plotHeight - (y / maxY) * plotHeight;
  const path = (points: Point[]) => points.map(([x, y]) => `${px(x)},${py(y)}`).join(" ");

  // La región factible la calcula el Solver; si está vacía, el polígono no tiene puntos.
  const region = graph.regionPolygon.map((point): Point => [toNumber(point.x1), toNumber(point.x2)]);
  const optimalVertices = graph.vertices.filter((vertex) => vertex.optimal);
  const objective = graph.objectiveLine;
  const objectiveSegment = objective
    ? lineInBox(toNumber(objective.a), toNumber(objective.b), toNumber(objective.z), maxX, maxY)
    : null;

  const sign = problem.sense === "max" ? 1 : -1;
  const [c1, c2] = problem.objective;
  const norm = Math.hypot(c1 / maxX * plotWidth, c2 / maxY * plotHeight);
  const currentPoint: Point | null = currentStep && [toNumber(currentStep.x1), toNumber(currentStep.x2)];
  const shownLine = currentPoint
    ? lineInBox(c1, c2, c1 * currentPoint[0] + c2 * currentPoint[1], maxX, maxY)
    : objectiveSegment;
  const anchor = currentStep ?? optimalVertices[0];
  const arrow =
    anchor && norm > 0
      ? {
          x: px(toNumber(anchor.x1)),
          y: py(toNumber(anchor.x2)),
          dx: (sign * (c1 / maxX) * plotWidth * 46) / norm,
          dy: (-sign * (c2 / maxY) * plotHeight * 46) / norm,
        }
      : null;

  return (
    <figure>
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label="Región factible, restricciones, vértices y recta objetivo">
        <defs>
          <pattern id="region-hatch" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <rect width="9" height="9" className="hatch-bg" />
            <line x1="0" y1="0" x2="0" y2="9" className="hatch-line" />
          </pattern>
          <marker id="arrow-head" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
            <path d="M0,0 L6,3 L0,6 Z" className="arrow-head" />
          </marker>
          <clipPath id="plot-area">
            <rect x={MARGIN.left} y={MARGIN.top} width={plotWidth} height={plotHeight} />
          </clipPath>
        </defs>

        {ticks(maxX).map((tick) => (
          <g key={`x${tick}`}>
            <line className="grid-line" x1={px(tick)} x2={px(tick)} y1={py(0)} y2={py(maxY)} />
            <text className="tick" x={px(tick)} y={py(0) + 18} textAnchor="middle">{formatDecimal(tick, 2)}</text>
          </g>
        ))}
        {ticks(maxY).map((tick) => (
          <g key={`y${tick}`}>
            <line className="grid-line" x1={px(0)} x2={px(maxX)} y1={py(tick)} y2={py(tick)} />
            <text className="tick" x={px(0) - 9} y={py(tick) + 4} textAnchor="end">{formatDecimal(tick, 2)}</text>
          </g>
        ))}

        {region.length > 0 && <polygon className="region" points={path(region)} />}

        <g clipPath="url(#plot-area)">
          {problem.constraints.map(({ coefficients: [a, b], rhs }, index) => {
            const segment = lineInBox(a, b, rhs, maxX, maxY);
            if (!segment) return null;
            const [from, to] = segment[0][0] < segment[1][0] || (segment[0][0] === segment[1][0] && segment[0][1] < segment[1][1]) ? segment : [segment[1], segment[0]];
            const labelX = px(from[0] + 0.9 * (to[0] - from[0]));
            const labelY = py(from[1] + 0.9 * (to[1] - from[1]));
            return (
              <g key={index}>
                <line className="constraint-line" x1={px(segment[0][0])} y1={py(segment[0][1])} x2={px(segment[1][0])} y2={py(segment[1][1])} />
                <text className="line-label" x={Math.min(labelX + 6, WIDTH - MARGIN.right - 28)} y={Math.max(labelY - 6, MARGIN.top + 16)}>
                  ({index + 1})
                </text>
              </g>
            );
          })}
          {showOptimum && (graph.multipleOptima ?? multipleOptima) && optimalVertices.length >= 2 && (
            <line
              className="optimal-edge"
              x1={px(toNumber(optimalVertices[0].x1))}
              y1={py(toNumber(optimalVertices[0].x2))}
              x2={px(toNumber(optimalVertices[optimalVertices.length - 1].x1))}
              y2={py(toNumber(optimalVertices[optimalVertices.length - 1].x2))}
            />
          )}
          {shownLine && (
            <line className="objective-line" x1={px(shownLine[0][0])} y1={py(shownLine[0][1])} x2={px(shownLine[1][0])} y2={py(shownLine[1][1])} />
          )}
        </g>

        <line className="axis" x1={px(0)} x2={px(maxX)} y1={py(0)} y2={py(0)} />
        <line className="axis" x1={px(0)} x2={px(0)} y1={py(0)} y2={py(maxY)} />
        <text className="axis-name" x={px(maxX)} y={py(0) + 36} textAnchor="end">x₁</text>
        <text className="axis-name" x={px(0) + 8} y={py(maxY) + 4}>x₂</text>

        {arrow && (
          <line className="objective-arrow" x1={arrow.x} y1={arrow.y} x2={arrow.x + arrow.dx} y2={arrow.y + arrow.dy} markerEnd="url(#arrow-head)" />
        )}

        {graph.infeasibleCorners.map((corner) => {
          const x = toNumber(corner.x1);
          const y = toNumber(corner.x2);
          return x <= maxX && y <= maxY ? (
            <circle key={`${corner.x1}-${corner.x2}`} className="corner-out" cx={px(x)} cy={py(y)} r="3.5" />
          ) : null;
        })}
        {graph.vertices.map((vertex) => {
          const x = px(toNumber(vertex.x1));
          const y = py(toNumber(vertex.x2));
          const active = highlighted === vertex.label;
          return (
            <g key={vertex.label} onMouseEnter={() => onHover(vertex.label)} onMouseLeave={() => onHover(null)}>
              {vertex.optimal && showOptimum && <circle className="vertex-halo" cx={x} cy={y} r="13" />}
              <circle className={active ? "vertex vertex-active" : "vertex"} cx={x} cy={y} r={active ? 6.5 : 5} />
              <text className="vertex-label" x={x + 9} y={y - 9}>{vertex.label}</text>
            </g>
          );
        })}

        {stepIndex !== null &&
          playback.steps.slice(1, stepIndex + 1).map((step, index) => {
            const previous = playback.steps[index];
            return (
              <line
                key={step.index}
                className="trace-line"
                pathLength={1}
                x1={px(toNumber(previous.x1))}
                y1={py(toNumber(previous.x2))}
                x2={px(toNumber(step.x1))}
                y2={py(toNumber(step.x2))}
              />
            );
          })}
        {currentPoint && currentStep && (
          <g
            className="trace-marker"
            style={{ transform: `translate(${px(currentPoint[0])}px, ${py(currentPoint[1])}px)` }}
          >
            <circle r="12" />
            <text textAnchor="middle" y="5">{currentStep.index}</text>
          </g>
        )}
      </svg>

      <figcaption>
        {!graph.regionEmpty && <span className="legend legend-region">Región factible</span>}
        {!graph.regionEmpty && <span className="legend legend-vertex">Vértice factible</span>}
        <span className="legend legend-out">Vértice no factible</span>
        {stepIndex !== null && <span className="legend legend-trace">Recorrido del Simplex</span>}
        {stepIndex !== null && <span className="legend legend-objective">Recta de Z por el punto actual</span>}
        {stepIndex === null && objective && (
          <span className="legend legend-objective math">
            <LinearExpression terms={twoVariableTerms(formatRational(objective.a, format), formatRational(objective.b, format))} />{" "}
            = {formatRational(objective.z, format)}
          </span>
        )}
      </figcaption>
    </figure>
  );
}

"""Método gráfico del dominio → `graphical` del contrato."""

from __future__ import annotations

from fractions import Fraction

from ..domain.graphical import GraphicalSolution, Point
from ..schemas import (
    GraphApplicable,
    Graphical,
    GraphNotApplicable,
    GraphPoint,
    GraphVertex,
    GraphViewBounds,
    InfeasibleCorner,
    ObjectiveLine,
)
from .values import to_text


def graphical_model(solution: GraphicalSolution | None) -> Graphical:
    if solution is None:
        return GraphNotApplicable(applicable=False)
    return GraphApplicable(
        applicable=True,
        region_empty=solution.region_empty,
        region_bounded=solution.region_bounded,
        vertices=[
            GraphVertex(
                label=vertex.label,
                x1=to_text(vertex.point[0]),
                x2=to_text(vertex.point[1]),
                z=to_text(vertex.z),
                optimal=vertex.optimal,
                lines=vertex.lines,
            )
            for vertex in solution.vertices
        ],
        infeasible_corners=[
            InfeasibleCorner(
                x1=to_text(corner.point[0]), x2=to_text(corner.point[1]), z=to_text(corner.z), lines=corner.lines
            )
            for corner in solution.infeasible_corners
        ],
        objective_line=_objective_line(solution.objective_line),
        status=solution.status,
        multiple_optima=solution.multiple_optima,
        view_bounds=GraphViewBounds(x_max=to_text(solution.view[0]), y_max=to_text(solution.view[1])),
        region_polygon=[_point(point) for point in solution.region_polygon],
        cut_points=[_point(point) for point in solution.cut_points],
    )


def _objective_line(line: tuple[Fraction, Fraction, Fraction] | None) -> ObjectiveLine | None:
    if line is None:
        return None
    a, b, z = line
    return ObjectiveLine(a=to_text(a), b=to_text(b), z=to_text(z))


def _point(point: Point) -> GraphPoint:
    return GraphPoint(x1=to_text(point[0]), x2=to_text(point[1]))

"""Método gráfico exacto para problemas con dos variables.

Calcula las esquinas de la región factible, el óptimo, la recta de Z y el
polígono visible con fracciones exactas. `mappers.graphical` lo escribe en el contrato.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from functools import cmp_to_key
from typing import Literal, TypeAlias

from .problem import LinearConstraint, LinearProgram

Point: TypeAlias = tuple[Fraction, Fraction]
Line: TypeAlias = tuple[Fraction, Fraction, Fraction, str]
Status = Literal["optimal", "infeasible", "unbounded"]

VIEW_MARGIN = Fraction(6, 5)
"""La vista deja un 20 % de espacio después de la esquina más lejana."""


@dataclass(frozen=True)
class Vertex:
    label: str
    point: Point
    z: Fraction
    optimal: bool
    lines: list[str]


@dataclass(frozen=True)
class Corner:
    """Intersección de dos fronteras que no cumple todas las restricciones."""

    point: Point
    z: Fraction
    lines: list[str]


@dataclass(frozen=True)
class GraphicalSolution:
    region_empty: bool
    region_bounded: bool
    vertices: list[Vertex]
    infeasible_corners: list[Corner]
    objective_line: tuple[Fraction, Fraction, Fraction] | None
    """(a, b, z) de la recta a·x1 + b·x2 = z que pasa por el óptimo."""
    status: Status
    multiple_optima: bool
    view: Point
    """Esquina superior derecha de la vista (x_max, y_max)."""
    region_polygon: list[Point]
    cut_points: list[Point]
    """Puntos donde la vista corta una región no acotada."""


def build_graphical(problem: LinearProgram) -> GraphicalSolution | None:
    """Resuelve el problema por el método gráfico; None si no tiene dos variables."""
    if problem.variable_count != 2:
        return None

    objective: Point = (problem.objective[0], problem.objective[1])
    constraints = problem.constraints
    candidates = _corner_candidates(constraints)
    feasible = [point for point in candidates if all(_satisfies(c, point) for c in constraints)]

    recession = _recession_interval(constraints)
    status = _status(feasible, recession, objective, problem.sense)
    values = {point: _z(objective, point) for point in feasible}
    best_value, optimal_points = _optimum(values, problem.sense) if status == "optimal" else (None, set())
    multiple_optima = status == "optimal" and (
        len(optimal_points) > 1
        or (recession is not None and _objective_is_flat_on_recession(recession, objective))
    )

    view = _view(candidates)
    region_polygon = _clipped_region(constraints, *view) if feasible else []
    return GraphicalSolution(
        region_empty=not feasible,
        region_bounded=recession is None,
        vertices=[
            Vertex(_label(index), point, values[point], point in optimal_points, _active_lines(constraints, point))
            for index, point in enumerate(_sort_vertices(feasible))
        ],
        infeasible_corners=[
            Corner(point, _z(objective, point), _active_lines(constraints, point))
            for point in sorted(candidates.difference(feasible))
        ],
        objective_line=None if best_value is None else (objective[0], objective[1], best_value),
        status=status,
        multiple_optima=multiple_optima,
        view=view,
        region_polygon=region_polygon,
        cut_points=[point for point in region_polygon if point[0] == view[0] or point[1] == view[1]],
    )


def _boundary_lines(constraints: list[LinearConstraint]) -> list[Line]:
    """Rectas frontera de las restricciones (sin las de coeficientes 0) y de los ejes."""
    lines: list[Line] = [
        (constraint.coefficients[0], constraint.coefficients[1], constraint.rhs, f"R{index}")
        for index, constraint in enumerate(constraints, start=1)
        if constraint.coefficients[0] != 0 or constraint.coefficients[1] != 0
    ]
    lines.append((Fraction(1), Fraction(0), Fraction(0), "x1=0"))
    lines.append((Fraction(0), Fraction(1), Fraction(0), "x2=0"))
    return lines


def _corner_candidates(constraints: list[LinearConstraint]) -> set[Point]:
    """Las únicas esquinas posibles son intersecciones de dos fronteras en el primer cuadrante."""
    lines = _boundary_lines(constraints)
    candidates: set[Point] = set()
    for index, first in enumerate(lines):
        for second in lines[index + 1 :]:
            point = _intersection(first, second)
            if point is not None and point[0] >= 0 and point[1] >= 0:
                candidates.add(point)
    return candidates


def _status(
    feasible: list[Point],
    recession: tuple[Fraction, Fraction] | None,
    objective: Point,
    sense: str,
) -> Status:
    if not feasible:
        return "infeasible"
    if recession is not None and _objective_improves_along_recession(recession, objective, sense):
        return "unbounded"
    return "optimal"


def _optimum(values: dict[Point, Fraction], sense: str) -> tuple[Fraction, set[Point]]:
    best = (max if sense == "max" else min)(values.values())
    return best, {point for point, value in values.items() if value == best}


def _view(candidates: set[Point]) -> Point:
    x_max = max(Fraction(1), *(point[0] for point in candidates)) * VIEW_MARGIN
    y_max = max(Fraction(1), *(point[1] for point in candidates)) * VIEW_MARGIN
    return x_max, y_max


def _z(objective: Point, point: Point) -> Fraction:
    return objective[0] * point[0] + objective[1] * point[1]


def _intersection(first: Line, second: Line) -> Point | None:
    """Resuelve dos rectas; devuelve None si son paralelas o coincidentes."""
    a1, b1, rhs1, _ = first
    a2, b2, rhs2, _ = second
    determinant = a1 * b2 - a2 * b1
    if determinant == 0:
        return None
    return (
        (rhs1 * b2 - rhs2 * b1) / determinant,
        (a1 * rhs2 - a2 * rhs1) / determinant,
    )


def _satisfies(constraint: LinearConstraint, point: Point) -> bool:
    a, b = constraint.coefficients
    lhs = a * point[0] + b * point[1]
    rhs = constraint.rhs
    if constraint.relation == "<=":
        return lhs <= rhs
    if constraint.relation == ">=":
        return lhs >= rhs
    return lhs == rhs


def _active_lines(constraints: list[LinearConstraint], point: Point) -> list[str]:
    lines = []
    for index, constraint in enumerate(constraints, start=1):
        a, b = constraint.coefficients
        if a * point[0] + b * point[1] == constraint.rhs:
            lines.append(f"R{index}")
    if point[0] == 0:
        lines.append("x1=0")
    if point[1] == 0:
        lines.append("x2=0")
    return lines


def _compare_around_centroid(first: Point, second: Point, center: Point) -> int:
    """Compara ángulos en [-pi, pi] usando solo operaciones racionales."""
    first_vector = (first[0] - center[0], first[1] - center[1])
    second_vector = (second[0] - center[0], second[1] - center[1])

    def half(vector: Point) -> int:
        return 0 if vector[1] < 0 else 1

    first_half = half(first_vector)
    second_half = half(second_vector)
    if first_half != second_half:
        return -1 if first_half < second_half else 1

    cross = first_vector[0] * second_vector[1] - first_vector[1] * second_vector[0]
    if cross:
        return -1 if cross > 0 else 1
    dot = first_vector[0] * second_vector[0] + first_vector[1] * second_vector[1]
    if dot < 0:
        return -1 if first_vector[0] > 0 else 1
    return (first > second) - (first < second)


def _sort_vertices(points: list[Point]) -> list[Point]:
    if len(points) < 2:
        return points
    center = (
        sum((point[0] for point in points), Fraction()) / len(points),
        sum((point[1] for point in points), Fraction()) / len(points),
    )
    return sorted(points, key=cmp_to_key(lambda a, b: _compare_around_centroid(a, b, center)))


def _recession_interval(constraints: list[LinearConstraint]) -> tuple[Fraction, Fraction] | None:
    """Busca direcciones no nulas d=(t, 1-t) de la región de recesión."""
    lower, upper = Fraction(0), Fraction(1)
    for constraint in constraints:
        a, b = constraint.coefficients
        slope = a - b
        intercept = b
        relation = constraint.relation

        if relation == "=":
            if slope == 0:
                if intercept != 0:
                    return None
                continue
            value = -intercept / slope
            if value < lower or value > upper:
                return None
            lower = upper = value
            continue

        # En <= se cambia el signo para que las dos desigualdades queden como >= 0.
        if relation == "<=":
            slope, intercept = -slope, -intercept

        if slope == 0:
            if intercept < 0:
                return None
        elif slope > 0:
            lower = max(lower, -intercept / slope)
        else:
            upper = min(upper, -intercept / slope)
        if lower > upper:
            return None
    return lower, upper


def _objective_improves_along_recession(
    interval: tuple[Fraction, Fraction],
    objective: tuple[Fraction, Fraction],
    sense: str,
) -> bool:
    c1, c2 = objective
    lower, upper = interval
    values = (c2 + (c1 - c2) * lower, c2 + (c1 - c2) * upper)
    if sense == "max":
        return max(values) > 0
    return min(values) < 0


def _objective_is_flat_on_recession(
    interval: tuple[Fraction, Fraction],
    objective: tuple[Fraction, Fraction],
) -> bool:
    c1, c2 = objective
    lower, upper = interval
    values = (c2 + (c1 - c2) * lower, c2 + (c1 - c2) * upper)
    return min(values) <= 0 <= max(values)


def _clip_half_plane(
    polygon: list[Point],
    a: Fraction,
    b: Fraction,
    rhs: Fraction,
) -> list[Point]:
    """Recorta un polígono al semiplano a*x1 + b*x2 <= rhs."""
    if not polygon:
        return []

    clipped: list[Point] = []
    for index, current in enumerate(polygon):
        following = polygon[(index + 1) % len(polygon)]
        current_value = a * current[0] + b * current[1] - rhs
        following_value = a * following[0] + b * following[1] - rhs

        if current_value <= 0:
            clipped.append(current)
        if (current_value < 0 < following_value) or (following_value < 0 < current_value):
            ratio = current_value / (current_value - following_value)
            clipped.append(
                (
                    current[0] + ratio * (following[0] - current[0]),
                    current[1] + ratio * (following[1] - current[1]),
                )
            )

    deduplicated: list[Point] = []
    for point in clipped:
        if not deduplicated or point != deduplicated[-1]:
            deduplicated.append(point)
    if len(deduplicated) > 1 and deduplicated[0] == deduplicated[-1]:
        deduplicated.pop()
    return deduplicated


def _clipped_region(constraints: list[LinearConstraint], x_max: Fraction, y_max: Fraction) -> list[Point]:
    """Obtiene el polígono factible recortado al rectángulo visible."""
    polygon = [
        (Fraction(0), Fraction(0)),
        (x_max, Fraction(0)),
        (x_max, y_max),
        (Fraction(0), y_max),
    ]
    for constraint in constraints:
        a, b = constraint.coefficients
        rhs = constraint.rhs
        if constraint.relation == "<=":
            polygon = _clip_half_plane(polygon, a, b, rhs)
        elif constraint.relation == ">=":
            polygon = _clip_half_plane(polygon, -a, -b, -rhs)
        else:
            polygon = _clip_half_plane(polygon, a, b, rhs)
            polygon = _clip_half_plane(polygon, -a, -b, -rhs)
        if not polygon:
            break
    return polygon


def _label(index: int) -> str:
    """Genera etiquetas A..Z, AA..AZ, etc."""
    result = ""
    while index >= 0:
        index, remainder = divmod(index, 26)
        result = chr(ord("A") + remainder) + result
        index -= 1
    return result

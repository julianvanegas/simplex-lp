"""Plantilla con nombres: la formulación que produce el modelo y que completa el usuario.

Cada lado de una expresión es una lista de términos. Un término usa el nombre de una
variable, `const` para un número suelto o `$total` para la suma de todas las variables.
Un valor `None` es un dato que el problema necesita y no da; `sense` en None significa que el
problema no dice si se maximiza o se minimiza.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Iterator, Literal

from .errors import InvalidTemplate

Sense = Literal["max", "min"]
Relation = Literal["<=", ">=", "="]
GapKind = Literal["sense", "objective", "coefficient", "limit", "share"]

CONSTANT = "const"
TOTAL = "$total"
SENSE_GAP = "sense"
"""Identificador del dato faltante cuando no se sabe si se maximiza o se minimiza."""
MAX_DIMENSION = 20
"""Máximo de variables y de restricciones de un problema formulado."""


@dataclass(frozen=True)
class Term:
    variable: str
    value: Fraction | None


@dataclass(frozen=True)
class Constraint:
    left: tuple[Term, ...]
    relation: Relation
    right: tuple[Term, ...]


@dataclass(frozen=True)
class Gap:
    """Un dato faltante y dónde está."""

    id: str
    kind: GapKind
    variable: str
    expression: str
    """La expresión con el hueco marcado: "max 50 mesas + ? sillas"."""


@dataclass(frozen=True)
class Template:
    """Formulación con nombres; puede tener datos faltantes (valores None o `sense` en None)."""

    sense: Sense | None
    variables: tuple[str, ...]
    objective: tuple[Term, ...]
    constraints: tuple[Constraint, ...]

    def __post_init__(self) -> None:
        _check_structure(self)

    def gaps(self) -> list[Gap]:
        """Datos faltantes en orden: primero el sentido, si falta, y luego cada término sin valor."""
        gaps = [self._gap(term_id, term) for term_id, term in self.terms() if term.value is None]
        if self.sense is None:
            expression = f"? {_render(self.objective, SENSE_GAP, 'objective')}"
            gaps.insert(0, Gap(SENSE_GAP, "sense", "", expression))
        return gaps

    def terms(self) -> Iterator[tuple[str, Term]]:
        """Recorre todos los términos con su identificador: "objective.0", "constraints.1.right.0"."""
        for i, term in enumerate(self.objective):
            yield f"objective.{i}", term
        for c, constraint in enumerate(self.constraints):
            for side in ("left", "right"):
                for i, term in enumerate(getattr(constraint, side)):
                    yield f"constraints.{c}.{side}.{i}", term

    def with_value(self, term_id: str, value: Fraction | None) -> Template:
        """Copia de la plantilla con un valor cambiado."""
        parts = term_id.split(".")
        if parts[0] == "objective":
            return replace(self, objective=_replace_at(self.objective, int(parts[1]), value))
        if parts[0] == "constraints" and len(parts) == 4:
            c, side, i = int(parts[1]), parts[2], int(parts[3])
            constraint = self.constraints[c]
            changed = replace(constraint, **{side: _replace_at(getattr(constraint, side), i, value)})
            return replace(self, constraints=self.constraints[:c] + (changed,) + self.constraints[c + 1:])
        raise InvalidTemplate(f"Identificador de dato desconocido: {term_id}")

    def with_sense(self, sense: Sense) -> Template:
        return replace(self, sense=sense)

    def _gap(self, term_id: str, term: Term) -> Gap:
        if term_id.startswith("objective"):
            kind: GapKind = "objective"
            expression = f"{self.sense or '?'} {_render(self.objective, term_id, 'objective')}"
        else:
            c = int(term_id.split(".")[1])
            constraint = self.constraints[c]
            prefix = f"constraints.{c}"
            left = _render(constraint.left, term_id, f"{prefix}.left")
            right = _render(constraint.right, term_id, f"{prefix}.right")
            expression = f"{left} {constraint.relation} {right}"
            kind = "limit" if term.variable == CONSTANT else "share" if term.variable == TOTAL else "coefficient"
        return Gap(term_id, kind, term.variable, expression)


def _replace_at(terms: tuple[Term, ...], index: int, value: Fraction | None) -> tuple[Term, ...]:
    if not 0 <= index < len(terms):
        raise InvalidTemplate("El dato indicado no existe en la plantilla.")
    return terms[:index] + (replace(terms[index], value=value),) + terms[index + 1:]


def _render(terms: tuple[Term, ...], gap_id: str, prefix: str) -> str:
    parts = []
    for i, term in enumerate(terms):
        if f"{prefix}.{i}" == gap_id:
            value = "?"
        elif term.value is None:
            value = "…"
        else:
            value = _number(term.value)
        name = "" if term.variable == CONSTANT else "total" if term.variable == TOTAL else term.variable
        parts.append(f"{value} {name}".strip())
    return " + ".join(parts) or "0"


def _number(value: Fraction) -> str:
    return str(value.numerator) if value.denominator == 1 else f"{float(value):g}"


def _check_structure(template: Template) -> None:
    names = template.variables
    if not 1 <= len(names) <= MAX_DIMENSION or len(set(names)) != len(names):
        raise InvalidTemplate(f"Debe haber entre 1 y {MAX_DIMENSION} variables, sin repetir.")
    if any(not name.strip() or name in (CONSTANT, TOTAL) for name in names):
        raise InvalidTemplate("Hay un nombre de variable vacío o reservado.")
    if not 1 <= len(template.constraints) <= MAX_DIMENSION:
        raise InvalidTemplate(f"Debe haber entre 1 y {MAX_DIMENSION} restricciones.")
    if not template.objective:
        raise InvalidTemplate("La función objetivo está vacía.")
    allowed = set(names) | {CONSTANT, TOTAL}
    for _, term in template.terms():
        if term.variable not in allowed:
            raise InvalidTemplate(f"La variable «{term.variable}» no está declarada.")

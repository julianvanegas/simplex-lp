"""Entrada: el problema que recibe `POST /api/solve`.

Validación y saneamiento: solo se aceptan números JSON (no `true` ni `"3"`),
finitos y de magnitud razonable, dentro de las dimensiones admitidas y sin
campos desconocidos. Un error se informa con el lugar exacto, en español.
"""

from __future__ import annotations

import math
from typing import Annotated, Literal

from pydantic import ConfigDict, Field, field_validator, model_validator

from .base import ContractModel

MAX_DIMENSION = 20
"""Máximo de variables y de restricciones que acepta la API."""

MAX_ABS_VALUE = 1e12
"""Mayor valor absoluto de un dato; uno mayor solo encarece la aritmética exacta."""

Sense = Literal["max", "min"]
Relation = Literal["<=", ">=", "="]
Number = Annotated[float, Field(strict=True)]
"""Número JSON: acepta enteros y decimales, rechaza booleanos y texto."""

EXAMPLE = {
    "sense": "max",
    "objective": [3, 5],
    "constraints": [
        {"coefficients": [1, 0], "relation": "<=", "rhs": 4},
        {"coefficients": [0, 2], "relation": "<=", "rhs": 12},
        {"coefficients": [3, 2], "relation": "<=", "rhs": 18},
    ],
}


def check_number(value: float, where: str) -> None:
    if not math.isfinite(value):
        raise ValueError(f"{where} no es un número válido.")
    if abs(value) > MAX_ABS_VALUE:
        raise ValueError(f"{where} pasa del máximo permitido (±{MAX_ABS_VALUE:,.0f}).".replace(",", "."))


class Constraint(ContractModel):
    """Una restricción: coeficientes · x (relación) lado derecho."""

    model_config = ConfigDict(extra="forbid")

    coefficients: list[Number] = Field(description="Coeficiente de cada variable, en el orden x1, x2, …")
    relation: Relation = Field(description="`<=`, `>=` o `=`.")
    rhs: Number = Field(description="Lado derecho; puede ser negativo.")


class Problem(ContractModel):
    """Problema que recibe `POST /api/solve`."""

    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [EXAMPLE]})

    sense: Sense = Field(description="`max` para maximizar Z, `min` para minimizarla.")
    objective: list[Number] = Field(description=f"Coeficientes de Z (entre 1 y {MAX_DIMENSION} variables).")
    constraints: list[Constraint] = Field(description=f"Entre 1 y {MAX_DIMENSION} restricciones; x ≥ 0 es implícito.")

    @field_validator("objective")
    @classmethod
    def check_objective(cls, objective: list[float]) -> list[float]:
        if not 1 <= len(objective) <= MAX_DIMENSION:
            raise ValueError(f"El número de variables debe estar entre 1 y {MAX_DIMENSION}.")
        for j, value in enumerate(objective, start=1):
            check_number(value, f"El coeficiente de x{j} en la función objetivo")
        return objective

    @field_validator("constraints")
    @classmethod
    def check_constraint_count(cls, constraints: list[Constraint]) -> list[Constraint]:
        if not 1 <= len(constraints) <= MAX_DIMENSION:
            raise ValueError(f"El número de restricciones debe estar entre 1 y {MAX_DIMENSION}.")
        return constraints

    @model_validator(mode="after")
    def check_dimensions(self) -> Problem:
        n = len(self.objective)
        for i, constraint in enumerate(self.constraints, start=1):
            if len(constraint.coefficients) != n:
                raise ValueError(
                    f"La restricción {i} tiene {len(constraint.coefficients)} coeficientes, "
                    f"pero la función objetivo tiene {n} variables."
                )
            for j, value in enumerate(constraint.coefficients, start=1):
                check_number(value, f"El coeficiente de x{j} en la restricción {i}")
            check_number(constraint.rhs, f"El lado derecho de la restricción {i}")
        return self

"""Sensibilidad del dominio → `sensitivity` del contrato."""

from __future__ import annotations

from ..domain.sensitivity import SensitivityReport
from ..schemas import ConstraintSensitivity, Sensitivity, VariableSensitivity
from .values import optional_text, to_text


def sensitivity_model(report: SensitivityReport | None) -> Sensitivity | None:
    if report is None:
        return None
    return Sensitivity(
        variables=[
            VariableSensitivity(
                name=variable.name,
                final_value=to_text(variable.final_value),
                reduced_cost=to_text(variable.reduced_cost),
                objective_coefficient=to_text(variable.objective_coefficient),
                allowable_increase=optional_text(variable.allowable_increase),
                allowable_decrease=optional_text(variable.allowable_decrease),
            )
            for variable in report.variables
        ],
        constraints=[
            ConstraintSensitivity(
                name=constraint.name,
                final_value=to_text(constraint.final_value),
                shadow_price=to_text(constraint.shadow_price),
                rhs=to_text(constraint.rhs),
                allowable_increase=optional_text(constraint.allowable_increase),
                allowable_decrease=optional_text(constraint.allowable_decrease),
            )
            for constraint in report.constraints
        ],
    )

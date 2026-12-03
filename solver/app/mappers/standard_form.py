"""Forma estándar del dominio → `standardForm` del contrato."""

from __future__ import annotations

from ..domain.rational import BigM
from ..domain.standard_form import AugmentedForm
from ..schemas import ObjectiveRow, ObjectiveTerm, StandardConstraint, StandardForm, StandardVariable, Term
from .values import big_m_value, to_text


def standard_form_model(form: AugmentedForm) -> StandardForm:
    return StandardForm(
        min_to_max=form.min_to_max,
        objective_target="-Z" if form.min_to_max else "Z",
        variables=[StandardVariable(name=v.name, kind=v.kind, constraint=v.constraint) for v in form.variables],
        objective=[
            ObjectiveTerm(var=variable.name, coef=big_m_value(cost))
            for variable, cost in zip(form.variables, form.costs)
            if variable.kind in ("decision", "artificial")
        ],
        constraints=[
            StandardConstraint(
                index=constraint.index,
                flipped=constraint.flipped,
                original_relation=constraint.original_relation,
                normalized_relation=constraint.relation,
                terms=[
                    Term(var=variable.name, coef=to_text(coefficient))
                    for variable, coefficient in zip(form.variables, row)
                    if coefficient != 0
                ],
                rhs=to_text(constraint.rhs),
            )
            for constraint, row in zip(form.constraints, form.matrix)
        ],
        initial_basis=[form.variables[column].name for column in form.basis],
        row0_before_pricing=ObjectiveRow(
            coefficients=[big_m_value(value) for value in form.row0_before_pricing],
            rhs=big_m_value(BigM()),
        ),
        priced_out_rows=form.priced_out_rows,
    )

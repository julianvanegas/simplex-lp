"""Conversión entre el contrato HTTP y el dominio."""

from fractions import Fraction

from ..application.use_cases import Outcome
from ..domain.formulated import FormulatedProblem
from ..domain.template import Constraint, Template, Term
from .schemas import (FormulatedConstraintDTO, FormulatedProblemDTO, OutcomeResponse, QuestionDTO, ResponseConstraintDTO, ResponseTemplateDTO, ResponseTermDTO,
                      TemplateDTO, TermDTO)


def template_from_dto(dto: TemplateDTO) -> Template:
    return Template(
        sense=dto.sense,
        variables=tuple(dto.variables),
        objective=_terms_from_dto(dto.objective),
        constraints=tuple(
            Constraint(_terms_from_dto(c.left), c.relation, _terms_from_dto(c.right)) for c in dto.constraints
        ),
    )


def outcome_to_response(outcome: Outcome) -> OutcomeResponse:
    return OutcomeResponse(
        status=outcome.status,
        template=_template_to_dto(outcome.template),
        questions=[QuestionDTO(id=q.id, text=q.text) for q in outcome.questions],
        problem=None if outcome.problem is None else _problem_to_dto(outcome.problem),
    )


def _terms_from_dto(terms: list[TermDTO]) -> tuple[Term, ...]:
    return tuple(Term(t.variable, None if t.value is None else Fraction(str(t.value))) for t in terms)


def _template_to_dto(template: Template) -> ResponseTemplateDTO:
    return ResponseTemplateDTO(
        sense=template.sense,
        variables=list(template.variables),
        objective=_terms_to_dto(template.objective),
        constraints=[
            ResponseConstraintDTO(left=_terms_to_dto(c.left), relation=c.relation, right=_terms_to_dto(c.right))
            for c in template.constraints
        ],
    )


def _terms_to_dto(terms: tuple[Term, ...]) -> list[ResponseTermDTO]:
    return [ResponseTermDTO(variable=t.variable, value=None if t.value is None else float(t.value)) for t in terms]


def _problem_to_dto(problem: FormulatedProblem) -> FormulatedProblemDTO:
    return FormulatedProblemDTO(
        sense=problem.sense,
        objective=[_json_number(c) for c in problem.objective],
        constraints=[
            FormulatedConstraintDTO(
                coefficients=[_json_number(a) for a in c.coefficients], relation=c.relation, rhs=_json_number(c.rhs)
            )
            for c in problem.constraints
        ],
    )


def _json_number(value: Fraction) -> int | float:
    return int(value) if value.denominator == 1 else float(value)

"""Rutas HTTP. Solo traducen entre HTTP y los casos de uso."""

from fastapi import APIRouter

from ..application.use_cases import Answer, CompleteProblem, FormulateProblem
from .docs import MODEL_RESPONSES
from .mappers import outcome_to_response, template_from_dto
from .schemas import CompleteRequest, FormulateRequest, HealthResponse, OutcomeResponse


def build_router(formulate: FormulateProblem, complete: CompleteProblem) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/health", tags=["Estado"], summary="Estado del servicio", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse()

    @router.post("/formulate", tags=["Formulación"], summary="Plantear el problema",
                 response_model=OutcomeResponse, response_model_by_alias=True, responses=MODEL_RESPONSES,
                 description="Devuelve el problema formulado o las preguntas para completarlo.")
    def formulate_problem(request: FormulateRequest) -> OutcomeResponse:
        return outcome_to_response(formulate.execute(request.problem, request.language))

    @router.post("/complete", tags=["Formulación"], summary="Completar el problema",
                 response_model=OutcomeResponse, response_model_by_alias=True, responses=MODEL_RESPONSES,
                 description="Recibe las respuestas y la plantilla del turno anterior.")
    def complete_problem(request: CompleteRequest) -> OutcomeResponse:
        answers = {answer.id: Answer(answer.value, answer.question) for answer in request.answers}
        template = template_from_dto(request.template)
        outcome = complete.execute(template, answers, request.language, request.round, request.problem)
        return outcome_to_response(outcome)

    return router

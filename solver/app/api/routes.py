"""Rutas HTTP. No calculan nada: validan con el contrato y llaman al caso de uso."""

from __future__ import annotations

from fastapi import APIRouter

from ..schemas import HealthResponse, Problem, SolveResponse
from ..services import solve_service
from .docs import SOLVE_RESPONSES

router = APIRouter(prefix="/api")


@router.get(
    "/health",
    tags=["Estado"],
    summary="Estado del servicio",
    response_model=HealthResponse,
)
def health() -> HealthResponse:
    return HealthResponse()


@router.post(
    "/solve",
    tags=["Cálculo"],
    summary="Resolver un problema",
    description=(
        "Devuelve el recorrido de los dos métodos, la solución, la sensibilidad, el método gráfico y la comparación. "
        "Si un método falla, llega en `null`."
    ),
    response_model=SolveResponse,
    response_model_by_alias=True,
    # Omite solo los campos opcionales del contrato que no se asignaron
    # (firstOptimal, alternateEntering); los null obligatorios sí se envían.
    response_model_exclude_unset=True,
    response_description="Los dos recorridos, la solución, la sensibilidad y el gráfico.",
    responses=SOLVE_RESPONSES,
)
def solve(problem: Problem) -> SolveResponse:
    return solve_service.solve(problem)

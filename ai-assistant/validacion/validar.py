"""Validación con problemas conocidos.

Envía cada problema al servicio como lo haría un usuario, responde las preguntas con los
datos preparados del caso y compara el JSON obtenido con el esperado (sin importar el orden
de las restricciones ni de las variables).

Uso, desde `ai-assistant/`:

    python validacion/validar.py                       # servicio local en el puerto 8001
    python validacion/validar.py --url https://...     # servicio desplegado
"""

import argparse
import json
import sys
import time
from fractions import Fraction
from itertools import permutations
from pathlib import Path

import httpx

CASES = Path(__file__).with_name("casos.json")
MAX_ROUNDS = 3


def canonical(problem: dict, order: tuple[int, ...]) -> tuple:
    """Forma única: variables en `order`, filas ">=" pasadas a "<=" y escaladas; sin x >= 0."""
    def exact(value: float) -> Fraction:
        return Fraction(value).limit_denominator(1000)

    objective = tuple(exact(problem["objective"][j]) for j in order)
    rows = set()
    for c in problem["constraints"]:
        coefficients = [exact(c["coefficients"][j]) for j in order]
        relation, rhs = c["relation"], exact(c["rhs"])
        if relation == ">=":
            coefficients, relation, rhs = [-a for a in coefficients], "<=", -rhs
        nonzero = [a for a in coefficients if a]
        if not nonzero:
            continue
        if relation == "<=" and rhs == 0 and len(nonzero) == 1 and nonzero[0] < 0:
            continue  # No negatividad: la app ya la supone.
        scale = abs(nonzero[0])
        rows.add((tuple(a / scale for a in coefficients), relation, rhs / scale))
    return problem["sense"], objective, frozenset(rows)


def same_problem(obtained: dict, expected: dict) -> bool:
    n = len(expected["objective"])
    if len(obtained["objective"]) != n:
        return False
    target = canonical(expected, tuple(range(n)))
    return any(canonical(obtained, order) == target for order in permutations(range(n)))


def gap_kind(template: dict, gap_id: str) -> str:
    """Tipo del hueco, para elegir la respuesta preparada: sense, objective, limit, share o coefficient."""
    parts = gap_id.split(".")
    if parts[0] == "sense":
        return "sense"
    if parts[0] == "objective":
        return "objective"
    term = template["constraints"][int(parts[1])][parts[2]][int(parts[3])]
    return {"const": "limit", "$total": "share"}.get(term["variable"], "coefficient")


def run_case(client: httpx.Client, case: dict) -> tuple[bool, str, int]:
    """Devuelve (correcto, detalle, preguntas hechas)."""
    response = client.post("/api/formulate", json={"problem": case["problema"], "language": case["idioma"]})
    response.raise_for_status()
    outcome = response.json()
    asked = 0
    for round_ in range(1, MAX_ROUNDS + 1):
        if outcome["status"] != "needs_input":
            break
        answers = []
        for question in outcome["questions"]:
            kind = gap_kind(outcome["template"], question["id"])
            if kind not in case["respuestas"]:
                return False, f"pregunta inesperada ({kind}): {question['text']}", asked + 1
            answers.append({"id": question["id"], "value": case["respuestas"][kind]})
        asked += len(answers)
        response = client.post("/api/complete", json={
            "template": outcome["template"], "answers": answers, "language": case["idioma"], "round": round_,
            "problem": case["problema"]})
        response.raise_for_status()
        outcome = response.json()
    if outcome["status"] != "complete":
        return False, f"quedó en estado {outcome['status']}", asked
    if not same_problem(outcome["problem"], case["esperado"]):
        return False, "formulación distinta: " + json.dumps(outcome["problem"], ensure_ascii=False), asked
    return True, "", asked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--url", default="http://localhost:8001")
    parser.add_argument("--pausa", type=float, default=3.0, help="segundos entre casos, por el límite de Groq")
    args = parser.parse_args()

    cases = json.loads(CASES.read_text(encoding="utf-8"))["casos"]
    passed = 0
    with httpx.Client(base_url=args.url, timeout=120) as client:
        for i, case in enumerate(cases):
            if i:
                time.sleep(args.pausa)
            try:
                ok, detail, asked = run_case(client, case)
            except httpx.HTTPError as error:
                ok, detail, asked = False, f"error HTTP: {error}", 0
            passed += ok
            print(f"{'OK   ' if ok else 'FALLA'} {case['id']:<36} preguntas: {asked}  {detail}")
    print(f"\n{passed} de {len(cases)} casos correctos")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())

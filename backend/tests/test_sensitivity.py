from app.models import Problem
from app.sensitivity import interpret_sensitivity
from app.solver import solve


def test_sensitivity_interpretations_cover_variables_and_constraints_in_spanish():
    problem = Problem.model_validate(
        {
            "sense": "max",
            "objective": [3, 5],
            "constraints": [
                {"coefficients": [1, 0], "relation": "<=", "rhs": 4},
                {"coefficients": [0, 2], "relation": "<=", "rhs": 12},
                {"coefficients": [3, 2], "relation": "<=", "rhs": 18},
            ],
        }
    )
    sensitivity = solve(problem).sensitivity
    assert sensitivity is not None

    explanations = interpret_sensitivity(sensitivity)

    assert len(explanations) == 5
    assert "precio sombra es 0" in explanations[0]
    assert "no cambia Z" in explanations[0]
    assert "Rango del lado derecho: 2 a sin límite superior" in explanations[0]
    assert "aumenta Z en 3/2" in explanations[1]
    assert "Variable x1:" in explanations[3]
    assert "Rango del coeficiente objetivo: 0 a 15/2" in explanations[3]

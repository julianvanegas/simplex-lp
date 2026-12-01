"""Pruebas de la aritmética exacta y de los valores con M."""

from fractions import Fraction

import pytest

from app.rational import BigM, to_fraction, to_text

F = Fraction


# ---------------------------------------------------------------- fracciones


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.1, F(1, 10)),
        (0.4, F(2, 5)),
        (-2.75, F(-11, 4)),
        (3.0, F(3)),
        (-0.0, F(0)),
        (1e-7, F(1, 10**7)),
        (1e22, F(10**22)),
        (7, F(7)),
        ("2/5", F(2, 5)),
        (F(1, 3), F(1, 3)),
    ],
)
def test_to_fraction_is_exact(value, expected):
    result = to_fraction(value)
    assert isinstance(result, Fraction)
    assert result == expected


def test_decimal_sum_has_no_rounding_error():
    assert to_fraction(0.1) + to_fraction(0.2) == to_fraction(0.3)


@pytest.mark.parametrize(
    ("value", "text"),
    [(F(2, 5), "2/5"), (F(-3), "-3"), (F(0), "0"), (F(4, 8), "1/2"), (F(1, -2), "-1/2"), (6, "6")],
)
def test_to_text_follows_contract(value, text):
    assert to_text(value) == text


def test_to_text_rejects_float():
    with pytest.raises(TypeError):
        to_text(0.4)


# ---------------------------------------------------------------- operaciones con M


def test_add_and_subtract():
    a = BigM(F(2, 5), F(-11, 10))
    b = BigM(F(3, 5), F(1, 10))
    assert a + b == BigM(1, -1)
    assert a - b == BigM(F(-1, 5), F(-6, 5))
    assert -a == BigM(F(-2, 5), F(11, 10))


def test_operates_with_plain_numbers_on_both_sides():
    a = BigM(2, 3)
    assert a + 1 == BigM(3, 3)
    assert F(1, 2) + a == BigM(F(5, 2), 3)
    assert a - F(1, 2) == BigM(F(3, 2), 3)
    assert 1 - a == BigM(-1, -3)


def test_sum_builtin():
    assert sum([BigM(1, 2), BigM(3, -5)]) == BigM(4, -3)


def test_multiply_by_fraction():
    a = BigM(4, -6)
    assert a * F(1, 2) == BigM(2, -3)
    assert F(1, 2) * a == BigM(2, -3)
    assert a * 0 == BigM()


def test_product_of_two_big_m_is_not_defined():
    with pytest.raises(TypeError):
        BigM(0, 1) * BigM(0, 1)


def test_floats_are_rejected():
    with pytest.raises(TypeError):
        BigM(0.5, 0)
    with pytest.raises(TypeError):
        BigM(0, 0.5)
    with pytest.raises(TypeError):
        BigM(1, 1) + 0.5
    with pytest.raises(TypeError):
        0.5 * BigM(1, 1)
    with pytest.raises(TypeError):
        BigM(1, 1) < 0.5


def test_pricing_out_an_artificial():
    """Renglón 0 de una fila con artificial: (c + M·coef) menos M veces la fila."""
    row0 = [BigM(F(2, 5)), BigM(F(1, 2)), BigM(0, 1)]
    row = [F(3, 5), F(2, 5), F(1)]
    priced = [cost - BigM(0, 1) * coef for cost, coef in zip(row0, row)]
    assert priced == [BigM(F(2, 5), F(-3, 5)), BigM(F(1, 2), F(-2, 5)), BigM()]


# ---------------------------------------------------------------- comparación


def test_m_decides_before_c():
    assert BigM(1000, -1) < BigM(-1000, 0)
    assert BigM(-1000, 1) > BigM(1000, 0)


def test_c_breaks_ties_in_m():
    assert BigM(-5, -1) < BigM(-3, -1)
    assert BigM(2, 1) >= BigM(2, 1)
    assert BigM(2, 1) <= BigM(2, 1)


def test_compares_with_zero():
    assert BigM(500, F(-1, 10)) < 0
    assert BigM(-500, F(1, 10)) > 0
    assert BigM(-1, 0) < 0
    assert BigM() == 0
    assert 0 < BigM(0, 1)


def test_min_finds_most_negative():
    costs = [BigM(5, -2), BigM(-100, 0), BigM(4, -2), BigM(0, 3)]
    assert min(costs) == BigM(4, -2)


def test_equal_values_share_hash():
    assert hash(BigM(F(1, 2), 0)) == hash(F(1, 2))
    assert len({BigM(1, 2), BigM(F(2, 2), F(4, 2)), BigM(2, 1)}) == 2


# ---------------------------------------------------------------- contrato


def test_to_model_matches_contract():
    assert BigM(F(2, 5), F(-11, 10)).to_model().model_dump(by_alias=True) == {"c": "2/5", "m": "-11/10"}
    assert BigM().to_model().model_dump(by_alias=True) == {"c": "0", "m": "0"}

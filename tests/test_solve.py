"""Tests for the product-mix model in solve.py.

The optimum of this small model can be checked by hand: solving
2X + Y = 100 and X + 2Y = 80 gives X = 40 and Y = 20, for a profit of 2200.
"""

import pulp
import pytest

import solve


def run_model(integer):
    """Build and solve the model, returning (problem, X, Y)."""
    problem, x, y = solve.build(integer)
    problem.solve(pulp.PULP_CBC_CMD(msg=False))
    return problem, x.value(), y.value()


@pytest.mark.parametrize("integer", [False, True], ids=["continuous", "integer"])
def test_optimum_is_40_and_20(integer):
    problem, x, y = run_model(integer)
    assert pulp.LpStatus[problem.status] == "Optimal"
    assert x == pytest.approx(40)
    assert y == pytest.approx(20)
    assert pulp.value(problem.objective) == pytest.approx(2200)


@pytest.mark.parametrize("integer", [False, True], ids=["continuous", "integer"])
def test_optimum_uses_all_capacity(integer):
    """Both constraints are binding: no machine hours and no labour left over."""
    _, x, y = run_model(integer)
    assert 2 * x + y == pytest.approx(solve.MACHINE_HOURS)
    assert x + 2 * y == pytest.approx(solve.LABOUR_HOURS)


def test_number_prints_whole_values_without_a_decimal_point():
    assert solve.number(40.0) == 40
    assert solve.number(40.5) == 40.5

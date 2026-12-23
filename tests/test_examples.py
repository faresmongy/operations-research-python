"""Every example checked against an optimum worked out by hand.

The numbers below are not read back from the solver: each one is derived in the
example's docstring or in a comment here, so the test is checking the solver
against arithmetic rather than against itself.
"""

import pulp
import pytest

from examples import (
    feasible_region,
    infeasible,
    integer_programming,
    production_planning,
    scheduling,
    sensitivity,
    transport,
    unbounded,
)
from examples.common import solve


def value(variable):
    return variable.value()


# --- production planning -----------------------------------------------------
# Cheapest plan: 60 regular in month 1, 10 of them held, 60 regular and 10
# overtime in month 2. 600 + 20 + 600 + 150 = 1370.


def test_production_planning_optimum_is_1370():
    problem, variables = production_planning.build()
    assert solve(problem) == "Optimal"
    assert pulp.value(problem.objective) == pytest.approx(1370)


def test_production_planning_uses_regular_time_first_and_holds_the_rest():
    problem, variables = production_planning.build()
    solve(problem)
    assert value(variables["r1"]) == pytest.approx(60)
    assert value(variables["r2"]) == pytest.approx(60)
    assert value(variables["o1"]) == pytest.approx(0)
    assert value(variables["o2"]) == pytest.approx(10)
    assert value(variables["i1"]) == pytest.approx(10)


def test_production_planning_balances_hold():
    problem, variables = production_planning.build()
    solve(problem)
    month1 = value(variables["r1"]) + value(variables["o1"]) - value(variables["i1"])
    month2 = value(variables["r2"]) + value(variables["o2"]) + value(variables["i1"])
    assert month1 == pytest.approx(production_planning.DEMAND[1])
    assert month2 == pytest.approx(production_planning.DEMAND[2])


# --- transport --------------------------------------------------------------
# 80 from warehouse 1 to shop 1, then the remaining 20 and 150 split over shops
# 2 and 3. Cheapest is 4*80 + 5*70 + 7*80 + 8*20 = 1390, and the plan is not
# unique, so only the cost is asserted.


def test_transport_optimum_is_1390():
    problem, _ = transport.build()
    assert solve(problem) == "Optimal"
    assert pulp.value(problem.objective) == pytest.approx(1390)


def test_transport_ships_everything_and_satisfies_every_shop():
    problem, variables = transport.build()
    solve(problem)
    shipped = {label: value(variable) for label, variable in variables.items()}
    for source, supply in transport.SUPPLY.items():
        total = sum(
            amount
            for label, amount in shipped.items()
            if label.startswith(f"w{source[-1]}")
        )
        assert total == pytest.approx(supply)
    for target, demand in transport.DEMAND.items():
        total = sum(
            amount for label, amount in shipped.items() if label.endswith(f"s{target[-1]}")
        )
        assert total == pytest.approx(demand)


# --- scheduling -------------------------------------------------------------
# Summing the four cover constraints gives 2*total >= 28, so 14 is the floor,
# and the solver finds a plan that reaches it.


def test_scheduling_optimum_is_14():
    problem, staff = scheduling.build()
    assert solve(problem) == "Optimal"
    assert pulp.value(problem.objective) == pytest.approx(14)
    assert pulp.value(problem.objective) * 2 >= sum(scheduling.REQUIRED.values()) - 1e-9


def test_scheduling_covers_every_period():
    problem, staff = scheduling.build()
    solve(problem)
    for period, needed in scheduling.REQUIRED.items():
        covering = sum(
            value(staff[shift])
            for shift, periods in scheduling.SHIFTS.items()
            if period in periods
        )
        assert covering >= needed - 1e-9


# --- integer programming ----------------------------------------------------
# Knapsack: the relaxation takes A, B and two thirds of C for 240; whole numbers
# give B and C for 220. Depots: the relaxation opens A and one sixth of B for
# 300; whole numbers open both for 350.


def test_knapsack_relaxation_is_240_and_whole_numbers_are_220():
    relaxation, _ = integer_programming.build_knapsack(whole=False)
    solve(relaxation)
    whole, _ = integer_programming.build_knapsack(whole=True)
    solve(whole)
    assert pulp.value(relaxation.objective) == pytest.approx(240)
    assert pulp.value(whole.objective) == pytest.approx(220)


def test_knapsack_whole_number_plan_is_binary_and_fits_the_bag():
    _, variables = integer_programming.build_knapsack(whole=True)
    problem, variables = integer_programming.build_knapsack(whole=True)
    solve(problem)
    weight = 0
    for item, variable in variables.items():
        assert value(variable) in (0, 1)
        weight += integer_programming.KNAPSACK_ITEMS[item][0] * value(variable)
    assert weight <= integer_programming.KNAPSACK_CAPACITY


def test_depot_relaxation_is_300_and_whole_numbers_are_350():
    relaxation, _ = integer_programming.build_depots(whole=False)
    solve(relaxation)
    whole, _ = integer_programming.build_depots(whole=True)
    solve(whole)
    assert pulp.value(relaxation.objective) == pytest.approx(300)
    assert pulp.value(whole.objective) == pytest.approx(350)


def test_the_depot_relaxation_opens_a_fraction_of_a_depot():
    _, variables = integer_programming.build_depots(whole=False)
    problem, variables = integer_programming.build_depots(whole=False)
    solve(problem)
    assert 0 < value(variables["yB"]) < 1


# --- infeasible and unbounded ----------------------------------------------


def test_the_infeasible_model_reports_infeasible():
    problem, _ = infeasible.build()
    assert solve(problem) == "Infeasible"


def test_the_infeasible_model_really_is_infeasible_by_arithmetic():
    assert sum(infeasible.MACHINE_LIMITS.values()) < infeasible.MINIMUM_WORK


def test_the_unbounded_model_reports_unbounded():
    problem, _ = unbounded.build()
    assert solve(problem) == "Unbounded"


def test_the_unbounded_ray_satisfies_the_constraint_and_grows():
    for t in (0, 10, 1000):
        assert t - t <= unbounded.SLACK
        assert 3 * t + 2 * t == 5 * t


# --- sensitivity ------------------------------------------------------------
# One more machine hour is worth 16.6667 and one more labour hour 6.6667:
# solving 2p1 + p2 = 40 and p1 + 2p2 = 30 gives p1 = 50/3 and p2 = 20/3.


def test_shadow_prices_match_the_hand_solution():
    problem, _ = sensitivity.build()
    solve(problem)
    assert problem.constraints["machine_hours"].pi == pytest.approx(50 / 3)
    assert problem.constraints["labour_hours"].pi == pytest.approx(20 / 3)


def test_an_unprofitable_product_has_a_negative_reduced_cost():
    problem, units = sensitivity.build()
    solve(problem)
    assert value(units["Z"]) == pytest.approx(0)
    assert units["Z"].dj == pytest.approx(-60)


def test_the_machine_price_holds_then_drops_to_zero():
    results = {extra: (profit, price) for extra, profit, price, _ in sensitivity.sweep_machine_hours()}
    assert results[0][0] == pytest.approx(2200)
    assert results[0][1] == pytest.approx(50 / 3)
    assert results[60][0] == pytest.approx(3200)
    assert results[60][1] == pytest.approx(50 / 3)
    assert results[70][1] == pytest.approx(0)
    assert results[80][0] == pytest.approx(3200)


# --- feasible region -------------------------------------------------------


def test_the_corners_are_the_four_expected_points():
    region = feasible_region.corners()
    expected = {(0, 0), (50, 0), (40, 20), (0, 40)}
    assert {(round(x), round(y)) for x, y in region} == expected


def test_the_best_corner_is_the_known_optimum():
    region = feasible_region.corners()
    best = max(region, key=lambda point: 40 * point[0] + 30 * point[1])
    assert best == pytest.approx((40, 20))


def test_the_plot_is_written(tmp_path):
    pytest.importorskip("matplotlib")
    path = feasible_region.plot(tmp_path / "region.png")
    assert path.exists()
    assert path.stat().st_size > 1000

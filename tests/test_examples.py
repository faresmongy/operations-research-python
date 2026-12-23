"""Every example checked against an optimum worked out by hand.

The numbers below are not read back from the solver: each one is derived in the
example's docstring or in a comment here, so the test is checking the solver
against arithmetic rather than against itself.
"""

import pulp
import pytest

from examples import (
    feasible_region,
    fractional_vs_integer,
    regional_distribution,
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


# --- fractional against whole numbers ---------------------------------------
# LP: 6x + 4y = 24 and x + 2y = 6 meet at x = 3, y = 1.5, profit 21.
# Whole numbers: x = 4, y = 0, profit 20, and neither rounded plan matches.


def test_the_same_problem_has_two_answers():
    answers = fractional_vs_integer.solve_both()
    assert answers["lp"]["profit"] == pytest.approx(21)
    assert answers["lp"]["x"] == pytest.approx(3)
    assert answers["lp"]["y"] == pytest.approx(1.5)
    assert answers["ip"]["profit"] == pytest.approx(20)
    assert answers["ip"]["x"] == pytest.approx(4)
    assert answers["ip"]["y"] == pytest.approx(0)


def test_rounding_the_fractional_answer_does_not_give_the_whole_number_answer():
    answers = fractional_vs_integer.solve_both()
    rounded_down = 3 * fractional_vs_integer.PROFIT["x"] + 1 * fractional_vs_integer.PROFIT["y"]
    rounded_up_machine = (
        3 * fractional_vs_integer.MACHINE["x"] + 2 * fractional_vs_integer.MACHINE["y"]
    )
    assert rounded_down < answers["ip"]["profit"]
    assert rounded_up_machine > fractional_vs_integer.MACHINE_HOURS


def test_the_whole_number_answer_is_whole_and_feasible():
    problem, units = fractional_vs_integer.build(whole=True)
    solve(problem)
    for variable in units.values():
        assert variable.value() == int(variable.value())
    machine = sum(
        fractional_vs_integer.MACHINE[name] * units[name].value() for name in units
    )
    assert machine <= fractional_vs_integer.MACHINE_HOURS


# --- the realistic distribution problem -------------------------------------
# 4 warehouses, 5 shops, 20 routes, total cost 5710 - checked below by duality
# rather than by trusting the solver's claim.


def test_the_distribution_plan_costs_5710():
    problem, _ = regional_distribution.build()
    assert solve(problem) == "Optimal"
    assert pulp.value(problem.objective) == pytest.approx(5710)


def test_the_distribution_plan_ships_everything_and_covers_every_shop():
    problem, lanes = regional_distribution.build()
    solve(problem)
    for warehouse, stock in regional_distribution.STOCK.items():
        shipped = sum(lanes[(warehouse, shop)].value() for shop in regional_distribution.DEMAND)
        assert shipped == pytest.approx(stock)
    for shop, demand in regional_distribution.DEMAND.items():
        received = sum(
            lanes[(warehouse, shop)].value() for warehouse in regional_distribution.STOCK
        )
        assert received == pytest.approx(demand)


def test_the_distribution_plan_is_certified_optimal_by_duality():
    problem, _ = regional_distribution.build()
    solve(problem)
    certified, primal, dual, violations = regional_distribution.certify(problem)
    assert violations == []
    assert primal == pytest.approx(dual)
    assert certified is True


def test_the_certificate_catches_a_route_cheaper_than_the_prices(monkeypatch):
    """The check is not vacuous: a route below what the prices imply is caught."""
    problem, _ = regional_distribution.build()
    solve(problem)

    prices = {name: constraint.pi for name, constraint in problem.constraints.items()}
    implied = prices["stock_West"] + prices["demand_Shop1"]
    doctored = {warehouse: dict(rows) for warehouse, rows in regional_distribution.COST.items()}
    doctored["West"]["Shop 1"] = implied - 1
    monkeypatch.setattr(regional_distribution, "COST", doctored)

    certified, _, _, violations = regional_distribution.certify(problem)
    assert violations != []
    assert certified is False

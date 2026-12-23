"""Sensitivity analysis: which limit is costing money, and by how much.

A solved model gives one plan. The interesting part for a decision is what
happens around that plan: which limit would you pay to relax, how much is one
more hour of it worth, how far can a price move before the plan changes, and
what would a new product have to earn to be worth making.

The model here is the factory from the README - two products, machine hours and
labour hours - plus a third product Z the factory could add:

    maximise    40X + 30Y + 10Z
    subject to   2X +  Y + 3Z  <=  100     machine hours
                  X + 2Y + 3Z  <=   80     labour hours
                 X, Y, Z       >=    0

Z earns 10 a unit and takes 3 machine hours and 3 labour hours. The optimum does
not make any: X = 40, Y = 20, profit 2200, the same as the README.

The three numbers to read
-------------------------

**Shadow price** (PuLP calls it ``constraint.pi``). What the objective would gain
from one more unit of that limit, if nothing else changed. One more machine hour
is worth 16.6667, one more labour hour 6.6667. It is worth paying up to that much
for an extra hour, and not a penny more.

**Reduced cost** (``variable.dj``). How much the objective would lose per unit if
that variable were forced into the plan. For Z it is -60: making one Z would cost
60 of profit, because the hours it uses are worth 70 in X and Y and it only earns
10. A reduced cost of zero means the variable is already in the plan (or could be
without loss).

**The range the price holds over.** A shadow price is only valid while the same
constraints stay binding. The sweep below adds machine hours 10 at a time and
re-solves: the price of 16.6667 holds up to 160 machine hours, and past that the
labour limit stops binding and an extra machine hour is worth 40 instead, because
it can only make X.

How to read a shadow price
--------------------------

- A binding constraint has a non-zero shadow price; a constraint with slack has
  zero, because more of something you are not using is worth nothing.
- The sign tells you the direction: for a maximisation with ``<=`` limits, a
  positive price means relaxing the limit helps.
- The price is local. It is exact for the next unit, and it stops being exact
  the moment a different constraint starts binding - which is what the range
  tells you.

Run it with:

    python -m examples.sensitivity
"""

from __future__ import annotations

import pulp

from examples.common import number, rows, solve

PROFIT = {"X": 40, "Y": 30, "Z": 10}
MACHINE_PER_UNIT = {"X": 2, "Y": 1, "Z": 3}
LABOUR_PER_UNIT = {"X": 1, "Y": 2, "Z": 3}
MACHINE_HOURS = 100
LABOUR_HOURS = 80


def build(
    machine_hours: float = MACHINE_HOURS,
    labour_hours: float = LABOUR_HOURS,
    products: tuple[str, ...] = ("X", "Y", "Z"),
    profit: dict[str, float] | None = None,
) -> tuple[pulp.LpProblem, dict[str, pulp.LpVariable]]:
    """The model above, with the limits, the products and the prices adjustable."""
    prices = {**PROFIT, **(profit or {})}
    problem = pulp.LpProblem("factory_with_sensitivity", pulp.LpMaximize)
    units = {name: pulp.LpVariable(name, lowBound=0) for name in products}

    problem += pulp.lpSum(prices[name] * units[name] for name in products), "profit"
    problem += (
        pulp.lpSum(MACHINE_PER_UNIT[name] * units[name] for name in products) <= machine_hours,
        "machine_hours",
    )
    problem += (
        pulp.lpSum(LABOUR_PER_UNIT[name] * units[name] for name in products) <= labour_hours,
        "labour_hours",
    )
    return problem, units


def print_prices(problem: pulp.LpProblem, units: dict[str, pulp.LpVariable]) -> None:
    print("Shadow prices (what one more unit of each limit is worth):")
    for row in rows(problem):
        if row.dual is None:
            continue
        state = "binding" if row.binding else "slack, so worth nothing"
        print(f"  {row.name:<14} {number(row.dual):>8} per unit   ({state})")

    print()
    print("Reduced costs (what forcing one unit in would cost):")
    for name, unit in units.items():
        made = number(unit.value())
        price = number(unit.dj) if unit.dj is not None else "n/a"
        print(f"  {name:<3} made {made:>6}   reduced cost {price}")


def sweep_machine_hours() -> list[tuple[int, float, float, float]]:
    """Profit and the machine shadow price for extra machine hours 0..80."""
    results = []
    for extra in range(0, 81, 10):
        problem, units = build(machine_hours=MACHINE_HOURS + extra)
        solve(problem)
        machine = problem.constraints["machine_hours"]
        results.append(
            (
                extra,
                pulp.value(problem.objective),
                machine.pi,
                units["Y"].value(),
            )
        )
    return results


def main() -> None:
    problem, units = build()
    solve(problem)

    print(f"Optimum: X = {number(units['X'].value())}, Y = {number(units['Y'].value())}, "
          f"Z = {number(units['Z'].value())}, profit {number(pulp.value(problem.objective))}")
    print()
    print_prices(problem, units)

    print()
    print("Machine hours, one extra step at a time:")
    print("  extra hours   profit   price of the next hour   Y made")
    for extra, profit, price, y_value in sweep_machine_hours():
        print(f"  {extra:>11}   {number(profit):>6}   {number(price):>23}   {number(y_value):>6}")

    print()
    print("Read it like this: the machine hour is worth 16.6667 while Y is still worth")
    print("making, which holds until Y falls to zero at 160 machine hours. Past that")
    print("the labour limit is the one that binds, X is capped at 80 units by labour,")
    print("and an extra machine hour is worth nothing at all - the price drops to 0,")
    print("not up. A single price quoted without its range would be wrong on one side")
    print("of that point or the other.")

    print()
    print("The same model with the profit on X swept, to see how far the price can")
    print("move before the plan changes:")
    for profit_x in (10, 20, 40, 60, 70):
        problem_x, units_x = build(products=("X", "Y"), profit={"X": profit_x})
        solve(problem_x)
        print(f"  profit on X {profit_x:>3}: X = {number(units_x['X'].value()):>4}, "
              f"Y = {number(units_x['Y'].value()):>4}, "
              f"total {number(pulp.value(problem_x.objective))}")

    print()
    print("Read it like this: at 10 a unit X is not worth making at all and the factory")
    print("makes 40 Y; from 20 to 60 the mix of 40 X and 20 Y stays optimal, and at 60")
    print("the all-X plan ties with it; at 70 X has taken over. The plan is stable in a")
    print("range around the current price, which is the useful thing to know before")
    print("negotiating a price rather than after.")


if __name__ == "__main__":
    main()

"""Transport: moving stock from two warehouses to three shops at least cost.

Two warehouses hold 100 and 150 units. Three shops need 80, 70 and 100 units.
Supply and demand add up to 250 either way, so every unit has a home and nothing
is left over. The cost of sending one unit from each warehouse to each shop is
given in the table below.

The question is not which warehouse is cheapest, but which pairing is cheapest
overall: a warehouse that is cheap for one shop may be the only one that can
serve another.

The model
---------

Decision variables, one for each warehouse-shop pair:

    x11 x12 x13    units from warehouse 1 to shops 1, 2, 3
    x21 x22 x23    units from warehouse 2 to shops 1, 2, 3

Cost per unit:

              shop 1   shop 2   shop 3     supply
    warehouse 1    4        6        8        100
    warehouse 2    6        5        7        150
    demand        80       70      100

Objective, total transport cost to minimise:

    minimise   4 x11 + 6 x12 + 8 x13 + 6 x21 + 5 x22 + 7 x23

Constraints, one per warehouse (it cannot ship more than it holds) and one per
shop (it must receive what it needs):

    x11 + x12 + x13  =  100        warehouse 1 ships everything
    x21 + x22 + x23  =  150        warehouse 2 ships everything
    x11 + x21        =   80        shop 1 receives its demand
    x12 + x22        =   70        shop 2 receives its demand
    x13 + x23        =  100        shop 3 receives its demand
    all x            >=    0

The optimum costs 1390. It is not unique: shipping 20 units from warehouse 1 to
shop 2 and 50 from warehouse 2 to shop 2 costs exactly the same as shipping 20
to shop 3 and 80 from warehouse 2 to shop 3, because 6 + 7 = 5 + 8. That is worth
knowing when reading a solver's answer: it gives one optimal plan, not the only
one, so do not treat a different-looking plan as a worse one without checking
its cost.

Run it with:

    python -m examples.transport
"""

from __future__ import annotations

import pulp

from examples.common import print_report, solve

COST = {
    ("warehouse1", "shop1"): 4,
    ("warehouse1", "shop2"): 6,
    ("warehouse1", "shop3"): 8,
    ("warehouse2", "shop1"): 6,
    ("warehouse2", "shop2"): 5,
    ("warehouse2", "shop3"): 7,
}
SUPPLY = {"warehouse1": 100, "warehouse2": 150}
DEMAND = {"shop1": 80, "shop2": 70, "shop3": 100}


def build() -> tuple[pulp.LpProblem, dict[str, pulp.LpVariable]]:
    """The model above, as a PuLP problem."""
    problem = pulp.LpProblem("transport", pulp.LpMinimize)

    shipped = {
        (source, target): pulp.LpVariable(f"x_{source}_{target}", lowBound=0)
        for source in SUPPLY
        for target in DEMAND
    }

    problem += (
        pulp.lpSum(COST[pair] * shipped[pair] for pair in COST),
        "total_transport_cost",
    )

    for source, supply in SUPPLY.items():
        problem += (
            pulp.lpSum(shipped[(source, target)] for target in DEMAND) == supply,
            f"supply_{source}",
        )
    for target, demand in DEMAND.items():
        problem += (
            pulp.lpSum(shipped[(source, target)] for source in SUPPLY) == demand,
            f"demand_{target}",
        )

    variables = {
        f"w{source[-1]}-s{target[-1]}": shipped[(source, target)]
        for source in SUPPLY
        for target in DEMAND
    }
    return problem, variables


def main() -> None:
    problem, variables = build()
    solve(problem)
    print_report(problem, variables, objective_name="Cost", unit="units")
    print()
    print("Read it like this: with total supply equal to total demand, every supply and")
    print("demand constraint is an equality, so all of them are binding and none of them")
    print("tells you anything interesting. What is worth checking is the plan itself:")
    print("every shop gets exactly what it asked for, and the total cost is 1390.")


if __name__ == "__main__":
    main()

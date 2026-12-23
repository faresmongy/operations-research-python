"""A realistic distribution plan: four warehouses, five shops, twenty lanes.

The toy transport example has two warehouses and three shops. This one is the
size a small distributor actually has: four warehouses with different stock,
five shops with different demand, and a different freight cost on every one of
the twenty routes.

    warehouse   stock      shop    demand
    North         120      Shop 1     110
    East           90      Shop 2      95
    South         150      Shop 3     130
    West          140      Shop 4      85
                           Shop 5      80

    total         500      total       500

Freight cost per unit, in the currency the distributor bills in:

                  Shop 1   Shop 2   Shop 3   Shop 4   Shop 5
    North             12       18       25       30       22
    East              20       10       16       24       19
    South             28       22       11       17       26
    West              35       27       20       13        9

The model
---------

Decision variables, one per route:

    x[i][j]   units sent from warehouse i to shop j     (20 variables)

    minimise   sum over i, j of  cost[i][j] * x[i][j]

    subject to sum over j of x[i][j]  =  stock[i]      for each warehouse  (4)
               sum over i of x[i][j]  =  demand[j]     for each shop       (5)
               x[i][j]               >=  0

Supply equals demand (500 either way), so every warehouse ships everything and
every shop receives exactly what it asked for: all nine constraints are
equalities, and the plan is a table of twenty numbers.

Why this one is worth having
----------------------------

At twenty variables the answer is no longer obvious by eye, and the interesting
part of the output is the shape of the plan: which warehouse serves which shop,
and which of the four warehouses is the expensive one to use.

The script also checks its own answer. It reads the dual price of every supply
and demand constraint and verifies the two conditions of LP duality:

1. **dual feasibility**: for every one of the twenty routes, `u[i] + v[j] <=
   cost[i][j]` - no route is cheaper than the prices imply;
2. **equal objectives**: `sum(stock[i] * u[i]) + sum(demand[j] * v[j])` equals
   the plan's total cost.

When both hold, the plan is optimal, and that is a proof rather than a claim
from the solver: a feasible plan and a feasible set of prices with the same
value cannot be beaten in either direction.

Run it with:

    python -m examples.regional_distribution
"""

from __future__ import annotations

import pulp

from examples.common import number, solve

STOCK = {"North": 120, "East": 90, "South": 150, "West": 140}
DEMAND = {"Shop 1": 110, "Shop 2": 95, "Shop 3": 130, "Shop 4": 85, "Shop 5": 80}

COST = {
    "North": {"Shop 1": 12, "Shop 2": 18, "Shop 3": 25, "Shop 4": 30, "Shop 5": 22},
    "East": {"Shop 1": 20, "Shop 2": 10, "Shop 3": 16, "Shop 4": 24, "Shop 5": 19},
    "South": {"Shop 1": 28, "Shop 2": 22, "Shop 3": 11, "Shop 4": 17, "Shop 5": 26},
    "West": {"Shop 1": 35, "Shop 2": 27, "Shop 3": 20, "Shop 4": 13, "Shop 5": 9},
}

TOLERANCE = 1e-6


def build() -> tuple[pulp.LpProblem, dict[tuple[str, str], pulp.LpVariable]]:
    """The model above, as a PuLP problem."""
    problem = pulp.LpProblem("regional_distribution", pulp.LpMinimize)

    lanes = {
        (warehouse, shop): pulp.LpVariable(f"x_{warehouse}_{shop}".replace(" ", ""), lowBound=0)
        for warehouse in STOCK
        for shop in DEMAND
    }

    problem += (
        pulp.lpSum(COST[warehouse][shop] * lanes[(warehouse, shop)]
                   for warehouse in STOCK for shop in DEMAND),
        "total_freight_cost",
    )

    for warehouse, stock in STOCK.items():
        problem += (
            pulp.lpSum(lanes[(warehouse, shop)] for shop in DEMAND) == stock,
            f"stock_{warehouse}",
        )
    for shop, demand in DEMAND.items():
        problem += (
            pulp.lpSum(lanes[(warehouse, shop)] for warehouse in STOCK) == demand,
            f"demand_{shop}".replace(" ", ""),
        )

    return problem, lanes


def certify(problem: pulp.LpProblem) -> tuple[bool, float, float, list[str]]:
    """Check the answer with LP duality: dual feasibility and equal objectives."""
    prices = {name: constraint.pi for name, constraint in problem.constraints.items()}
    warehouse_price = {name: prices[f"stock_{name}"] for name in STOCK}
    shop_price = {
        shop: prices[f"demand_{shop}".replace(" ", "")] for shop in DEMAND
    }

    violations = []
    for warehouse in STOCK:
        for shop in DEMAND:
            implied = warehouse_price[warehouse] + shop_price[shop]
            if implied > COST[warehouse][shop] + TOLERANCE:
                violations.append(
                    f"{warehouse} -> {shop}: implied {implied:.2f} is above the real cost "
                    f"{COST[warehouse][shop]}"
                )

    dual_value = sum(STOCK[w] * warehouse_price[w] for w in STOCK) + sum(
        DEMAND[s] * shop_price[s] for s in DEMAND
    )
    primal_value = pulp.value(problem.objective)
    matches = abs(dual_value - primal_value) <= TOLERANCE
    return matches and not violations, primal_value, dual_value, violations


def main() -> None:
    problem, lanes = build()
    status = solve(problem)
    if status != "Optimal":
        raise SystemExit(f"Unexpected status: {status}")

    print(f"Total freight cost: {number(pulp.value(problem.objective))}")
    print()
    print("Plan (units per route, only the routes that are used):")
    print(f"  {'':<8}" + "".join(f"{shop:>9}" for shop in DEMAND) + f"{'total':>9}")
    for warehouse in STOCK:
        row = [lanes[(warehouse, shop)].value() for shop in DEMAND]
        print(f"  {warehouse:<8}" + "".join(f"{number(v):>9}" for v in row)
              + f"{number(sum(row)):>9}")
    print(f"  {'total':<8}"
          + "".join(f"{number(sum(lanes[(w, s)].value() for w in STOCK)):>9}" for s in DEMAND)
          + f"{number(sum(STOCK.values())):>9}")

    ok, primal, dual, violations = certify(problem)
    print()
    print("Optimality certificate:")
    print(f"  plan cost (primal)      {number(primal)}")
    print(f"  prices value (dual)     {number(dual)}")
    print(f"  every route satisfies u + v <= cost: {'yes' if not violations else 'no'}")
    for violation in violations:
        print(f"    {violation}")
    print(f"  => {'the plan is optimal, proved by duality' if ok else 'NOT CERTIFIED'}")
    print()
    print("Read it like this: the plan sends every warehouse's stock and covers every")
    print("shop's demand, and the twenty numbers are the answer to 'who serves whom'.")
    print("The dual prices are the marginal cost of one more unit at each warehouse and")
    print("each shop; where u + v equals the route cost the route is used, and where it")
    print("is below, the route is too expensive to use.")


if __name__ == "__main__":
    main()

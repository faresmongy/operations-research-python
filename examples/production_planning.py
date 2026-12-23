"""Production planning over two months, with regular time, overtime and stock.

A workshop makes one product. Demand is 50 units in month 1 and 80 in month 2.
Each month it can make up to 60 units on regular time at 10 per unit, and up to
20 more on overtime at 15 per unit. Anything made in month 1 but not sold can be
kept in stock for 2 per unit per month. Stock at the end of month 2 is not
allowed.

The question is not "how much can we make", it is "where should each unit come
from", because a unit made on regular time in month 1 and held costs 12, which
is cheaper than a unit made on overtime in month 2 at 15.

The model
---------

Decision variables:

    r1, r2   units made on regular time in month 1 and month 2
    o1, o2   units made on overtime in month 1 and month 2
    i1       units held in stock at the end of month 1

Objective, total cost to minimise:

    minimise   10 r1 + 10 r2 + 15 o1 + 15 o2 + 2 i1

Constraints:

    r1 + o1 - i1        =  50      month 1: what is made leaves as sales or stock
    r2 + o2 + i1        =  80      month 2: sales come from production or stock
    r1, r2             <=  60      regular-time capacity
    o1, o2             <=  20      overtime capacity
    all variables      >=   0

The optimum is 1370: make 60 on regular time in month 1, hold 10 of them, then
make 60 on regular time and 10 on overtime in month 2. Nothing is made on
overtime in month 1, because holding a regular-time unit is cheaper than paying
overtime, and making it in month 1 on overtime is no cheaper than month 2 and
costs 2 more to hold.

Run it with:

    python -m examples.production_planning
"""

from __future__ import annotations

import pulp

from examples.common import print_report, solve

DEMAND = {1: 50, 2: 80}
REGULAR_CAPACITY = 60
OVERTIME_CAPACITY = 20
REGULAR_COST = 10
OVERTIME_COST = 15
HOLDING_COST = 2


def build() -> tuple[pulp.LpProblem, dict[str, pulp.LpVariable]]:
    """The model above, as a PuLP problem."""
    problem = pulp.LpProblem("two_month_production_plan", pulp.LpMinimize)

    regular = {
        month: pulp.LpVariable(f"regular_month{month}", lowBound=0)
        for month in DEMAND
    }
    overtime = {
        month: pulp.LpVariable(f"overtime_month{month}", lowBound=0)
        for month in DEMAND
    }
    stock = pulp.LpVariable("stock_end_month1", lowBound=0)

    problem += (
        pulp.lpSum(REGULAR_COST * regular[m] for m in DEMAND)
        + pulp.lpSum(OVERTIME_COST * overtime[m] for m in DEMAND)
        + HOLDING_COST * stock,
        "total_cost",
    )

    problem += regular[1] + overtime[1] - stock == DEMAND[1], "month1_balance"
    problem += regular[2] + overtime[2] + stock == DEMAND[2], "month2_balance"
    for month in DEMAND:
        problem += regular[month] <= REGULAR_CAPACITY, f"regular_capacity_month{month}"
        problem += overtime[month] <= OVERTIME_CAPACITY, f"overtime_capacity_month{month}"

    variables = {
        "r1": regular[1],
        "r2": regular[2],
        "o1": overtime[1],
        "o2": overtime[2],
        "i1": stock,
    }
    return problem, variables


def main() -> None:
    problem, variables = build()
    solve(problem)
    print_report(problem, variables, objective_name="Cost", unit="units")
    print()
    print("Read it like this: both month balances are equalities, so they are always")
    print("'binding' - they are bookkeeping, not limits. The two limits that matter are")
    print("regular capacity in month 1 (tight, which is why stock is used) and overtime")
    print("capacity in month 2 (slack of 10, so there is spare overtime nobody needed).")


if __name__ == "__main__":
    main()

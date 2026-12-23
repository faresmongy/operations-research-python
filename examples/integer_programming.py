"""Integer programming: when the answer has to be a whole number.

A linear program is allowed to answer "build 2.67 machines" or "send 0.5 of a
truck". Sometimes that is fine - 2.67 tonnes of steel is a real amount - and
sometimes it is nonsense, because the thing being counted cannot be split: a
machine, a person, a delivery, a yes-or-no decision.

Integer programming is the same model with that restriction added: some or all
variables must be whole numbers. Two examples below show what changes.

In plain terms
--------------

- **The LP answer is a bound, not a plan.** Relax the whole-number rule and you
  get a problem that is easier and can only get better or equal, never worse. So
  the LP optimum is the best you could hope for, and the integer optimum is the
  best you can actually do. The difference between them is the *gap*.
- **The gap is the price of being realistic.** In the knapsack below it is 20 out
  of 240: about 8% of the value is lost by insisting on whole items.
- **A fractional answer often means "almost"**. "Open 17% of a depot" is the
  model telling you that the fixed cost is nearly worth paying - useful
  information, useless as a plan.
- **Whole numbers make the problem harder to solve.** The LP has an answer you
  can find by walking the corners of the feasible region; the integer version
  has corners in between that are not allowed, so solvers search (CBC uses branch
  and bound). Small models like these solve instantly; real ones with thousands
  of whole-number variables can take a long time.
- **Shadow prices disappear.** The dual price of a constraint is an LP idea: with
  whole numbers, one more hour of capacity may be worth nothing or a lot
  depending on where it lands. If you need a price, solve the LP relaxation and
  treat its duals as guidance, not as exact.

Example 1: a knapsack
---------------------

Three items, each with a weight and a value, and a bag that holds 50 kg. Take an
item or leave it: the variables are 0 or 1.

    item   weight   value
    A          10      60
    B          20     100
    C          30     120

    maximise    60 a + 100 b + 120 c
    subject to  10 a +  20 b +  30 c  <=  50      the bag
                a, b, c               in {0, 1}  take it or leave it

The LP relaxation takes A and B (30 kg, value 160) and then two thirds of C,
which is 240. The integer optimum is B and C: 50 kg, value 220. The gap is 20,
and it comes from that two thirds of an item.

Example 2: opening depots
-------------------------

Two depots can serve a region that needs 90 units. Opening a depot costs a fixed
amount whether or not anything ships from it, and each has a capacity:

    depot   fixed cost   capacity   cost per unit shipped
    A              100         80                       2
    B               60         60                       3

    minimise    100 yA + 60 yB + 2 xA + 3 xB
    subject to  xA            <=  80 yA        capacity only if opened
                xB            <=  60 yB
                xA + xB       >=  90           the region's demand
                yA, yB        in {0, 1}        open or not
                xA, xB        >=  0

Opening both and shipping 80 from A and 10 from B costs 350. The LP relaxation
answers 300, by opening A and "one sixth of B" - a depot that is 17% open. That
is the model saying B's fixed cost is nearly worth paying for the last 10 units,
which is true and is not a plan you can execute.

Run it with:

    python -m examples.integer_programming
"""

from __future__ import annotations

import pulp

from examples.common import number, print_report, solve

KNAPSACK_ITEMS = {"A": (10, 60), "B": (20, 100), "C": (30, 120)}
KNAPSACK_CAPACITY = 50

DEPOTS = {
    "A": {"fixed": 100, "capacity": 80, "unit_cost": 2},
    "B": {"fixed": 60, "capacity": 60, "unit_cost": 3},
}
DEPOT_DEMAND = 90


def build_knapsack(whole: bool) -> tuple[pulp.LpProblem, dict[str, pulp.LpVariable]]:
    """The knapsack, with 0/1 variables when ``whole`` is true."""
    problem = pulp.LpProblem("knapsack", pulp.LpMaximize)
    category = pulp.LpBinary if whole else pulp.LpContinuous

    taken = {
        item: pulp.LpVariable(f"take_{item}", lowBound=0, upBound=1, cat=category)
        for item in KNAPSACK_ITEMS
    }
    problem += pulp.lpSum(value * taken[item] for item, (_, value) in KNAPSACK_ITEMS.items())
    problem += (
        pulp.lpSum(weight * taken[item] for item, (weight, _) in KNAPSACK_ITEMS.items())
        <= KNAPSACK_CAPACITY,
        "capacity",
    )
    return problem, taken


def build_depots(whole: bool) -> tuple[pulp.LpProblem, dict[str, pulp.LpVariable]]:
    """Opening depots, with 0/1 open-or-not variables when ``whole`` is true."""
    problem = pulp.LpProblem("depot_opening", pulp.LpMinimize)
    category = pulp.LpBinary if whole else pulp.LpContinuous

    opened = {
        depot: pulp.LpVariable(f"open_{depot}", lowBound=0, upBound=1, cat=category)
        for depot in DEPOTS
    }
    shipped = {depot: pulp.LpVariable(f"ship_{depot}", lowBound=0) for depot in DEPOTS}

    problem += (
        pulp.lpSum(DEPOTS[depot]["fixed"] * opened[depot] for depot in DEPOTS)
        + pulp.lpSum(DEPOTS[depot]["unit_cost"] * shipped[depot] for depot in DEPOTS),
        "total_cost",
    )
    for depot, data in DEPOTS.items():
        problem += shipped[depot] <= data["capacity"] * opened[depot], f"capacity_{depot}"
    problem += pulp.lpSum(shipped.values()) >= DEPOT_DEMAND, "demand"

    variables = {f"y{name}": opened[name] for name in DEPOTS}
    variables.update({f"x{name}": shipped[name] for name in DEPOTS})
    return problem, variables


def compare(name: str, build, maximise: bool = False) -> None:
    """Solve the relaxation and the whole-number version, and print both."""
    print(f"=== {name} ===")
    relaxation, relaxation_vars = build(whole=False)
    solve(relaxation)
    relaxed = pulp.value(relaxation.objective)

    whole, whole_vars = build(whole=True)
    solve(whole)
    exact = pulp.value(whole.objective)

    print(f"LP relaxation (fractions allowed): {number(relaxed)}")
    for label, variable in relaxation_vars.items():
        print(f"  {label:<6} {number(variable.value())}")
    print(f"Whole numbers required:            {number(exact)}")
    for label, variable in whole_vars.items():
        print(f"  {label:<6} {number(variable.value())}")

    gap = abs(relaxed - exact)
    direction = "lost" if maximise else "added"
    share = 100 * gap / abs(relaxed) if relaxed else 0
    print(f"Gap: {number(gap)} ({share:.1f}% of the LP answer {direction} by rounding)")
    print()


def main() -> None:
    compare("Knapsack: three items, a 50 kg bag", build_knapsack, maximise=True)
    compare("Depots: fixed cost to open, capacity, 90 units of demand", build_depots)

    print("The knapsack answer is 220 with B and C, against 240 for the relaxation.")
    print("The depot answer is 350 with both depots open, against 300 for the")
    print("relaxation, which opens A and one sixth of B. Neither gap can be closed by")
    print("rounding the LP answer: rounding 2/3 of C up breaks the capacity, and")
    print("rounding one sixth of B down leaves 10 units with nowhere to go.")
    print()
    print("=== The depot plan in full ===")
    problem, variables = build_depots(whole=True)
    solve(problem)
    print_report(problem, variables, objective_name="Cost")


if __name__ == "__main__":
    main()

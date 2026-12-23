"""The same problem solved twice: fractions allowed, then whole numbers only.

One model, two answers, side by side. The factory makes two products on one
machine and one crew:

    maximise    5x + 4y
    subject to  6x + 4y  <=  24      machine hours
                 x + 2y  <=   6      labour hours
                x, y     >=   0

With fractions allowed, the answer is x = 3 and y = 1.5, for a profit of 21.
With whole units only, the answer is x = 4 and y = 0, for a profit of 20.

The two answers
---------------

```
                     LP: fractions allowed      IP: whole numbers
x                                    3.0                       4
y                                    1.5                       0
profit                              21.0                      20
machine hours used                  24.0                      24
labour hours used                    6.0                       4
```

Why they differ, in plain terms
-------------------------------

The LP answer makes one and a half units of Y. That is the model doing exactly
what it was asked: it is allowed to split a unit, and half a unit of Y fits in
the machine hours that are left. A factory cannot ship half a unit, so the real
question is what the best whole-unit plan is, and that is a different question
with a different answer.

What makes this example worth keeping is that **rounding the LP answer does not
give the right whole-number answer**:

- rounding Y down to 1 gives x = 3, y = 1: profit 19;
- rounding Y up to 2 gives x = 3, y = 2: 26 machine hours, which is over the
  limit of 24, so that plan is not allowed at all;
- the actual whole-number optimum is x = 4, y = 0: profit 20, which is neither
  of the rounded plans.

So the LP answer is a **bound** - 21 is the most any plan could earn, and no
whole-number plan can reach it - and the integer answer is the best plan that
can actually be run. The gap here is 1 unit of profit, about 5%.

Run it with:

    python -m examples.fractional_vs_integer
"""

from __future__ import annotations

import pulp

from examples.common import number, solve

PROFIT = {"x": 5, "y": 4}
MACHINE = {"x": 6, "y": 4}
LABOUR = {"x": 1, "y": 2}
MACHINE_HOURS = 24
LABOUR_HOURS = 6


def build(whole: bool) -> tuple[pulp.LpProblem, dict[str, pulp.LpVariable]]:
    """The model above; ``whole`` makes the two variables integers."""
    problem = pulp.LpProblem("fractional_or_whole", pulp.LpMaximize)
    category = pulp.LpInteger if whole else pulp.LpContinuous

    units = {name: pulp.LpVariable(name, lowBound=0, cat=category) for name in PROFIT}

    problem += pulp.lpSum(PROFIT[name] * units[name] for name in PROFIT), "profit"
    problem += (
        pulp.lpSum(MACHINE[name] * units[name] for name in PROFIT) <= MACHINE_HOURS,
        "machine_hours",
    )
    problem += (
        pulp.lpSum(LABOUR[name] * units[name] for name in PROFIT) <= LABOUR_HOURS,
        "labour_hours",
    )
    return problem, units


def solve_both() -> dict[str, dict[str, float]]:
    """Solve the model twice and return the two answers."""
    answers = {}
    for label, whole in (("lp", False), ("ip", True)):
        problem, units = build(whole)
        status = solve(problem)
        if status != "Optimal":
            raise RuntimeError(f"{label}: {status}")
        answers[label] = {
            "x": units["x"].value(),
            "y": units["y"].value(),
            "profit": pulp.value(problem.objective),
            "machine": MACHINE["x"] * units["x"].value() + MACHINE["y"] * units["y"].value(),
            "labour": LABOUR["x"] * units["x"].value() + LABOUR["y"] * units["y"].value(),
        }
    return answers


def main() -> None:
    answers = solve_both()
    lp, ip = answers["lp"], answers["ip"]

    print(f"{'':<20}{'LP: fractions allowed':>22}{'IP: whole numbers':>22}")
    for key, label in (
        ("x", "x"),
        ("y", "y"),
        ("profit", "profit"),
        ("machine", "machine hours used"),
        ("labour", "labour hours used"),
    ):
        print(f"{label:<20}{number(lp[key]):>22}{number(ip[key]):>22}")

    gap = lp["profit"] - ip["profit"]
    print()
    print(f"Gap: {number(gap)} of profit ({100 * gap / lp['profit']:.1f}% of the LP answer).")
    print()
    print("The two rounded plans, worked out by hand:")
    print(f"  round y down to 1:  x = 3, y = 1 -> profit {3 * PROFIT['x'] + 1 * PROFIT['y']}, "
          f"machine {3 * MACHINE['x'] + 1 * MACHINE['y']} of {MACHINE_HOURS}")
    print(f"  round y up to 2:    x = 3, y = 2 -> machine {3 * MACHINE['x'] + 2 * MACHINE['y']} "
          f"of {MACHINE_HOURS}, so that plan is not allowed")
    print(f"  the real answer:    x = {number(ip['x'])}, y = {number(ip['y'])} -> "
          f"profit {number(ip['profit'])}, which is neither of them")
    print()
    print("Read it like this: 21 is a bound that no whole-unit plan can reach, and 20 is")
    print("the best plan that can actually be run. Rounding the first one is not a way to")
    print("get the second.")


if __name__ == "__main__":
    main()

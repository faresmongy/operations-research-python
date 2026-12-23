"""An unbounded problem: the objective can improve for ever.

A model with no limit in the direction that improves the objective:

    maximise    3x + 2y
    subject to  x - y  <=  4      the only real constraint
                x, y   >=  0

The model
---------

Increasing both x and y together keeps ``x - y = 0``, which satisfies the
constraint, and adds 5 to the objective for every unit of t in
``x = t, y = t``. Nothing stops t growing, so there is no best answer: the
objective goes to infinity.

How it presents
---------------

PuLP reports the status as ``Unbounded``, and the variable values are not a
plan: CBC leaves them at whatever the last feasible point was, often 0, which
looks like a solution and is not one. Read the status, never the numbers.

An unbounded model is almost always a modelling mistake, and the usual causes
are:

- a missing upper bound: something that is physically limited was written as
  unbounded (a machine cannot run for ever, a warehouse holds a finite amount);
- a sign the wrong way round: a ``<=`` where the model needed ``>=``, which
  turns a limit into an invitation;
- a constraint that only relates variables to each other, like this one, with
  nothing tying them to a real limit.

A solver cannot prove unboundedness on a model with a fixed upper bound, so the
first check is whether every variable that should be limited actually is.

Run it with:

    python -m examples.unbounded
"""

from __future__ import annotations

import pulp

from examples.common import solve

SLACK = 4


def build() -> tuple[pulp.LpProblem, dict[str, pulp.LpVariable]]:
    problem = pulp.LpProblem("unbounded", pulp.LpMaximize)
    x = pulp.LpVariable("x", lowBound=0)
    y = pulp.LpVariable("y", lowBound=0)

    problem += 3 * x + 2 * y, "profit"
    problem += x - y <= SLACK, "difference_limit"
    return problem, {"x": x, "y": y}


def main() -> None:
    problem, variables = build()
    status = solve(problem)

    print(f"Status: {status}")
    print(f"x = {variables['x'].value()}, y = {variables['y'].value()}")
    print(f"Objective = {pulp.value(problem.objective)}")
    print()
    print("Read it like this: 'Unbounded' means there is no best answer. The numbers")
    print("beside it are not a plan - they are where the solver stopped looking.")
    print()

    print("Why: x - y <= 4 only ties the two variables to each other. With x = t and")
    print("y = t the constraint is 0 <= 4 for every t, and the objective is 5t, which")
    print("grows without limit. Here is that ray, evaluated by hand:")
    for t in (0, 10, 100, 1000):
        print(f"  t = {t:<5} x = y = {t:<5} constraint {t - t} <= {SLACK}   objective {5 * t}")
    print()
    print("The fix is a real limit: an upper bound on x, on y, or on their sum.")


if __name__ == "__main__":
    main()

"""An infeasible problem: the constraints contradict each other.

A small, deliberately broken model. It asks for at least 10 units of work from
two machines, but the machines cannot do 10 units between them:

    minimise    2x + y
    subject to  x + y  >=  10      at least 10 units of work
                x      <=   3      machine x can do at most 3
                y      <=   4      machine y can do at most 4
                x, y   >=   0

The model
---------

Nothing here is subtle: 3 + 4 = 7, and 7 is less than 10, so there is no pair of
values that satisfies all three constraints. The solver says so.

How it presents
---------------

PuLP reports the status as ``Infeasible``, and that status is the answer. The
variable values beside it are not: they are whatever the solver's last pass left
behind, or ``None`` for a variable it never touched. On this model CBC leaves
``x = 6``, which breaks machine x's own limit of 3, so the numbers look like a
plan and are not one. A script that prints ``variable.value()`` without checking
the status prints those leftovers as if they were an answer.

An infeasible answer is not a solver failure. It means the model as written
cannot be satisfied, and the fix is in the model: a bound that is too tight, a
demand that is too high, or a sign the wrong way round.

How to find the contradiction
-----------------------------

The script below works out the arithmetic: the upper bounds allow at most
3 + 4 = 7 units, the demand is 10, and the shortfall is 3. On a model with
hundreds of constraints you cannot do that by eye, and the usual next step is to
relax constraints one at a time (or solve a version with a small violation
allowed on every constraint) until it becomes feasible.

Run it with:

    python -m examples.infeasible
"""

from __future__ import annotations

import pulp

from examples.common import number, solve

MINIMUM_WORK = 10
MACHINE_LIMITS = {"x": 3, "y": 4}


def build() -> tuple[pulp.LpProblem, dict[str, pulp.LpVariable]]:
    problem = pulp.LpProblem("infeasible", pulp.LpMinimize)
    x = pulp.LpVariable("x", lowBound=0)
    y = pulp.LpVariable("y", lowBound=0)

    problem += 2 * x + y, "cost"
    problem += x + y >= MINIMUM_WORK, "work_required"
    problem += x <= MACHINE_LIMITS["x"], "machine_x_limit"
    problem += y <= MACHINE_LIMITS["y"], "machine_y_limit"
    return problem, {"x": x, "y": y}


def main() -> None:
    problem, variables = build()
    status = solve(problem)

    print(f"Status: {status}")
    print(f"x = {variables['x'].value()}, y = {variables['y'].value()}")
    print(f"Objective = {pulp.value(problem.objective)}")
    print()
    print("Read it like this: the status is the answer, and the numbers are not. They")
    print("are what the solver's last pass left behind, and they break the model:")
    for name, limit in MACHINE_LIMITS.items():
        value = variables[name].value()
        if value is None:
            print(f"  {name} was never assigned a value (None)")
        elif value > limit + 1e-9:
            print(f"  {name} = {number(value)} breaks its own limit of {limit}")
        else:
            print(f"  {name} = {number(value)} happens to fit its limit of {limit}, by luck")
    print()

    capacity = sum(MACHINE_LIMITS.values())
    print(f"Where the contradiction is: the two limits allow at most {capacity} units")
    print(f"between them, and the model asks for at least {MINIMUM_WORK}.")
    print(f"That leaves a shortfall of {MINIMUM_WORK - capacity} units, so either the")
    print("demand has to come down, or one of the machine limits has to go up by at")
    print("least that much.")


if __name__ == "__main__":
    main()

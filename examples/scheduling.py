"""Scheduling: the smallest staff that covers a day, when shifts overlap.

A help desk has to be staffed all day. Each eight-hour shift covers two of the
four six-hour periods, and the shifts go round the clock, so a person on the
night shift also covers the morning. How many people does each shift need so
that every period has enough people on it?

Required people per period:

    period 1  00:00-06:00   4
    period 2  06:00-12:00   8
    period 3  12:00-18:00  10
    period 4  18:00-24:00   6

Shifts, each covering two consecutive periods:

    A covers 1 and 2
    B covers 2 and 3
    C covers 3 and 4
    D covers 4 and 1

The model
---------

Decision variables:

    a, b, c, d    people assigned to shift A, B, C, D

Objective, total people to minimise:

    minimise   a + b + c + d

Constraints, one per period, "at least" because more people than needed is
allowed but fewer is not:

    a + d      >=   4      period 1 is covered by A and D
    a + b      >=   8      period 2 is covered by A and B
    b + c      >=  10      period 3 is covered by B and C
    c + d      >=   6      period 4 is covered by C and D
    a, b, c, d >=   0

The optimum is 14 people. You can see why 14 is the floor without a solver: add
the four constraints and every shift appears exactly twice, so
2(a+b+c+d) >= 4+8+10+6 = 28, which means a+b+c+d >= 14. Several plans reach 14 -
4 on A, 4 on B and 6 on C with nobody on D, or nobody on A, 8 on B, 2 on C and
4 on D - so the solver may return either one. Because all of them use whole
numbers, 14 is also the answer when people have to be whole, which they do.

This model is a linear program, so it would happily return 3.5 people on a
shift. Here it does not, and the sum argument above shows why: the bound is
reached exactly. When a fractional answer does come out, the integer version of
the same model is what you want.

Run it with:

    python -m examples.scheduling
"""

from __future__ import annotations

import pulp

from examples.common import print_report, solve

REQUIRED = {"period1": 4, "period2": 8, "period3": 10, "period4": 6}

#: Which periods each shift covers.
SHIFTS = {
    "A": ("period1", "period2"),
    "B": ("period2", "period3"),
    "C": ("period3", "period4"),
    "D": ("period4", "period1"),
}


def build() -> tuple[pulp.LpProblem, dict[str, pulp.LpVariable]]:
    """The model above, as a PuLP problem."""
    problem = pulp.LpProblem("shift_scheduling", pulp.LpMinimize)

    staff = {shift: pulp.LpVariable(f"shift_{shift}", lowBound=0) for shift in SHIFTS}

    problem += pulp.lpSum(staff.values()), "total_people"

    for period, needed in REQUIRED.items():
        covering = [staff[shift] for shift, periods in SHIFTS.items() if period in periods]
        problem += pulp.lpSum(covering) >= needed, f"cover_{period}"

    return problem, staff


def main() -> None:
    problem, staff = build()
    solve(problem)
    print_report(problem, staff, objective_name="People", unit="people")
    print()
    print("Read it like this: all four period constraints are binding, which is what")
    print("the hand proof says has to happen at the optimum - every one of them is")
    print("exactly at its requirement, and the total is 14. If a constraint had slack,")
    print("the plan would be paying for people nobody needs in that period.")


if __name__ == "__main__":
    main()

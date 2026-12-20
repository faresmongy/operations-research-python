"""A small linear programming problem, solved with PuLP.

A factory makes two products. Product X earns 40 per unit, product Y earns 30.
Each unit of X needs 2 hours on the machine and 1 hour of labour.
Each unit of Y needs 1 hour on the machine and 2 hours of labour.
The factory has 100 machine hours and 80 labour hours.

    maximise    40X + 30Y
    subject to  2X +  Y <= 100
                 X + 2Y <= 80
                 X, Y   >= 0

Run it as continuous LP (the default) or as an integer program:

    python solve.py
    python solve.py --integer
"""

import argparse

import pulp

PROFIT_X = 40
PROFIT_Y = 30
MACHINE_HOURS = 100
LABOUR_HOURS = 80


def build(integer):
    """Return (problem, X, Y) for the model above."""
    category = pulp.LpInteger if integer else pulp.LpContinuous
    problem = pulp.LpProblem("factory_product_mix", pulp.LpMaximize)

    x = pulp.LpVariable("X", lowBound=0, cat=category)
    y = pulp.LpVariable("Y", lowBound=0, cat=category)

    problem += PROFIT_X * x + PROFIT_Y * y, "total_profit"
    problem += 2 * x + y <= MACHINE_HOURS, "machine_hours"
    problem += x + 2 * y <= LABOUR_HOURS, "labour_hours"
    return problem, x, y


def number(value):
    """Print 40.0 as 40, but keep 40.5 as 40.5."""
    return int(value) if float(value).is_integer() else round(float(value), 4)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--integer", action="store_true",
                        help="solve with integer variables instead of continuous ones")
    args = parser.parse_args()

    problem, x, y = build(args.integer)
    problem.solve(pulp.PULP_CBC_CMD(msg=False))

    print("Model:", "integer" if args.integer else "continuous", "linear program")
    print("Status:", pulp.LpStatus[problem.status])
    print()
    print(f"X = {number(x.value())} units")
    print(f"Y = {number(y.value())} units")
    print(f"Profit = {number(pulp.value(problem.objective))}")
    print()
    print("Constraint usage:")
    for name, constraint in problem.constraints.items():
        used = sum(coef * var.value() for var, coef in constraint.items())
        limit = -constraint.constant
        slack = limit - used
        state = "binding" if abs(slack) < 1e-9 else f"{number(slack)} left"
        print(f"  {name}: {number(used)} of {number(limit)} ({state})")


if __name__ == "__main__":
    main()

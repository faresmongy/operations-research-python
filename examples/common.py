"""Small helpers shared by the examples: solve quietly, print readable numbers.

`pulp` names a variable's value `var.value()` and a constraint's dual price
`constraint.pi`, and prints 40.0 where a person expects 40. The helpers here
keep the examples short and their output consistent:

    status = solve(problem)
    print_report(problem, {"X": x, "Y": y})
"""

from __future__ import annotations

from dataclasses import dataclass

import pulp

#: CBC reports anything below this as zero; used for "is this constraint tight".
TOLERANCE = 1e-7

SENSE = {
    pulp.LpConstraintLE: "<=",
    pulp.LpConstraintGE: ">=",
    pulp.LpConstraintEQ: "==",
}


def solve(problem: pulp.LpProblem) -> str:
    """Solve with CBC and return the status name: 'Optimal', 'Infeasible', ..."""
    problem.solve(pulp.PULP_CBC_CMD(msg=False))
    return pulp.LpStatus[problem.status]


def number(value: float) -> int | float:
    """40.0 as 40, but 40.5 stays 40.5."""
    value = float(value)
    return int(value) if value.is_integer() else round(value, 4)


def objective_value(problem: pulp.LpProblem) -> int | float:
    """The objective at the solution."""
    return number(pulp.value(problem.objective))


@dataclass(frozen=True)
class Row:
    """One constraint at the solution."""

    name: str
    sense: str
    used: float
    limit: float
    slack: float
    dual: float | None
    #: The constraint as PuLP writes it, for the ones where "used of limit" would lie.
    expression: str = ""
    #: False when the left side mixes signs (a fixed charge, for example), which
    #: makes "how much of the limit is used" a misleading way to print it.
    simple: bool = True

    @property
    def binding(self) -> bool:
        return abs(self.slack) <= TOLERANCE

    @property
    def state(self) -> str:
        if self.binding:
            return "binding"
        if self.slack > 0:
            return f"{number(self.slack)} to spare"
        return f"{number(-self.slack)} over"


def rows(problem: pulp.LpProblem) -> list[Row]:
    """Every constraint at the solution: usage, slack, and its dual price."""
    result = []
    for name, constraint in problem.constraints.items():
        coefficients = [coefficient for _, coefficient in constraint.items()]
        used = sum(coefficient * variable.value() for variable, coefficient in constraint.items())
        limit = -constraint.constant
        dual = getattr(constraint, "pi", None)
        result.append(
            Row(
                name=name,
                sense=SENSE.get(constraint.sense, "?"),
                used=used,
                limit=limit,
                slack=limit - used,
                dual=None if dual is None else round(float(dual), 4),
                expression=str(constraint),
                simple=all(coefficient >= 0 for coefficient in coefficients),
            )
        )
    return result


def print_report(
    problem: pulp.LpProblem,
    variables: dict[str, pulp.LpVariable] | None = None,
    objective_name: str = "Objective",
    unit: str = "",
    show_duals: bool = False,
) -> None:
    """Print the status, the variables, the objective and the constraints."""
    status = pulp.LpStatus[problem.status]
    print(f"Status: {status}")

    if status == "Optimal":
        if variables:
            for label, variable in variables.items():
                suffix = f" {unit}" if unit else ""
                print(f"  {label:<10} {number(variable.value())}{suffix}")
        print(f"  {objective_name:<10} {objective_value(problem)}")
        print()
        print("Constraints at this solution:")
        for row in rows(problem):
            dual = ""
            if show_duals and row.dual is not None:
                dual = f", dual {number(row.dual)}"
            if row.simple:
                print(
                    f"  {row.name:<24} {number(row.used):>7} {row.sense} {number(row.limit):<7}"
                    f" ({row.state}{dual})"
                )
            else:
                print(f"  {row.name:<24} {row.expression:<40} ({row.state}{dual})")
    else:
        print("No feasible solution was found, so there are no variable values to print.")

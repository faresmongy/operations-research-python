# PuLP, and how to install the solver

Every example in this repository uses [PuLP](https://github.com/coin-or/pulp) to
write the model and CBC to solve it. They are two different jobs, and knowing
which does which explains most of the surprises.

- **PuLP is a modelling layer.** You describe variables, an objective and
  constraints in Python. PuLP writes them out in a solver's file format, runs the
  solver, and reads the answer back. It does no optimisation itself.
- **CBC is the solver.** It is the COIN-OR Branch and Cut solver, written in C++,
  and it is the part that actually searches for the best plan.

## Install

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` pins `pulp==3.3.2`. That version ships a CBC binary inside
the wheel, so `pip install pulp` is enough and no separate solver install is
needed. Check it works:

```bash
python -c "import pulp; print(pulp.VERSION)"
python solve.py
```

The second command should print `Status: Optimal`, `X = 40`, `Y = 20`,
`Profit = 2200`.

### The one thing that will change

PuLP 3.3 deprecates `pulp.PULP_CBC_CMD`, the wrapper that carries its own CBC
binary, and PuLP 4.0 removes it. The replacement is `pulp.COIN_CMD` with CBC
installed separately:

```bash
pip install "pulp[cbc]"
```

```python
problem.solve(pulp.COIN_CMD(msg=False))
```

The examples still use `PULP_CBC_CMD` because it keeps the repository to one
`pip install`, and they pin PuLP so that a future 4.0 cannot break them without
a deliberate version bump. The deprecation warning you see on every run comes
from that choice.

## How the code uses PuLP

| what | where | in this repository |
| --- | --- | --- |
| `pulp.LpProblem(name, sense)` | every example's `build()` | `LpMaximize` or `LpMinimize` |
| `pulp.LpVariable(name, lowBound=0, cat=...)` | every example | `LpContinuous` by default, `LpInteger` or `LpBinary` for whole numbers |
| `problem += expression, "name"` | every example | the name is what the output prints, so name them |
| `pulp.lpSum(...)` | every example | sums over warehouses, shops, periods |
| `problem.solve(pulp.PULP_CBC_CMD(msg=False))` | `examples/common.py` | `msg=False` keeps the solver's log out of the output |
| `pulp.LpStatus[problem.status]` | `examples/common.py` | `Optimal`, `Infeasible`, `Unbounded`, ... |
| `variable.value()` | every example | the value at the solution, `None` before a solve |
| `variable.dj` | `examples/sensitivity.py` | reduced cost: what forcing one unit in would cost |
| `constraint.pi` | `examples/sensitivity.py`, `examples/regional_distribution.py` | shadow price of that constraint |
| `problem.constraints` | `examples/common.py` | iterate to print usage, slack and duals |

## Gotchas worth knowing

- **`value()` before `solve()` is `None`**, and after an `Infeasible` or
  `Unbounded` solve it is a leftover, not an answer. Read the status first.
- **`+=` adds a constraint when the right side is an expression with a
  comparison**, and sets the objective when it is not. `problem += 2*x + y` is
  the objective; `problem += 2*x + y <= 10, "name"` is a constraint.
- **Always name constraints.** Unnamed ones become `_C1`, `_C2`, and the output
  stops explaining itself.
- **`pi` and `dj` are linear-programming ideas.** They are meaningful for an LP;
  with whole-number variables, treat them as guidance from the relaxation.
- **Floats.** 40.000000001 is 40. `examples/common.py` rounds for display and
  compares with a tolerance of `1e-7`.
- **Integers need `cat`.** `lowBound=0` alone still allows 2.5 units; whole
  numbers need `cat=pulp.LpInteger`, and yes-or-no decisions `cat=pulp.LpBinary`.

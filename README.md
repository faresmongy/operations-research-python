# Operations research in Python: a worked linear program

A factory makes two products. Product X earns **40** per unit, product Y earns **30**. Each unit of X takes 2 hours on the machine and 1 hour of labour; each unit of Y takes 1 hour on the machine and 2 hours of labour. There are **100 machine hours** and **80 labour hours** available.

How many of each should the factory make?

This repository solves exactly that with [PuLP](https://github.com/coin-or/pulp), shows the model as mathematics and as code, and prints the answer.

## The model

Decision variables:

- `X` = units of product X to produce
- `Y` = units of product Y to produce

Objective, the profit to maximise:

```
maximise   40X + 30Y
```

Constraints:

```
2X +  Y  <=  100     machine hours
 X + 2Y  <=   80     labour hours
 X, Y    >=    0     no negative production
```

## The model in plain words

Read it as a sentence before reading it as algebra:

- **The objective, `maximise 40X + 30Y`**, is the money. Every unit of X sold adds
  40, every unit of Y adds 30, and the factory wants the largest total.
- **The first constraint, `2X + Y <= 100`**, is the machine: making one X ties
  the machine up for two hours, one Y for one hour, and there are 100 hours in
  the week. The `<=` says the machine can be left idle, but it cannot run longer
  than it has.
- **The second constraint, `X + 2Y <= 80`**, is the crew: one hour of labour per
  X, two per Y, 80 hours available. Same reading: idle time is allowed, overtime
  is not.
- **`X, Y >= 0`** says the factory cannot un-make a product. A negative value
  would be a plan to sell something it did not produce.

Everything else in the output follows from those four lines: both limits are
used to the minute at the optimum (that is what "binding" means), so the answer
sits where the two lines cross, and the shadow prices say what one more hour of
either would be worth.

## The answer

`X = 40`, `Y = 20`, profit `2200`.

Both constraints are tight at that point: 40 units of X and 20 of Y use exactly 100 machine hours (2·40 + 20) and exactly 80 labour hours (40 + 2·20). So the factory has no idle capacity and no obvious way to make one more unit of either product, which is what "binding constraint" means.

You can check the arithmetic by hand: solve the two constraint equations as a system, `2X + Y = 100` and `X + 2Y = 80`, and you get `X = 40`, `Y = 20`.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python solve.py
```

The output, as printed by the script:

```
Model: continuous linear program
Status: Optimal

X = 40 units
Y = 20 units
Profit = 2200

Constraint usage:
  machine_hours: 100 of 100 (binding)
  labour_hours: 80 of 80 (binding)
```

## The same problem with integer variables

Real products are usually whole units, so the same model can be solved as an integer program. One flag changes the variable type from continuous to integer:

```bash
python solve.py --integer
```

```
Model: integer linear program
Status: Optimal

X = 40 units
Y = 20 units
Profit = 2200

Constraint usage:
  machine_hours: 100 of 100 (binding)
  labour_hours: 80 of 80 (binding)
```

The answer is the same here, and that is not a coincidence: the continuous optimum already landed on whole numbers. When it does not, the integer optimum is the best whole-unit plan and can be slightly worse than the fractional one, because it cannot sit on the vertex between the constraints. That is the whole reason integer and mixed-integer programming exist as a separate tool from linear programming: the fractional answer is a bound, and the integer answer is the one a factory can actually run.

## Documentation

| document | what it answers |
| --- | --- |
| [`docs/formulations.md`](docs/formulations.md) | every model in the repository written out as mathematics, in one place |
| [`docs/reading-results.md`](docs/reading-results.md) | how to read the solver's output: status, values, slack, shadow prices and their range, reduced costs, and why a fractional answer is a question |
| [`docs/pulp.md`](docs/pulp.md) | what PuLP does and what the solver does, how to install it, how the code uses the API, and the gotchas |

## More examples

Each example is a module in `examples/`, with the model written out in maths in
its docstring and the same model in code below it. Run one with
`python -m examples.<name>`.

| example | the question | the answer |
| --- | --- | --- |
| `production_planning` | two months of demand, regular time at 10 a unit, overtime at 15, stock at 2 a unit a month: what is the cheapest plan? | 1370: 60 units on regular time in month 1, 10 of them held, then 60 regular and 10 overtime in month 2 |
| `transport` | two warehouses and three shops, different cost per route: which pairing is cheapest overall? | 1390, and the plan is not unique - two different pairings cost the same |
| `scheduling` | four six-hour periods, four overlapping eight-hour shifts, different staff needed per period: what is the smallest team? | 14 people, which a one-line hand proof shows is the floor |
| `integer_programming` | a knapsack, and opening depots with a fixed cost: what changes when the answer has to be whole? | knapsack 220 against 240 relaxed; depots 350 against 300 relaxed |
| `infeasible` | a model that asks for 10 units of work from machines that can do 7 | status `Infeasible`, with leftover values that break the model |
| `unbounded` | a model with no limit in the direction that improves the objective | status `Unbounded`, with values that are not a plan |
| `sensitivity` | the factory model plus a third product: which limit costs money, how much, and over what range? | machine hour worth 16.6667 up to 160 hours, then 0; product Z has a reduced cost of -60 |
| `feasible_region` | the same factory model drawn: where can the plan be, and why is the answer a corner? | the shaded region, its four corners, and the optimum at (40, 20) |
| `fractional_vs_integer` | one small model solved twice, fractions allowed and whole units only | 21 with x = 3, y = 1.5 against 20 with x = 4, y = 0, and neither rounded plan is the answer |
| `regional_distribution` | a realistic plan: four warehouses, five shops, twenty freight lanes | 5710, with the optimality proved by duality rather than claimed by the solver |

![The feasible region of the product-mix model, with the profit line touching the optimum at (40, 20)](docs/feasible_region.png)

`sensitivity` is the one to read after the factory example. It prints the shadow
price of each limit, the reduced cost of a product the plan does not make, and a
sweep that shows the price holding over a range and then dropping to zero when a
different constraint starts to bind.

`infeasible` and `unbounded` are the two ways a model has no answer, and they
are worth reading for the output alone: both print a status and a set of numbers
that look like a solution, and the modules explain why the numbers are not one.

`integer_programming` is the one to read if you have ever seen a solver answer
"2.67 machines". It puts the same model side by side with its LP relaxation and
prints the gap, and it explains in plain terms why the LP answer is a bound
rather than a plan, why whole numbers make the problem harder, and why shadow
prices stop meaning anything.

`production_planning` is the one to read first if the factory example already
makes sense: it adds time and stock, so a unit made early can be cheaper than a
unit made late, and the solver has to weigh that against holding cost.

## Run anything in this repo

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

`requirements-dev.txt` pulls in `requirements.txt` plus pytest, ruff and
matplotlib (the last one only for the plot).

| to run | command |
| --- | --- |
| the README example | `python solve.py` |
| the same as whole numbers | `python solve.py --integer` |
| any example | `python -m examples.<name>`, e.g. `python -m examples.transport` |
| the plot | `python -m examples.feasible_region` (writes `docs/feasible_region.png`) |
| the tests | `python -m pytest -q` |
| the linter | `ruff check .` |

Every module has a `main()`, so `python -m examples.transport` and
`python examples/transport.py` both work. Installing PuLP and its solver is
covered in [`docs/pulp.md`](docs/pulp.md).

## Technical decisions

- **PuLP with the CBC solver.** Free, installs with `pip`, and prints a solution a person can read back against the maths.
- **Every example has an optimum worked out by hand in the test.** The solver is checked against arithmetic rather than against a previous run of itself.
- **Models are written as named variables and constraints**, so the printed output can be matched line by line to the formulation in the docs.
- **Infeasible and unbounded examples are included on purpose**, because those two statuses are what surprise people first.
- **The plot is optional.** The test that draws the feasible region skips when matplotlib is absent, so the suite runs with only the runtime requirements installed.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

The tests check every example against an optimum worked out by hand, so they are checking the solver against arithmetic rather than against itself:

| file | what it checks |
| --- | --- |
| `tests/test_solve.py` | the README model, continuous and integer: X = 40, Y = 20, profit 2200, both constraints fully used |
| `tests/test_examples.py` | production planning 1370, transport 1390, scheduling 14, the knapsack 240 relaxed against 220 whole, the depots 300 against 350, `Infeasible` and `Unbounded` statuses, the shadow prices 16.6667 and 6.6667, the reduced cost of -60, and the four corners of the feasible region |

The numbers in the tests are derived in the module docstrings and in comments beside the assertions, not read back from a previous solver run. The plot test is skipped if matplotlib is not installed.

## What is in the repository

```
solve.py            the model and the solver call, with a --integer flag
examples/           more worked problems, one module each
requirements.txt    PuLP, pinned
```

`solve.py` is deliberately short. `build()` returns the problem, and the model is written the way it reads in maths, one line per constraint, with a name on each so the output can say which constraint is binding.

## Why this exists

A short post comparing operations research with AI used this example: the model does not learn anything from data, it states the objective and the limits, and the solver returns the best plan. That is the difference worth knowing. Machine learning estimates from examples; operations research optimises a stated problem exactly, and tells you which limit is costing you money.

---

## ملخص بالعربية

هذا المستودع يحل مسألة برمجة خطية بسيطة بلغة بايثون ومكتبة PuLP: مصنع ينتج منتجين، ربح الوحدة من الأول 40 ومن الثاني 30، ويحتاج الأول ساعتين على الماكينة وساعة عمل، والثاني ساعة على الماكينة وساعتين عمل، والمتاح 100 ساعة ماكينة و80 ساعة عمل.

الحل الأمثل هو **40 وحدة من المنتج الأول و20 من الثاني، بربح 2200**، وكلا القيدين مستنفد بالكامل عند هذه النقطة. ويمكن تشغيل نفس النموذج بمتغيرات صحيحة (وحدات كاملة) بإضافة `--integer`، والنتيجة نفسها هنا لأن الحل الأمثل جاء بأرقام صحيحة أصلًا.

الفكرة من المثال: بحوث العمليات لا تتعلم من البيانات، بل تُعلن الهدف والقيود ويحسب الحل الأمثل بدقة، ويخبرك أي قيد هو الذي يحدّ من أرباحك.

## Licence

MIT; see [LICENSE](LICENSE).

## Contact

Fares Mongy · [fmongy9@gmail.com](mailto:fmongy9@gmail.com) · [LinkedIn](https://www.linkedin.com/in/fares-mongy-1ba705391)

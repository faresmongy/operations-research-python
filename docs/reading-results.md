# How to read what the solver prints

A solver prints numbers, and the numbers are not the answer on their own. This
page is the guide to the output: what each line means, which ones to trust, and
which ones to check.

The examples print through `examples/common.py`, so they all look the same:

```
Status: Optimal
  X          40 units
  Y          20 units
  Profit     2200

Constraints at this solution:
  machine_hours          100 <= 100     (binding)
  labour_hours            80 <= 80      (binding)
```

## 1. Read the status first

| status | what it means | what to do |
| --- | --- | --- |
| `Optimal` | a best answer was found and proved best | read the values |
| `Infeasible` | no set of values satisfies every constraint | the model is wrong: a limit is too tight or a sign is flipped |
| `Unbounded` | the objective can improve for ever | a limit is missing, or a `<=` should be `>=` |
| `Not Solved` | the solver was not run | call `solve()` |
| `Undefined` | the solver ran but returned nothing usable | check the solver call |

Only `Optimal` makes the numbers an answer. On `Infeasible` and `Unbounded` the
variable values are leftovers from the solver's last pass, or `None`:
`examples/infeasible.py` prints `x = 6` for a machine whose own limit is 3.

## 2. Read the variable values as a plan, not as truth

`Optimal` means no other plan is better, not that this plan is the only one. The
transport example has several plans that all cost 1390, and the scheduling
example has several plans that all use 14 people. A different-looking answer
from a different solver is not a worse answer; compare the objective.

## 3. Read the objective against something

2200 means nothing on its own. It means something against the relaxation bound
(240 vs 220 for the knapsack), against last month's plan, or against the cost of
doing nothing. The examples print the objective next to the plan so the two can
be read together.

## 4. Read the constraints: which ones bind

For each constraint the report shows how much of the limit is used, and whether
it binds:

- **binding** - the plan uses the limit exactly. Something in the plan is being
  held back by it.
- **N to spare** - the limit has room. Relaxing it further changes nothing, and
  its shadow price is zero.

A constraint whose left side mixes signs, such as `ship_A - 80 open_A <= 0`, is
printed as the expression PuLP wrote, because "how much of the limit is used"
would be misleading for it.

## 5. Read the shadow price with its range

The shadow price (`constraint.pi`) is what the objective would gain from one
more unit of that limit, if nothing else changed:

- it is zero for a constraint with slack;
- it is exact for the next unit only;
- it stops applying as soon as a different constraint starts to bind.

`examples/sensitivity.py` shows the trap: one more machine hour is worth 16.6667
until 160 machine hours, and then 0, because labour becomes the limit and X
cannot grow past 80 units. A price quoted without its range can be wrong on one
side of that point.

## 6. Read the reduced cost before adding a product

A variable at zero with a negative reduced cost (`variable.dj`) is losing money
at the current prices. Product Z earns 10 a unit and has a reduced cost of -60:
making one would cost 60 of profit, because the hours it uses are worth 70 in X
and Y. That number is the answer to "how much would Z have to earn to be worth
making": 70.

## 7. A fractional answer is a question, not a result

"2.67 machines" or "one sixth of a depot" is the model telling you that the
whole-number answer is close, not a plan. See `examples/integer_programming.py`
for what the whole-number version costs (knapsack 240 to 220, depots 300 to 350)
and why the gap cannot be closed by rounding.

## 8. Check one number by hand

Every example has at least one number that can be checked without a solver: the
transport cost of a specific plan, the `2(a+b+c+d) >= 28` bound in scheduling,
the `3 + 4 < 10` contradiction in the infeasible model, the ray `x = y = t` in
the unbounded one. If one hand-check disagrees with the solver, the model in the
code is not the model you think you wrote, and that is worth finding before the
plan is used.

## A note on PuLP's warnings

With the pinned PuLP 3.3.2, `pulp.PULP_CBC_CMD` prints a deprecation warning:
PuLP 4.0 will remove it in favour of `COIN_CMD` with CBC installed separately
(`pip install "pulp[cbc]"`). The examples still use `PULP_CBC_CMD` because it
carries its own CBC binary, which keeps `pip install -r requirements.txt` enough
to run everything. Moving to `COIN_CMD` is a one-line change per solver call
when PuLP 4.0 arrives, plus the extra install.

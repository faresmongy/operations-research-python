# Every model in this repository, written out

Each example module carries its own model in its docstring. This page collects
them in one place, so the maths can be read without the code.

## The factory (the README example, `solve.py`)

```
maximise    40X + 30Y
subject to   2X +  Y  <=  100     machine hours
              X + 2Y  <=   80     labour hours
             X, Y     >=    0
```

Optimum `X = 40`, `Y = 20`, profit `2200`. Both constraints are tight, which is
why both shadow prices are non-zero.

## Two months of production (`examples/production_planning.py`)

```
minimise    10 r1 + 10 r2 + 15 o1 + 15 o2 + 2 i1

subject to   r1 + o1 - i1        =  50      month 1: production leaves as sales or stock
             r2 + o2 + i1        =  80      month 2: sales come from production or stock
             r1, r2             <=  60      regular-time capacity
             o1, o2             <=  20      overtime capacity
             r1, r2, o1, o2, i1 >=   0
```

Optimum `1370`: `r1 = 60`, `i1 = 10`, `r2 = 60`, `o2 = 10`, `o1 = 0`.

## Transport (`examples/transport.py`)

```
minimise    4 x11 + 6 x12 + 8 x13 + 6 x21 + 5 x22 + 7 x23

subject to   x11 + x12 + x13  =  100      warehouse 1 ships everything
             x21 + x22 + x23  =  150      warehouse 2 ships everything
             x11 + x21        =   80      shop 1 receives its demand
             x12 + x22        =   70      shop 2 receives its demand
             x13 + x23        =  100      shop 3 receives its demand
             all x            >=    0
```

Optimum `1390`. The plan is not unique: `6 + 7 = 5 + 8`, so two different
pairings cost the same.

## Shifts (`examples/scheduling.py`)

```
minimise    a + b + c + d

subject to  a + d  >=   4      period 1 is covered by shifts A and D
            a + b  >=   8      period 2 is covered by A and B
            b + c  >=  10      period 3 is covered by B and C
            c + d  >=   6      period 4 is covered by C and D
            a, b, c, d >= 0
```

Optimum `14`. Adding the four constraints gives `2(a+b+c+d) >= 28`, so 14 is
the floor and the solver finds a plan that reaches it.

## Knapsack (`examples/integer_programming.py`)

```
maximise    60 a + 100 b + 120 c

subject to  10 a +  20 b +  30 c  <=  50
            a, b, c               in {0, 1}
```

Relaxation `240`, whole numbers `220`. The relaxation takes A, B and two thirds
of C; whole numbers take B and C.

## Opening depots (`examples/integer_programming.py`)

```
minimise    100 yA + 60 yB + 2 xA + 3 xB

subject to   xA             <=  80 yA      capacity only if the depot is open
             xB             <=  60 yB
             xA + xB        >=  90         the region's demand
             yA, yB         in {0, 1}
             xA, xB         >=  0
```

Relaxation `300` (opening A and one sixth of B), whole numbers `350` (both
open, 80 shipped from A and 10 from B).

## Infeasible (`examples/infeasible.py`)

```
minimise    2x + y

subject to   x + y  >=  10
             x      <=   3
             y      <=   4
             x, y   >=   0
```

`3 + 4 = 7 < 10`: the constraints contradict each other, and the status is
`Infeasible`.

## Unbounded (`examples/unbounded.py`)

```
maximise    3x + 2y

subject to   x - y  <=  4
             x, y   >=  0
```

With `x = y = t` the constraint holds for every `t` and the objective is `5t`,
so there is no best answer. Status: `Unbounded`.

## The factory with a third product (`examples/sensitivity.py`)

```
maximise    40X + 30Y + 10Z

subject to   2X +  Y + 3Z  <=  100
              X + 2Y + 3Z  <=   80
             X, Y, Z       >=    0
```

Optimum `X = 40`, `Y = 20`, `Z = 0`, profit `2200`, the same as without Z. The
shadow prices are `16.6667` for a machine hour and `6.6667` for a labour hour,
and Z's reduced cost is `-60`.

## The same factory as a picture (`examples/feasible_region.py`)

The two-variable model from the README, drawn: the feasible region, its four
corners `(0,0)`, `(50,0)`, `(40,20)`, `(0,40)`, and the profit line at 2200
touching the region only at `(40,20)`. The figure is
[`feasible_region.png`](feasible_region.png).

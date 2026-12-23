"""Drawing the feasible region of a two-variable linear program.

A linear program with two variables can be drawn, and the picture is the best
explanation of why the answer sits on a corner.

The factory model from the README:

    maximise    40X + 30Y
    subject to   2X +  Y  <=  100     machine hours
                  X + 2Y  <=   80     labour hours
                 X, Y     >=    0

Each ``<=`` constraint is a half-plane. The feasible region is the part of the
plane where every half-plane overlaps - the shaded shape below - and its corners
are where two of the lines cross:

    (0, 0)     nothing made
    (50, 0)    machine hours exhausted, no Y
    (40, 20)   both limits exhausted: the optimum
    (0, 40)    labour hours exhausted, no X

Why the answer is a corner
--------------------------

The objective ``40X + 30Y = c`` is a family of parallel lines, one for each
profit c. Raising c slides the line outwards, and the last line that still
touches the shaded region touches it at a corner. That is not a coincidence of
this example: a linear objective over a polygon always reaches its best value at
a corner, which is exactly what the simplex method walks around.

The dashed line in the figure is the profit line at the optimum, 2200, touching
the region only at (40, 20).

Run it with:

    python -m examples.feasible_region

It writes ``docs/feasible_region.png`` and prints the path.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write a file, do not try to open a window

import matplotlib.pyplot as plt  # noqa: E402  (after the backend is chosen)

#: (a, b) for the line a*X + b*Y = limit, the limit, and a label for the plot.
CONSTRAINTS = [
    ((2, 1), 100, "2X + Y = 100 (machine hours)"),
    ((1, 2), 80, "X + 2Y = 80 (labour hours)"),
]
PROFIT = (40, 30)
X_MAX = 60
Y_MAX = 50
DEFAULT_PATH = Path(__file__).resolve().parent.parent / "docs" / "feasible_region.png"


def _feasible(x: float, y: float) -> bool:
    if x < -1e-9 or y < -1e-9:
        return False
    return all(a * x + b * y <= limit + 1e-9 for (a, b), limit, _ in CONSTRAINTS)


def corners() -> list[tuple[float, float]]:
    """Every corner of the region: the origin, the axis crossings, the crossings."""
    points = [(0.0, 0.0)]
    for (a, b), limit, _ in CONSTRAINTS:
        if a:
            points.append((limit / a, 0.0))
        if b:
            points.append((0.0, limit / b))

    for index, ((a1, b1), limit1, _) in enumerate(CONSTRAINTS):
        for (a2, b2), limit2, _ in CONSTRAINTS[index + 1:]:
            determinant = a1 * b2 - a2 * b1
            if abs(determinant) < 1e-12:
                continue
            x = (limit1 * b2 - limit2 * b1) / determinant
            y = (a1 * limit2 - a2 * limit1) / determinant
            points.append((x, y))

    unique = []
    for point in points:
        if not _feasible(*point):
            continue
        if all(abs(point[0] - other[0]) > 1e-6 or abs(point[1] - other[1]) > 1e-6 for other in unique):
            unique.append(point)
    return sorted(unique)


def plot(path: str | Path = DEFAULT_PATH) -> Path:
    """Draw the region, the constraints and the optimum, and save the figure."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    region = corners()
    best_x, best_y = max(region, key=lambda point: PROFIT[0] * point[0] + PROFIT[1] * point[1])
    best_profit = PROFIT[0] * best_x + PROFIT[1] * best_y

    figure, axes = plt.subplots(figsize=(6.4, 5.2))
    axes.add_patch(
        plt.Polygon(region, closed=True, facecolor="#cfe3ff", edgecolor="#2f6db5", linewidth=1.5)
    )

    xs = [0, X_MAX]
    for (a, b), limit, label in CONSTRAINTS:
        if b:
            ys = [(limit - a * x) / b for x in xs]
        else:
            xs_line = [limit / a] * 2
            ys = [0, Y_MAX]
        axes.plot(xs_line if not b else xs, ys, linewidth=1.8, label=label)

    iso_y = [(best_profit - PROFIT[0] * x) / PROFIT[1] for x in xs]
    axes.plot(xs, iso_y, linestyle="--", color="#b03a2e", linewidth=1.2,
              label=f"profit {best_profit:.0f} at the optimum")

    axes.plot([best_x], [best_y], marker="o", color="#b03a2e", markersize=7)
    axes.annotate(
        f"optimum ({best_x:.0f}, {best_y:.0f})\nprofit {best_profit:.0f}",
        xy=(best_x, best_y),
        xytext=(best_x + 3, best_y + 12),
        fontsize=9,
        arrowprops={"arrowstyle": "->", "color": "#b03a2e"},
    )

    axes.set_xlim(0, X_MAX)
    axes.set_ylim(0, Y_MAX)
    axes.set_xlabel("X (units of product X)")
    axes.set_ylabel("Y (units of product Y)")
    axes.set_title("Feasible region of the product-mix model")
    axes.grid(alpha=0.3)
    axes.legend(loc="upper right", fontsize=8)
    figure.tight_layout()
    figure.savefig(path, dpi=140)
    plt.close(figure)
    return path


def main() -> None:
    path = plot()
    region = corners()
    print(f"Corners of the feasible region: {', '.join(f'({x:.0f}, {y:.0f})' for x, y in region)}")
    print("Profit at each corner:")
    for x, y in region:
        print(f"  ({x:>4.0f}, {y:>4.0f})   {PROFIT[0] * x + PROFIT[1] * y:>7.0f}")
    print()
    print("Read it like this: the objective is a set of parallel lines, and the last")
    print("one that still touches the region touches it at (40, 20). A corner beats")
    print("every interior point here, which is what makes simplex work.")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()

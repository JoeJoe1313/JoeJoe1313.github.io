"""Draw the static figures of the Lissajous Curves article.

Requires numpy and matplotlib. Run from any working directory:
    python content/code/2026-12-08-lissajous-curves/lissajous_figures.py
Optional: --preview-dir DIR also writes PNG previews.

The geometry comes from lissajous.py, next to this file. Every figure is drawn
at the width it is shown at. One color has one meaning in every figure: blue is
a Lissajous curve (and a searcher's footprint), orange marks points where a
curve touches its rectangle or crosses itself, green is a Chebyshev polynomial,
purple is the parallel-track pattern, dark ink is an agent, and grey is
construction.
"""

import argparse
from fractions import Fraction
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import lissajous as m
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Rectangle

HERE = Path(__file__).resolve().parent
IMAGE_DIR = HERE.parents[1] / "images" / HERE.name
BLUE, ORANGE, GREEN = "#2476aa", "#d17735", "#25836c"
PURPLE, INK, GREY, LIGHT = "#6f5ab8", "#253b50", "#8a96a3", "#dce2e8"
PX = 1 / 96  # inches per pixel
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.titlesize": 11,
        "xtick.color": INK,
        "ytick.color": INK,
        "legend.fontsize": 10.5,
        "legend.frameon": False,
        "svg.hashsalt": "lissajous-curves-article",
    }
)
TOUCH = dict(marker="s", ms=5.5, mfc="white", mec=ORANGE, mew=1.4, ls="none")
CROSS = dict(marker="o", ms=5.5, color=ORANGE, ls="none")


def figure(width, height):
    return plt.figure(figsize=(width * PX, height * PX), layout="constrained")


def box(ax, half=1.0, pad=0.12):
    """Equal axes around the square [-half, half]^2, drawn in grey."""
    ax.add_patch(
        Rectangle((-half, -half), 2 * half, 2 * half, fill=False, ec=LIGHT, lw=1)
    )
    ax.set_xlim(-half - pad, half + pad)
    ax.set_ylim(-half - pad, half + pad)
    ax.set_aspect("equal")
    ax.set_axis_off()


def closed(points):
    return np.vstack([points, points[:1]])


def pi_label(value, symbol=r"\delta"):
    """'δ = 3π/16' for a multiple of π/48."""
    f = Fraction(value / np.pi).limit_denominator(48)
    if f == 0:
        return rf"${symbol} = 0$"
    top = "" if f.numerator == 1 else str(f.numerator)
    bottom = "" if f.denominator == 1 else f"/{f.denominator}"
    return rf"${symbol} = {top}\pi{bottom}$"


def table():
    """Figure 2: frequency ratios, each at the phase halfway between collapses."""
    fig = figure(760, 410)
    axes = fig.subplots(2, 4)
    t = m.period_samples(700, start=0.0)
    for ax, (a, b) in zip(axes.flat, m.TABLE):
        delta = m.open_phase(a, b)
        box(ax)
        ax.plot(*closed(m.lissajous(a, b, delta, t)).T, color=BLUE, lw=1.4)
        vertical, horizontal = m.touches(a, b, delta)
        ax.plot(*np.vstack([vertical, horizontal]).T, **TOUCH)
        ax.set_title(f"$a$:$b$ = {a}:{b}")
    fig.legend(
        [Line2D([], [], color=BLUE, lw=1.4), Line2D([], [], **TOUCH)],
        ["Lissajous curve", "Touches a side of the square"],
        loc="outside lower center",
        ncols=2,
    )
    return fig


def irrational():
    """Figure 3: a curve whose frequency ratio is the golden ratio never closes."""
    fig = figure(760, 300)
    axes = fig.subplots(1, 3)
    a, b, delta = m.IRRATIONAL.values()
    for ax, end, n, lw in zip(
        axes, m.IRRATIONAL_TIMES, (300, 1200, 3200), (1.4, 0.9, 0.45)
    ):
        t = np.linspace(0, end, n)
        box(ax)
        ax.plot(*m.lissajous(a, b, delta, t).T, color=BLUE, lw=lw)
        ax.plot(*m.lissajous(a, b, delta, [0.0, end]).T, "o", color=INK, ms=4)
        ax.set_title(rf"$0 \leq t \leq {round(end / np.pi)}\pi$")
    return fig


def phases():
    """Figure 4: the 3:2 curve collapses as the phase reaches π/4."""
    fig = figure(760, 200)
    axes = fig.subplots(1, len(m.PHASES["deltas"]))
    a, b = m.PHASES["a"], m.PHASES["b"]
    t = m.period_samples(600, start=0.0)
    for ax, delta in zip(axes, m.PHASES["deltas"]):
        box(ax)
        p = m.lissajous(a, b, delta, t)
        ax.plot(*closed(p).T, color=BLUE, lw=1.4)
        if m.corner_distance(p) < 1e-3:
            corner = p[np.argmin(np.maximum(1 - np.abs(p[:, 0]), 1 - np.abs(p[:, 1])))]
            ax.plot(*np.sign(corner), **TOUCH)
            ax.plot(*-np.sign(corner), **TOUCH)
        ax.set_title(pi_label(delta))
    return fig


def crossings():
    """Figure 5: the seven crossings of the 3:2 curve, by the gap between passes."""
    a, b, delta = m.CROSSINGS.values()
    points, times = m.crossings(a, b, delta)
    family = m.crossing_family(a, b, times)
    fig = figure(420, 400)
    ax = fig.subplots()
    box(ax)
    t = m.period_samples(600, start=0.0)
    ax.plot(*closed(m.lissajous(a, b, delta, t)).T, color=BLUE, lw=1.4)
    ax.plot(*points[family == "a"].T, **CROSS)
    ax.plot(*points[family == "b"].T, **{**CROSS, "marker": "D", "ms": 5})
    fig.legend(
        [
            Line2D([], [], **CROSS),
            Line2D([], [], **{**CROSS, "marker": "D", "ms": 5}),
        ],
        [
            r"Passes $2\pi/3$ or $4\pi/3$ apart",
            r"Passes $\pi$ apart",
        ],
        loc="outside lower center",
        ncols=1,
    )
    return fig


def chebyshev():
    """Figure 6: collapsed curves are pieces of the curves T_b(x) = T_a(y)."""
    fig = figure(760, 300)
    axes = fig.subplots(1, 3)
    t = np.linspace(0, np.pi, 700)
    grid = np.linspace(-1.3, 1.3, 260)
    gx, gy = np.meshgrid(grid, grid)
    for ax, (a, b) in zip(axes, m.CHEBYSHEV):
        box(ax, pad=0.3)
        ax.contour(
            gx,
            gy,
            m.T(b, gx) - m.T(a, gy),
            levels=[0],
            colors=GREEN,
            linewidths=4.5,
            alpha=0.45,
        )
        ax.plot(*m.chebyshev_curve(a, b, t).T, color=BLUE, lw=1.4)
        points, _ = m.polyline_crossings(m.chebyshev_curve(a, b, t), closed=False)
        ax.plot(*points.T, **CROSS)
        ax.set_title(f"$y = T_{b}(x)$" if a == 1 else f"$T_{b}(x) = T_{a}(y)$", pad=4)
    fig.legend(
        [
            Line2D([], [], color=BLUE, lw=1.4),
            Line2D([], [], color=GREEN, lw=4.5, alpha=0.45),
            Line2D([], [], **CROSS),
        ],
        [r"$x = \cos at,\ y = \cos bt$", "Chebyshev curve", "Crossing"],
        loc="outside lower center",
        ncols=3,
    )
    return fig


def padua():
    """Figure 7: the Padua points are the crossings and touch points of a curve."""
    fig = figure(760, 410)
    axes = fig.subplots(1, len(m.PADUA))
    t = np.linspace(0, np.pi, 900)
    for ax, n in zip(axes, m.PADUA):
        box(ax, pad=0.08)
        ax.plot(*m.padua_curve(n, t).T, color=BLUE, lw=1.3)
        _, points = m.padua_points(n)
        edge = np.max(np.abs(points), axis=1) > 1 - 1e-9
        ax.plot(*points[~edge].T, **CROSS)
        ax.plot(*points[edge].T, **TOUCH)
        ax.set_title(f"$n = {n}$: {len(points)} points")
    fig.legend(
        [
            Line2D([], [], color=BLUE, lw=1.3),
            Line2D([], [], **CROSS),
            Line2D([], [], **TOUCH),
        ],
        ["Generating curve", "Crossing", "On the boundary"],
        loc="outside lower center",
        ncols=3,
    )
    return fig


def knots():
    """Figure 8: knot diagrams on the shadows of three Lissajous knots."""
    names = ["5_2", "6_1", "square knot"]
    titles = [r"$5_2$: $(3, 2, 7)$", r"$6_1$: $(3, 2, 5)$", r"Square knot: $(3, 5, 7)$"]
    fig = figure(760, 290)
    axes = fig.subplots(1, 3)
    for ax, name, title in zip(axes, names, titles):
        frequencies, phases = m.KNOTS[name]
        curve, points, over, _, _ = m.shadow_crossings(frequencies, phases, n=1500)
        shadow = closed(curve[:, :2])
        box(ax, pad=0.1)
        ax.plot(*shadow.T, color=BLUE, lw=1.5, solid_capstyle="butt")
        for position in over:
            k = int(position)
            piece = shadow[np.arange(k - 4, k + 6) % len(curve)]
            ax.plot(*piece.T, color="white", lw=6, solid_capstyle="butt")
            ax.plot(*piece.T, color=BLUE, lw=1.5, solid_capstyle="butt")
        ax.set_title(title)
    return fig


def view(points, elevation, azimuth):
    """Orthographic view: screen x, screen y, and depth toward the viewer."""
    e, a = np.radians(elevation), np.radians(azimuth)
    right = np.array([-np.sin(a), np.cos(a), 0])
    toward = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    up = np.cross(toward, right)
    return points @ right, points @ up, points @ toward


def sphere():
    """Figure 10: a spherical Lissajous curve and its self-intersections."""
    m1, m2, alpha = m.SPHERE.values()
    curve = m.spherical_lissajous(m1, m2, alpha, np.linspace(0, 2 * np.pi, 1600))
    double, poles = m.spherical_nodes(m1, m2, alpha)
    nodes = np.vstack([double, poles])
    fig = figure(760, 380)
    axes = fig.subplots(1, 2)
    for ax, (elevation, azimuth), title in zip(
        axes, [(22, 35), (90, 0)], ["Oblique view", "From above the north pole"]
    ):
        x, y, depth = view(curve, elevation, azimuth)
        ax.add_patch(Circle((0, 0), 1, fill=False, ec=GREY, lw=1))
        for front, style in ((False, dict(alpha=0.28, lw=1.0)), (True, dict(lw=1.5))):
            masked = np.where((depth >= 0) == front, y, np.nan)
            ax.plot(x, masked, color=BLUE, **style)
        nx, ny, nd = view(nodes, elevation, azimuth)
        ax.plot(nx[nd >= -1e-9], ny[nd >= -1e-9], **CROSS)
        ax.plot(nx[nd < -1e-9], ny[nd < -1e-9], **{**CROSS, "alpha": 0.35})
        ax.set_xlim(-1.08, 1.08)
        ax.set_ylim(-1.08, 1.08)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(title)
    fig.legend(
        [
            Line2D([], [], color=BLUE, lw=1.5),
            Line2D([], [], color=BLUE, lw=1.0, alpha=0.28),
            Line2D([], [], **CROSS),
        ],
        ["Front of the sphere", "Back of the sphere", "Self-intersection"],
        loc="outside lower center",
        ncols=3,
    )
    return fig


def swath(ax, path, flown, color, title):
    radius, length, grid = (m.SEARCH[k] for k in ("radius", "length", "grid"))
    seen = m.first_seen(path, flown, radius, grid) <= length
    ax.imshow(
        seen,
        origin="lower",
        extent=(-0.5, 0.5, -0.5, 0.5),
        cmap=ListedColormap(["white", color]),
        alpha=0.22,
        interpolation="nearest",
    )
    ax.plot(*path.T, color=color, lw=0.7)
    ax.plot(*path[0], "o", color=INK, ms=4)
    ax.add_patch(Rectangle((-0.5, -0.5), 1, 1, fill=False, ec=GREY, lw=1))
    ax.set_xlim(-0.53, 0.53)
    ax.set_ylim(-0.53, 0.53)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(f"{title}: {np.mean(seen):.0%} seen")


def search():
    """Figure 11: what a searcher sees, and how it depends on the frequency ratio."""
    radius, length = m.SEARCH["radius"], m.SEARCH["length"]
    fig = figure(760, 560)
    top, bottom = fig.subfigures(2, 1, height_ratios=[1.05, 1])
    axes = top.subplots(1, 3)
    for ax, key in zip(axes, ("rational", "irrational")):
        r = m.SEARCH[key]
        path, flown = m.search_path(r, length, radius / 3)
        label = Fraction(r).limit_denominator(10) if key == "rational" else r
        swath(ax, path, flown, BLUE, f"$r = {label}$")
    path, flown = m.parallel_track(2 * radius, length, radius / 3)
    swath(axes[2], path, flown, PURPLE, "Parallel track")

    ratios = np.linspace(0.005, 1.0, 600)
    seen = [m.coverage(r) for r in ratios]
    ax = bottom.subplots()
    ax.plot(ratios, seen, color=BLUE, lw=1.0, label="Lissajous searcher")
    track = m.first_seen(path, flown, radius, m.SEARCH["grid"])
    ax.axhline(
        np.mean(track <= length), color=PURPLE, ls="--", lw=1.2, label="Parallel track"
    )
    for p, q in [(1, 4), (1, 3), (1, 2), (2, 3), (3, 4)]:
        ax.annotate(
            f"{p}/{q}",
            (p / q, m.coverage(p / q)),
            xytext=(0, -13),
            textcoords="offset points",
            ha="center",
            fontsize=10,
        )
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 0.8)
    ax.set_xlabel(r"Frequency ratio $r$")
    ax.set_ylabel("Fraction seen")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="upper right", ncols=2)
    return fig


def agents():
    """Figure 12: five agents on the 3:2 curve, and the closest approach for N agents."""
    a, b, delta, counts = m.AGENTS.values()
    fig = figure(760, 330)
    left, right = fig.subplots(1, 2, width_ratios=[1, 1.35])
    box(left)
    t = m.period_samples(600, start=0.0)
    left.plot(*closed(m.lissajous(a, b, delta, t)).T, color=BLUE, lw=1.4)
    now = 0.23
    phi = np.linspace(0, 2 * np.pi, 300)
    left.plot(*m.formation_ellipse(a, b, delta, now, phi).T, "--", color=GREY, lw=1.2)
    positions = m.agents(a, b, delta, a + b, [now])[0]
    left.plot(*positions.T, "o", color=INK, ms=8, mec="white", mew=1.2)
    left.set_title(f"{a + b} agents and their ellipse")

    counts = list(counts)
    closest = [m.closest_approach(a, b, delta, n, samples=6000) for n in counts]
    right.bar(counts, closest, color=INK, width=0.6)
    met = [n for n, d in zip(counts, closest) if d < 1e-6]
    right.plot(met, [0.015] * len(met), "x", color=INK, ms=7, mew=1.6)
    right.set_xticks(counts)
    right.set_xlabel("Number of agents $N$")
    right.set_ylabel("Closest approach")
    right.set_title("Closest approach over one period")
    right.spines[["top", "right"]].set_visible(False)
    right.legend(
        [Line2D([], [], marker="x", color=INK, ms=7, mew=1.6, ls="none")],
        ["Two agents meet"],
        loc="upper right",
    )
    return fig


FIGURES = {
    "ratio_table": table,
    "irrational_ratio": irrational,
    "phase_collapse": phases,
    "crossings": crossings,
    "chebyshev_curves": chebyshev,
    "padua_points": padua,
    "knot_shadows": knots,
    "spherical_lissajous": sphere,
    "aerial_search": search,
    "agents": agents,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=IMAGE_DIR)
    parser.add_argument("--preview-dir", type=Path)
    parser.add_argument("names", nargs="*", help="figures to draw (default: all)")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.preview_dir:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
    for name in args.names or FIGURES:
        fig = FIGURES[name]()
        destination = args.output_dir / f"{name}.svg"
        fig.savefig(destination, metadata={"Date": None})
        if args.preview_dir:
            fig.savefig(args.preview_dir / f"{name}.png", dpi=96)
        plt.close(fig)
        print(destination)


if __name__ == "__main__":
    main()

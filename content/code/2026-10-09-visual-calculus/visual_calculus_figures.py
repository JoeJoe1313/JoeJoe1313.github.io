"""Draw the static figures of the Visual Calculus article (Figures 2 to 9).

Requires numpy and matplotlib. Run from any working directory:
    python content/code/2026-10-09-visual-calculus/visual_calculus_figures.py
Optional: --preview-dir DIR also writes PNG previews.

The geometry comes from mamikon.py, next to this file. Every figure is 760 px
wide, the width it is shown at. A tangent sweep and its cluster are drawn at
the same scale, so their areas can be compared by eye. One color has one
meaning in every figure: blue is a curve and its tangent sweep, green is the
tangent cluster, orange is a subtangent triangle, and grey is construction.
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch, PathPatch, Polygon, Wedge
from matplotlib.path import Path as MplPath

import mamikon as m

HERE = Path(__file__).resolve().parent
IMAGE_DIR = HERE.parents[1] / "images" / HERE.name
BLUE, GREEN, ORANGE = "#2476aa", "#25836c", "#d17735"
INK, GREY, LIGHT = "#253b50", "#8a96a3", "#dce2e8"
FILL = 0.22  # opacity of a filled region
CLUSTER_FILL = to_rgba(GREEN, FILL)  # for patches whose outline stays opaque
WIDTH = 760 / 96  # inches: 760 px in a browser, at 96 px per inch
DRAW = 600  # points per curve; mamikon.py uses more to measure areas
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.titleweight": "bold",
        "axes.titlesize": 11.5,
        "xtick.color": INK,
        "ytick.color": INK,
        "legend.fontsize": 10.5,
        "legend.frameon": False,
        "svg.hashsalt": "visual-calculus-article",
    }
)

SWEEP = Patch(facecolor=BLUE, alpha=FILL, edgecolor="none")
CLUSTER = Patch(facecolor=GREEN, alpha=FILL, edgecolor="none")
TRIANGLE = Patch(facecolor=ORANGE, alpha=0.3, edgecolor="none")


def panels(height_px, widths, **kwargs):
    """A 760 px figure with one row of axes, their widths in data units."""
    fig = plt.figure(figsize=(WIDTH, height_px / 96), layout="constrained")
    axes = fig.subplots(1, len(widths), width_ratios=widths, **kwargs)
    return fig, list(np.atleast_1d(axes))


def same_scale(axes, limits, aspect=1.0):
    """Give every panel the same data height, and so the same scale.

    Each panel is centred on its own limits. The panels are kept short enough
    that their height, not their width, limits them, so one data unit has the
    same length in each; check_scale verifies it after layout.
    """
    height = max(top - bottom for _, _, bottom, top in limits)
    for ax, (left, right, bottom, top) in zip(axes, limits):
        middle = (bottom + top) / 2
        ax.set_xlim(left, right)
        ax.set_ylim(middle - height / 2, middle + height / 2)
        ax.set_aspect(aspect, adjustable="box")


def check_scale(fig, axes):
    fig.canvas.draw()
    scales = [
        ax.transData.transform((1, 0))[0] - ax.transData.transform((0, 0))[0]
        for ax in axes
    ]
    if max(scales) > 1.01 * min(scales):
        raise ValueError(f"panels have different scales: {scales}")


def bare(ax, title):
    ax.set_title(title)
    ax.set_axis_off()


def graph(ax, title):
    ax.set_title(title)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GREY)
    ax.spines["bottom"].set_position(("data", 0))
    ax.tick_params(color=GREY, length=4)
    ax.set_yticks([])


def segments(ax, starts, ends, color, lw=0.9, alpha=0.65, **kwargs):
    for p, q in zip(starts, ends):
        ax.plot(*np.transpose([p, q]), color=color, lw=lw, alpha=alpha, **kwargs)


def ring_region(outer, inner, **kwargs):
    """A filled region between two closed curves (the inner one is a hole)."""
    vertices = np.vstack([outer, outer[:1], inner[::-1], inner[-1:]])
    codes = np.full(len(vertices), MplPath.LINETO)
    codes[0] = codes[len(outer) + 1] = MplPath.MOVETO
    return PathPatch(MplPath(vertices, codes), **kwargs)


def dot(ax, point, label=None, offset=(0, 8), ha="center", **kwargs):
    ax.plot(*point, "o", color=INK, ms=4.5, zorder=6, **kwargs)
    if label:
        ax.annotate(label, point, xytext=offset, textcoords="offset points", ha=ha)


def legend(fig, handles, labels, ncols):
    fig.legend(handles, labels, loc="outside lower center", ncols=ncols)


def tangent_sweeps():
    """Figure 2: a triangle, an ellipse, and the disk both of them cluster into."""
    _, sectors = m.triangle_sweep()
    curve, free = m.ellipse_sweep(DRAW)
    L = m.SWEEP_LENGTH
    fig, (tri, ell, clu) = panels(330, [5.6, 6.2, 2.9])
    same_scale(
        [tri, ell, clu],
        [(-1.2, 4.4, -1.15, 3.45), (-3.1, 3.1, -2.3, 2.3), (-1.45, 1.45, -1.2, 1.2)],
    )

    corners = m.TRIANGLE
    tri.add_patch(Polygon(corners, closed=True, fill=False, ec=INK, lw=1.6))
    for k, (vertex, start, turn) in enumerate(sectors):
        direction = np.array([np.cos(start), np.sin(start)])
        tri.plot(
            *np.transpose([vertex, vertex + 1.2 * L * direction]),
            "--",
            color=GREY,
            lw=1,
        )
        tri.add_patch(
            Wedge(
                vertex,
                L,
                np.degrees(start),
                np.degrees(start + turn),
                color=BLUE,
                alpha=FILL,
                lw=0,
            )
        )
        angles = start + np.linspace(0, turn, 60)
        arc = vertex + L * np.column_stack([np.cos(angles), np.sin(angles)])
        tri.plot(*arc.T, color=BLUE, lw=1.6)
        spokes = arc[np.linspace(0, len(arc) - 1, 5).astype(int)]
        segments(tri, np.tile(vertex, (5, 1)), spokes, BLUE)
        middle = start + turn / 2
        tri.text(
            *(vertex + 0.62 * L * np.array([np.cos(middle), np.sin(middle)])),
            rf"$\varphi_{k + 1}$",
            ha="center",
            va="center",
        )
        clu.add_patch(
            Wedge(
                (0, 0),
                L,
                np.degrees(start),
                np.degrees(start + turn),
                fc=GREEN,
                alpha=FILL,
                ec="none",
            )
        )
        clu.plot([0, L * np.cos(start)], [0, L * np.sin(start)], color=GREEN, lw=1.2)
        clu.text(
            0.58 * L * np.cos(middle),
            0.58 * L * np.sin(middle),
            rf"$\varphi_{k + 1}$",
            ha="center",
            va="center",
        )

    ell.add_patch(ring_region(free, curve, fc=BLUE, alpha=FILL, lw=0))
    ell.plot(*np.vstack([curve, curve[:1]]).T, color=INK, lw=1.6)
    ell.plot(*np.vstack([free, free[:1]]).T, color=BLUE, lw=1.6)
    pick = np.arange(0, len(curve), len(curve) // 28)
    segments(ell, curve[pick], free[pick], BLUE)

    clu.add_patch(Circle((0, 0), L, fill=False, ec=GREEN, lw=1.6))
    dot(clu, (0, 0))
    bare(tri, "Triangle")
    bare(ell, "Ellipse")
    bare(clu, "Cluster")
    legend(
        fig,
        [SWEEP, CLUSTER, Line2D([], [], color=GREY, ls="--", lw=1)],
        [
            r"Tangent sweep, area $\pi L^2$",
            r"Tangent cluster, area $\pi L^2$",
            "Side, extended",
        ],
        3,
    )
    check_scale(fig, [tri, ell, clu])
    return fig


def subtangent():
    """Figure 3: the subtangent, and the constant subtangent of an exponential."""
    fig, (left, right) = panels(320, [1, 1])
    x = np.linspace(0, 2.0, 300)
    p = 1.6
    q, y = p / 2, p**2
    left.add_patch(Polygon([(q, 0), (p, 0), (p, y)], color=ORANGE, alpha=0.3, lw=0))
    left.plot(x, x**2, color=BLUE, lw=2.4)
    t = np.linspace(q, 1.98, 50)
    left.plot(t, 2 * p * (t - q), color=INK, lw=1.3)
    left.plot([p, p], [0, y], "--", color=GREY, lw=1)
    dot(left, (p, y), r"$P$", (-12, 4))
    dot(left, (q, 0), r"$Q$", (-10, 6))
    left.text(p + 0.05, y * 0.45, r"$f(x)$")
    left.text(0.25, 1.25, r"$y=f(x)$", color=BLUE)
    left.annotate(
        "",
        (q, -0.55),
        (p, -0.55),
        arrowprops={"arrowstyle": "<->", "color": INK, "lw": 1},
    )
    left.text((q + p) / 2, -0.7, r"$s(x)$", ha="center", va="top")
    left.set_xticks([q, p], [r"$x-s(x)$", r"$x$"])
    left.set(xlim=(0, 2.05), ylim=(-1.25, 3.9))
    graph(left, "Subtangent of a curve")

    b = m.EXPONENTIAL["b"]
    x = np.linspace(-2.6, 1.35, 300)
    right.plot(x, np.exp(x / b), color=BLUE, lw=2.4)
    for t in (-1.2, 0.0, 1.2):
        height = np.exp(t / b)
        right.add_patch(
            Polygon([(t - b, 0), (t, 0), (t, height)], color=ORANGE, alpha=0.3, lw=0)
        )
        right.plot([t - b, t], [0, height], color=INK, lw=1.3)
        right.plot([t, t], [0, height], "--", color=GREY, lw=1)
        dot(right, (t, height))
        right.annotate(
            "",
            (t - b, -0.32),
            (t, -0.32),
            arrowprops={"arrowstyle": "<->", "color": INK, "lw": 1},
        )
        right.text(t - b / 2, -0.42, r"$b$", ha="center", va="top")
    right.text(-2.5, 0.55, r"$y=e^{x/b}$", color=BLUE)
    right.set_xticks([])
    right.set(xlim=(-2.65, 1.4), ylim=(-0.72, 3.6))
    graph(right, "The same subtangent everywhere")
    legend(
        fig,
        [TRIANGLE, Line2D([], [], color=INK, lw=1.3)],
        ["Subtangent triangle", "Tangent"],
        2,
    )
    return fig


def exponential():
    """Figure 4: the area under y = exp(x/b) as a sweep, a triangle, a cluster."""
    a, b = m.EXPONENTIAL["a"], m.EXPONENTIAL["b"]
    height = np.exp(a / b)
    fig, (left, right) = panels(330, [5.7, 1.55])
    same_scale([left, right], [(-4.3, 1.4, -0.08, 3.05), (-0.2, 1.35, -0.08, 3.05)])
    x = np.linspace(-4.3, a, 600)
    y = np.exp(x / b)
    terminal = np.clip(height * (x - a + b) / b, 0, None)
    left.fill_between(x, terminal, y, color=BLUE, alpha=FILL, lw=0)
    left.fill_between(x, 0, terminal, color=ORANGE, alpha=0.3, lw=0)
    left.plot(x, y, color=BLUE, lw=2.4)
    t = np.linspace(-3.4, a, 12)
    segments(
        left, np.column_stack([t, np.exp(t / b)]), np.column_stack([t - b, 0 * t]), BLUE
    )
    segments(
        right, np.zeros((len(t), 2)), np.column_stack([b + 0 * t, np.exp(t / b)]), GREEN
    )
    left.plot([a - b, a, a], [0, height, 0], color=ORANGE, lw=1.6)
    right.add_patch(
        Polygon([(0, 0), (b, 0), (b, height)], fc=CLUSTER_FILL, ec=GREEN, lw=1.6)
    )

    t0 = -0.4  # one tangent segment, before and after the translation
    left.plot([t0 - b, t0], [0, np.exp(t0 / b)], color=BLUE, lw=2.4)
    right.plot([0, b], [0, np.exp(t0 / b)], color=GREEN, lw=2.4)
    dot(left, (t0, np.exp(t0 / b)), r"$P$", (-9, 5))
    dot(right, (b, np.exp(t0 / b)), r"$P'$", (10, -4), ha="left")
    dot(left, (t0 - b, 0))
    dot(right, (0, 0), r"$O$", (-9, 3))
    left.text(-3.3, 0.55, r"$y=e^{x/b}$", color=BLUE)

    left.set_xticks([a - b, a], [r"$a-b$", r"$a$"])
    right.set_xticks([0, b], ["", r"$b$"])
    for ax in (left, right):
        graph(ax, None)
        ax.set_yticks([height], [r"$Y$"])
        ax.spines["left"].set_visible(True)
        ax.spines["left"].set_color(LIGHT)
        ax.spines["left"].set_position(("data", ax.get_xlim()[0] + 0.02))
    left.set_title("Area under the curve")
    right.set_title("Cluster")
    legend(
        fig,
        [SWEEP, TRIANGLE, CLUSTER],
        [
            r"Tangent sweep, $A-\frac{1}{2}bY$",
            r"Subtangent triangle, $\frac{1}{2}bY$",
            r"Tangent cluster, $\frac{1}{2}bY$",
        ],
        3,
    )
    check_scale(fig, [left, right])
    return fig


def parabola():
    """Figure 5: the area under y = x^2 as a sweep, a triangle, a cluster."""
    a = m.PARABOLA["a"]
    height = a**2
    fig, (left, right) = panels(370, [1.12, 0.62])
    aspect = 0.62
    same_scale(
        [left, right], [(-0.02, 1.1, -0.03, 1.1), (-0.02, 0.6, -0.03, 1.1)], aspect
    )
    x = np.linspace(0, a, 400)
    terminal = np.clip(2 * a * (x - a / 2), 0, None)
    left.fill_between(x, terminal, x**2, color=BLUE, alpha=FILL, lw=0)
    left.fill_between(x, 0, terminal, color=ORANGE, alpha=0.3, lw=0)
    left.plot(x, x**2, color=BLUE, lw=2.4)
    left.plot([a / 2, a, a], [0, height, 0], color=ORANGE, lw=1.6)

    q = np.linspace(0, a / 2, 400)
    line = height * q / (a / 2)
    right.fill_between(q, 0, (2 * q) ** 2, color=LIGHT, alpha=0.8, lw=0)
    right.fill_between(q, (2 * q) ** 2, line, color=GREEN, alpha=FILL, lw=0)
    right.plot(q, (2 * q) ** 2, "--", color=INK, lw=1.4)
    right.plot([0, a / 2, a / 2], [0, height, 0], color=GREEN, lw=1.6)
    right.text(0.4, 0.16, r"$A/2$", ha="center")

    t = np.linspace(0.12, a, 11)
    segments(left, np.column_stack([t, t**2]), np.column_stack([t / 2, 0 * t]), BLUE)
    segments(right, np.zeros((len(t), 2)), np.column_stack([t / 2, t**2]), GREEN)
    t0 = 0.72
    left.plot([t0 / 2, t0], [0, t0**2], color=BLUE, lw=2.4)
    right.plot([0, t0 / 2], [0, t0**2], color=GREEN, lw=2.4)
    dot(left, (t0, t0**2), r"$P$", (-10, 4))
    dot(left, (t0 / 2, 0))
    dot(right, (t0 / 2, t0**2), r"$P'$", (9, -6), ha="left")
    dot(right, (0, 0), r"$O$", (-9, 3))
    left.text(0.08, 0.62, r"$y=x^2$", color=BLUE)

    left.set_xticks([0, a / 2, a], ["0", r"$a/2$", r"$a$"])
    right.set_xticks([a / 2], [r"$a/2$"])
    for ax in (left, right):
        graph(ax, None)
        ax.set_yticks([height], [r"$Y$"])
        ax.spines["left"].set_visible(True)
        ax.spines["left"].set_color(LIGHT)
        ax.spines["left"].set_position(("data", ax.get_xlim()[0] + 0.005))
    left.set_title("Area under the curve")
    right.set_title("Cluster")
    legend(
        fig,
        [SWEEP, TRIANGLE, CLUSTER, Line2D([], [], color=INK, ls="--", lw=1.4)],
        [
            r"Tangent sweep, $A-\frac{aY}{4}$",
            r"Subtangent triangle, $\frac{aY}{4}$",
            r"Tangent cluster, $\frac{aY}{4}-\frac{A}{2}$",
            r"Compressed parabola $y=(2q)^2$",
        ],
        2,
    )
    check_scale(fig, [left, right])
    return fig


def cycloid():
    """Figure 6: the region above a cycloid arch and the disk it clusters into."""
    r = m.CYCLOID["r"]
    p, q = m.cycloid_sweep(DRAW)
    fig, (left, right) = panels(300, [6.75, 2.55])
    same_scale(
        [left, right],
        [
            (-0.2, 2 * np.pi * r + 0.2, -0.15, 2.45 * r),
            (-1.25 * r, 1.25 * r, -2.15 * r, 0.45 * r),
        ],
    )
    left.add_patch(Polygon(np.vstack([p, q[::-1]]), fc=BLUE, alpha=FILL, lw=0))
    left.plot(*p.T, color=BLUE, lw=2.4)
    left.plot(
        [0, 2 * np.pi * r, 2 * np.pi * r, 0, 0],
        [0, 0, 2 * r, 2 * r, 0],
        color=GREY,
        lw=1,
    )
    pick = np.linspace(0, len(p) - 1, 27).astype(int)
    segments(left, p[pick], q[pick], BLUE)
    segments(right, np.zeros((len(pick), 2)), (p - q)[pick], GREEN)
    right.add_patch(Circle((0, -r), r, fc=GREEN, alpha=FILL, ec="none"))
    right.add_patch(Circle((0, -r), r, fill=False, ec=GREEN, lw=1.6))

    theta = 2.0  # the disk's position, as the angle it has turned through
    point = r * np.array([theta - np.sin(theta), 1 - np.cos(theta)])
    bottom, top = (r * theta, 0), (r * theta, 2 * r)
    left.add_patch(Circle((r * theta, r), r, fill=False, ec=GREY, lw=1.2, ls="--"))
    left.plot(*np.transpose([bottom, point]), color=GREY, lw=1.2)
    left.plot(*np.transpose([bottom, top]), color=GREY, lw=1.2)
    left.plot(*np.transpose([point, top]), color=BLUE, lw=2.4)
    right.plot(*np.transpose([(0, 0), point - top]), color=GREEN, lw=2.4)
    dot(left, bottom, r"$B$", (9, 3))
    dot(left, point, r"$P$", (-11, 1))
    dot(left, top, r"$Q$", (0, 6))
    dot(right, (0, 0), r"$O$", (0, 6))
    dot(right, point - top, r"$P'$", (-12, -3))
    left.text(4.45 * r, 0.62 * r, r"$3\pi r^2$", ha="center", fontsize=13)
    left.text(-0.12, 0, r"$0$", ha="right", va="center")
    left.text(-0.12, 2 * r, r"$2r$", ha="right", va="center")
    left.text(2 * np.pi * r, -0.08, r"$2\pi r$", ha="center", va="top")
    bare(left, "Tangent chords above the arch")
    bare(right, "Cluster")
    legend(
        fig,
        [SWEEP, CLUSTER, Line2D([], [], color=GREY, ls="--", lw=1.2)],
        [r"Tangent sweep, $\pi r^2$", r"Tangent cluster, $\pi r^2$", "Rolling disk"],
        3,
    )
    check_scale(fig, [left, right])
    return fig


def bicycle():
    """Figure 7: the tracks of a turning bicycle and the sector they cluster into."""
    d = m.BICYCLE["d"]
    rear, front, heading = m.bicycle_tracks(DRAW)
    fig, (left, right) = panels(420, [4.45, 2.3])
    same_scale([left, right], [(-0.3, 4.15, -2.55, 1.05), (-0.45, 1.85, -2.55, 1.05)])
    left.add_patch(Polygon(np.vstack([rear, front[::-1]]), fc=BLUE, alpha=FILL, lw=0))
    pick = np.linspace(0, len(rear) - 1, 25).astype(int)
    segments(left, rear[pick], front[pick], BLUE)
    left.plot(*rear.T, color=BLUE, lw=2.4)
    left.plot(*front.T, "--", color=INK, lw=1.5)
    for k, name, offset, ha in [
        (0, "start", (-10, 0), "right"),
        (-1, "end", (10, -4), "left"),
    ]:
        left.plot(*np.transpose([rear[k], front[k]]), color=INK, lw=2.6)
        dot(left, rear[k])
        left.plot(*front[k], "o", mfc="white", mec=INK, ms=6, mew=1.5, zorder=6)
        left.annotate(
            name,
            (rear[k] + front[k]) / 2,
            xytext=offset,
            textcoords="offset points",
            ha=ha,
            va="center",
        )

    start, end = np.degrees(heading[[0, -1]])
    right.add_patch(Wedge((0, 0), d, start, end, fc=CLUSTER_FILL, ec=GREEN, lw=1.6))
    few = np.linspace(0, len(rear) - 1, 9).astype(int)
    tips = d * np.column_stack([np.cos(heading[few]), np.sin(heading[few])])
    segments(right, np.zeros_like(tips), tips, GREEN)
    arc = np.radians(np.linspace(start, end, 50))
    right.plot(0.3 * np.cos(arc), 0.3 * np.sin(arc), color=INK, lw=1)
    right.text(
        0.5,
        0.0,
        r"$\Delta\theta$",
        ha="center",
        va="center",
        bbox={"fc": "white", "ec": "none", "pad": 1.5, "alpha": 0.85},
    )
    corner = d * np.array([np.cos(arc[0]), np.sin(arc[0])])
    right.annotate(
        r"$d$", corner / 2, xytext=(-8, -6), textcoords="offset points", ha="right"
    )
    dot(right, (0, 0), r"$O$", (-9, -4), ha="right")
    bare(left, "Tire tracks")
    bare(right, "Cluster")
    right.legend(
        [
            Line2D([], [], color=BLUE, lw=2.4),
            Line2D([], [], color=INK, ls="--"),
            SWEEP,
            CLUSTER,
        ],
        ["Rear-wheel track", "Front-wheel track", "Tangent sweep", "Tangent cluster"],
        loc="lower center",
    )
    check_scale(fig, [left, right])
    return fig


def tractrix():
    """Figure 8: a toy pulled along a line, and the quarter disk it clusters into."""
    d = m.TRACTRIX["d"]
    toy, child = m.tractrix(stop=6.0, n=DRAW)
    fig, (left, right) = panels(240, [5.1, 1.75])
    same_scale([left, right], [(-0.45, 4.65, -0.22, 1.2), (-0.35, 1.4, -1.2, 0.22)])
    left.add_patch(Polygon(np.vstack([toy, child[::-1]]), fc=BLUE, alpha=FILL, lw=0))
    left.axhline(0, color=GREY, lw=1)
    left.plot(*toy.T, color=BLUE, lw=2.4)
    pick = np.searchsorted(child[:, 0], np.linspace(0, 4.4, 16))
    segments(left, toy[pick], child[pick], BLUE)
    left.plot([0, 0], [0, d], color=INK, lw=2.2)
    dot(left, (0, d), "toy", (-8, -4), ha="right")
    dot(left, (0, 0), "child", (-8, -12), ha="right")
    left.annotate(
        "",
        (1.3, -0.12),
        (0.3, -0.12),
        arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1},
    )

    right.add_patch(Wedge((0, 0), d, -90, 0, fc=CLUSTER_FILL, ec=GREEN, lw=1.6))
    segments(right, np.zeros((len(pick), 2)), (child - toy)[pick], GREEN)
    dot(right, (0, 0), r"$O$", (-9, 3))
    right.text(0.5 * d, 0.05, r"$d$", ha="center", va="bottom")
    bare(left, "A toy on a string")
    bare(right, "Cluster")
    legend(
        fig,
        [SWEEP, CLUSTER],
        [r"Tangent sweep, $\pi d^2/4$", r"Tangent cluster, $\pi d^2/4$"],
        2,
    )
    check_scale(fig, [left, right])
    return fig


def hodograph():
    """Figure 9: velocity segments around a Kepler orbit, and the hodograph."""
    tau = m.KEPLER["tau"]
    position, velocity = m.kepler_orbit(DRAW)
    shown, arrows = m.kepler_orbit(24, equal_time=True)
    centre, radius = m.hodograph_circle()
    fig, (left, right) = panels(400, [2.65, 1.9])
    same_scale([left, right], [(-1.7, 0.95, -1.05, 1.2), (-0.95, 0.95, -1.3, 0.95)])
    outer = position + tau * velocity
    left.add_patch(ring_region(outer, position, fc=BLUE, alpha=FILL, lw=0))
    left.plot(*np.vstack([position, position[:1]]).T, color=BLUE, lw=2.4)
    arrow = {
        "arrowstyle": "-|>",
        "lw": 1,
        "mutation_scale": 9,
        "shrinkA": 0,
        "shrinkB": 0,
    }
    for p, v in zip(shown, tau * arrows):
        left.annotate("", p + v, p, arrowprops=arrow | {"color": BLUE})
        right.annotate("", v, (0, 0), arrowprops=arrow | {"color": GREEN})
    dot(left, (0, 0), "Sun", (0, -15))
    right.add_patch(
        Circle(tau * centre, tau * radius, fc=CLUSTER_FILL, ec=GREEN, lw=1.6)
    )
    right.plot(0, 0, "o", color=INK, ms=4.5, zorder=6)
    right.plot(*(tau * centre), "+", color=INK, ms=9, mew=1.6, zorder=6)
    bare(left, "Orbit")
    bare(right, "Hodograph")
    right.legend(
        [
            Line2D([], [], color=BLUE, lw=2.4),
            SWEEP,
            CLUSTER,
            Line2D([], [], color=INK, ls="", marker="o", ms=4.5),
            Line2D([], [], color=INK, ls="", marker="+", ms=9, mew=1.6),
        ],
        [
            "Orbit",
            "Tangent sweep",
            "Tangent cluster",
            "Common origin",
            "Centre of the circle",
        ],
        loc="lower center",
    )
    check_scale(fig, [left, right])
    return fig


FIGURES = {
    "tangent_sweeps": tangent_sweeps,
    "subtangent": subtangent,
    "exponential": exponential,
    "parabola": parabola,
    "cycloid": cycloid,
    "bicycle": bicycle,
    "tractrix": tractrix,
    "hodograph": hodograph,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=IMAGE_DIR)
    parser.add_argument("--preview-dir", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.preview_dir:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
    for name, draw in FIGURES.items():
        fig = draw()
        destination = args.output_dir / f"{name}.svg"
        fig.savefig(destination, metadata={"Date": None})
        if args.preview_dir:
            fig.savefig(args.preview_dir / f"{name}.png", dpi=192)
        plt.close(fig)
        print(destination)


if __name__ == "__main__":
    main()

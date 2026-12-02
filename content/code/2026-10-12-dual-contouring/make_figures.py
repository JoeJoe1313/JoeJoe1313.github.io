"""Generate the article's SVG figures and self-contained interactive meshes.

Requires numpy, matplotlib, plotly. Run from any working directory.
Optional: --preview-dir DIR also writes PNG previews.

Every figure is 760 px wide, the width it is shown at, so its text keeps the
size set here. One color has one meaning in every figure:
blue = Hermite data, green = tangent constraints, orange = Dual Contouring
output, purple = a simpler alternative, dashed ink = the exact shape.
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import plotly.graph_objects as go
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon, Rectangle
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection

from dual_contouring import (
    CIRCLES,
    CIRCLES_GRID,
    CUBE,
    GRID,
    SQUARE,
    box_corners,
    box_field,
    circles_field,
    contour,
    incident_cells,
    qef_vertex,
    sphere_field,
    sphere_gradient,
)

HERE = Path(__file__).resolve().parent
IMAGE_DIR = HERE.parents[1] / "images" / HERE.name
BLUE, GREEN, ORANGE, PURPLE = "#2476aa", "#25836c", "#d17735", "#6a5fc1"
INK, GRID_LINE, CELL_EDGE = "#253b50", "#dce2e8", "#9aa8b5"
INSIDE, ACTIVE, MESH = "#e6eff6", "#f6e3d3", "#f2b48a"
WIDTH = 760 / 96  # inches: 760 px in a browser, at 96 px per inch
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                     "text.color": INK, "axes.labelcolor": INK,
                     "axes.titleweight": "bold", "axes.titlesize": 12,
                     "legend.fontsize": 10.5, "legend.frameon": False,
                     "svg.hashsalt": "dual-contouring-article"})


def figure(height_px, **kwargs):
    return plt.figure(figsize=(WIDTH, height_px / 96), layout="constrained", **kwargs)


def axes2d(ax, limits, ticks=None):
    ax.set_aspect("equal")
    ax.set_xlim(*limits[:2])
    ax.set_ylim(*limits[2:] if len(limits) == 4 else limits)
    ax.spines[["top", "right"]].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID_LINE)
    ax.tick_params(color=GRID_LINE, labelcolor=INK)
    if ticks is not None:
        ax.set_xticks(ticks)
        ax.set_yticks(ticks)


def draw_grid(ax, grid):
    for value in grid:
        ax.axhline(value, color=GRID_LINE, lw=0.8, zorder=0)
        ax.axvline(value, color=GRID_LINE, lw=0.8, zorder=0)


def corner_signs(ax, field, grid, size=16):
    points = np.array([(x, y) for x in grid for y in grid])
    inside = np.array([field(p) < 0 for p in points])
    ax.scatter(*points[inside].T, s=size, c=INK, zorder=3)
    ax.scatter(*points[~inside].T, s=size, c="white", edgecolors=INK, linewidths=0.9, zorder=3)


def normals(ax, samples, length, lw=1.2):
    for point, normal in samples:
        ax.annotate("", point + length * normal, point,
                    arrowprops={"arrowstyle": "->", "color": BLUE, "lw": lw}, zorder=4)


def legend_below(fig, handles, ncol=3):
    fig.legend(handles=handles, loc="outside lower center", ncol=ncol,
               handlelength=1.8, columnspacing=1.6)


SIGN_HANDLES = [
    Line2D([], [], ls="", marker="o", ms=6, color=INK, label="Grid corner inside, $f<0$"),
    Line2D([], [], ls="", marker="o", ms=6, mfc="white", mec=INK, label="Grid corner outside, $f>0$"),
]
CROSSING = Line2D([], [], ls="", marker="o", ms=6, color=BLUE, label="Edge crossing")
NORMAL = Line2D([], [], ls="", marker=r"$\rightarrow$", ms=14, color=BLUE, label="Unit normal")
TANGENT = Line2D([], [], color=GREEN, lw=1.4, label="Tangent line")
EXACT = Line2D([], [], color=INK, ls="--", lw=1.3, label="Exact boundary")


def corner_figure():
    points = np.array([[0.25, 0.0], [1.0, 0.7]])
    unit = np.array([[-1.0, 0.0], [0.0, 1.0]])
    vertex = qef_vertex(points, unit)
    field = lambda p: max(0.25 - p[0], p[1] - 0.7)  # noqa: E731
    fig = figure(430)
    axes = fig.subplots(1, 2)
    for ax, title in zip(axes, ("Marching Squares", "Dual Contouring")):
        axes2d(ax, (-0.16, 1.18))
        ax.set_title(title)
        ax.add_patch(Polygon([(0.25, -0.16), (1.18, -0.16), (1.18, 0.7), (0.25, 0.7)],
                             color=INSIDE, lw=0, zorder=0))
        ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, ec=CELL_EDGE, lw=1.2))
        ax.plot([0.25, 0.25, 1.18], [-0.16, 0.7, 0.7], color=INK, ls="--", lw=1.3, zorder=2)
        corner_signs(ax, field, (0.0, 1.0), size=40)
        ax.scatter(*points.T, s=50, c=BLUE, zorder=5)
        ax.set_xticks([0, 0.25, 1])
        ax.set_yticks([0, 0.7, 1])
    axes[0].plot(*points.T, color=PURPLE, lw=2.6, zorder=4)
    axes[1].axvline(0.25, color=GREEN, lw=1.4, zorder=1)
    axes[1].axhline(0.7, color=GREEN, lw=1.4, zorder=1)
    normals(axes[1], zip(points, unit), 0.2, lw=1.8)
    axes[1].scatter(*vertex, marker="D", s=70, c=ORANGE, zorder=6)
    axes[1].annotate("(0.25, 0.7)", vertex, xytext=(10, 12), textcoords="offset points")
    legend_below(fig, [Patch(color=INSIDE, label="Inside, $f<0$"), EXACT, *SIGN_HANDLES,
                       CROSSING, NORMAL, TANGENT,
                       Line2D([], [], color=PURPLE, lw=2.6, label="Marching Squares segment"),
                       Line2D([], [], ls="", marker="D", ms=7, color=ORANGE, label="Cell vertex")])
    return fig


def flat_patch_figure():
    points = np.array([[3.0, 2.5], [4.0, 2.5]])
    unit = np.array([[0.0, 1.0], [0.0, 1.0]])
    world = np.linalg.lstsq(unit, np.einsum("ij,ij->i", unit, points), rcond=None)[0]
    anchored = qef_vertex(points, unit)
    fig = figure(330)
    ax = fig.subplots()
    axes2d(ax, (-0.4, 4.4, -0.3, 3.3))
    draw_grid(ax, np.arange(0, 5))
    ax.set_xticks(range(5))
    ax.set_yticks([0, 1, 2, 2.5, 3])
    ax.set_yticklabels(["0", "1", "2", "2.5", "3"])
    ax.add_patch(Rectangle((3, 2), 1, 1, color=ACTIVE, lw=0, zorder=0))
    ax.axhline(2.5, color=GREEN, lw=2.2, zorder=1)
    ax.scatter(*points.T, s=45, c=BLUE, zorder=5)
    normals(ax, zip(points, unit), 0.4, lw=1.6)
    ax.scatter(0, 0, marker="+", s=90, c=INK, zorder=5)
    ax.annotate("origin", (0, 0), xytext=(8, 6), textcoords="offset points")
    ax.plot([0, 0], [0, 2.5], color=PURPLE, ls=":", lw=1.5, zorder=2)
    ax.scatter(*world, marker="X", s=90, c=PURPLE, zorder=6)
    ax.scatter(*anchored, marker="D", s=70, c=ORANGE, zorder=6)
    handles = [Patch(color=ACTIVE, label="Active cell"), CROSSING, NORMAL,
               Line2D([], [], color=GREEN, lw=2.2, label="Every minimizer of $Q$"),
               Line2D([], [], ls="", marker="X", ms=9, color=PURPLE,
                      label="Minimum norm from the\norigin: (0, 2.5)"),
               Line2D([], [], ls="", marker="D", ms=7, color=ORANGE,
                      label="Closest to the centroid\nof the samples: (3.5, 2.5)")]
    fig.legend(handles=handles, loc="outside right center", labelspacing=1.0)
    return fig


def box_constraint_figure():
    unit = np.array([[1, 1], [1, 2]]) / np.sqrt([[2], [5]])
    points = np.array([[1, 1], [1, 0.5]])
    q = lambda x, y: (x + y - 2) ** 2 / 2 + (x + 2 * y - 2) ** 2 / 5  # noqa: E731
    best = qef_vertex(points, unit, [0, 0], [1, 1])
    fig = figure(360)
    ax = fig.subplots()
    axes2d(ax, (-0.95, 3.05, -1.0, 1.55))
    ax.set_xticks([0, 1, 2])
    ax.set_yticks([0, 9 / 13, 1])
    ax.set_yticklabels(["0", "9/13", "1"])
    ax.add_patch(Rectangle((0, 0), 1, 1, color=ACTIVE, lw=0, zorder=0))
    ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, ec=CELL_EDGE, lw=1.2, zorder=1))
    x, y = np.meshgrid(np.linspace(-1.5, 4, 600), np.linspace(-2, 2.5, 500))
    ax.contour(x, y, q(x, y), levels=[1 / 13], colors=ORANGE, linewidths=1.3, linestyles="--")
    s = np.linspace(-2, 5, 2)
    ax.plot(s, 2 - s, color=GREEN, lw=1.4)
    ax.plot(s, (2 - s) / 2, color=GREEN, lw=1.4)
    ax.scatter(2, 0, s=60, facecolors="white", edgecolors=INK, linewidths=1.4, zorder=6)
    ax.annotate("", (1.04, 0), (1.96, 0),
                arrowprops={"arrowstyle": "->", "color": PURPLE, "lw": 1.4, "ls": ":"})
    ax.scatter(1, 0, marker="X", s=90, c=PURPLE, zorder=6)
    ax.scatter(*best, marker="D", s=70, c=ORANGE, zorder=6)
    ax.text(0.45, 0.45, "cell", ha="center", va="center", fontsize=10)
    handles = [
        TANGENT,
        Line2D([], [], ls="", marker="o", ms=7, mfc="white", mec=INK,
               label="Unconstrained minimum\n(2, 0), $Q=0$"),
        Line2D([], [], ls="", marker="X", ms=9, color=PURPLE, label="Clamped into the cell\n(1, 0), $Q=0.7$"),
        Line2D([], [], ls="", marker="D", ms=7, color=ORANGE,
               label="Box-constrained minimum\n(1, 9/13), $Q=1/13$"),
        Line2D([], [], color=ORANGE, ls="--", lw=1.3, label="Level set $Q=1/13$,\nwhich touches the cell"),
    ]
    fig.legend(handles=handles, loc="outside right center", labelspacing=1.0)
    return fig


def edge_figure():
    fig = figure(420)
    ax = fig.add_subplot(projection="3d", computed_zorder=False)
    edges = set()
    for cx in (-1, 0):
        for cy in (-1, 0):
            corners = [(x, y, z) for x in (cx, cx + 1) for y in (cy, cy + 1) for z in (0, 1)]
            for a in corners:
                for b in corners:
                    if sum(u != v for u, v in zip(a, b)) == 1:
                        edges.add(tuple(sorted((a, b))))
    ax.add_collection3d(Line3DCollection([np.array(e) for e in sorted(edges)],
                                         colors="#b6c2cd", linewidths=0.9))
    quad = np.array([[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]])
    quad = np.column_stack([quad, .5 + .1 * quad[:, 0] - .05 * quad[:, 1]])
    ax.add_collection3d(Poly3DCollection([quad], facecolors=ORANGE, edgecolors=ORANGE,
                                         alpha=0.45, linewidths=2, zorder=2))
    ax.plot(*quad[[0, 2]].T, color=ORANGE, lw=1.2, ls="--", zorder=3)
    ax.plot([0, 0], [0, 0], [0, 1], color=INK, lw=3, zorder=4)
    ax.scatter([0], [0], [0.5], c=BLUE, s=45, depthshade=False, zorder=5)
    ax.scatter([0], [0], [0], c=INK, s=55, depthshade=False, zorder=5)
    ax.scatter([0], [0], [1], c="white", edgecolors=INK, s=55, depthshade=False, zorder=5)
    ax.scatter(*quad.T, c=ORANGE, s=45, depthshade=False, zorder=6)
    offsets = [(-0.12, -0.12, -0.08), (0.1, -0.1, -0.1), (0.1, 0.12, 0.05), (-0.12, 0.1, 0.06)]
    for k, (point, offset) in enumerate(zip(quad, offsets)):
        ax.text(*(point + offset), f"$v_{k}$", color=INK, fontsize=12, zorder=7)
    ax.set_box_aspect((2, 2, 1.15), zoom=1.3)
    ax.view_init(elev=24, azim=-60)
    ax.set_axis_off()
    handles = [*SIGN_HANDLES, Line2D([], [], color=INK, lw=3, label="Crossed grid edge"),
               CROSSING,
               Patch(facecolor=ORANGE, alpha=0.45, edgecolor=ORANGE, label="Quad of the four cell vertices"),
               Line2D([], [], color=ORANGE, ls="--", lw=1.2, label="Diagonal that splits it into triangles")]
    legend_below(fig, handles, ncol=2)
    return fig


def cell_samples(mesh, cell):
    return [mesh.samples[key] for key in mesh.samples
            if cell in incident_cells(key[0], tuple(key[1:]), 2)]


def circle_figure(mesh):
    theta = np.linspace(0, 2 * np.pi, 400)
    fig = figure(470)
    axes = fig.subplots(1, 2)
    for ax, title in zip(axes, ("1. Hermite data on the grid", "2. Cell vertices and segments")):
        axes2d(ax, (-3.15, 3.15), ticks=[-3, 0, 3])
        ax.set_title(title)
        draw_grid(ax, mesh.grid)
        ax.plot(2.5 * np.cos(theta), 2.5 * np.sin(theta), "--", color=INK, lw=1.2, zorder=2)
    for cell in mesh.cell_vertices:
        axes[0].add_patch(Rectangle(mesh.grid[list(cell)], 1, 1, color=ACTIVE, lw=0, zorder=0))
    corner_signs(axes[0], sphere_field, mesh.grid)
    positions = np.array([sample[0] for sample in mesh.samples.values()])
    axes[0].scatter(*positions.T, color=BLUE, s=22, zorder=4)
    normals(axes[0], mesh.samples.values(), 0.32)
    segments = [mesh.vertices[list(edge)] for edge in mesh.faces]
    axes[1].add_collection(LineCollection(segments, colors=ORANGE, linewidths=2, zorder=3))
    axes[1].scatter(*mesh.vertices.T, color=ORANGE, s=24, zorder=5)

    cell = (4, 4)  # the cell [1, 2] x [1, 2] of the grid -3, ..., 3
    vertex = mesh.vertices[mesh.cell_vertices[cell]]
    inset = axes[1].inset_axes([0.27, 0.27, 0.46, 0.46], xlim=(1.38, 2.1), ylim=(1.38, 2.1))
    inset.set_aspect("equal")
    inset.set_xticks([1.5, 2])
    inset.set_yticks([1.5, 2])
    inset.tick_params(labelsize=9, color=GRID_LINE)
    inset.axhline(2, color=CELL_EDGE, lw=1)
    inset.axvline(2, color=CELL_EDGE, lw=1)
    inset.plot(2.5 * np.cos(theta), 2.5 * np.sin(theta), "--", color=INK, lw=1.2)
    for point, normal in cell_samples(mesh, cell):
        direction = np.array([-normal[1], normal[0]])
        inset.plot(*np.array([point - 2 * direction, point + 2 * direction]).T, color=GREEN, lw=1.2)
        inset.scatter(*point, color=BLUE, s=30, zorder=4)
    inset.scatter(*vertex, color=ORANGE, marker="D", s=40, zorder=5)
    inset.annotate("(25/14, 25/14)", vertex, xytext=(1.41, 1.53), textcoords="data",
                   fontsize=9.5, arrowprops={"arrowstyle": "-", "color": INK, "lw": 0.8})
    for side in inset.spines.values():
        side.set_color(CELL_EDGE)
    axes[1].indicate_inset_zoom(inset, edgecolor=CELL_EDGE, alpha=1)
    handles = [*SIGN_HANDLES, Patch(color=ACTIVE, label="Active cell"), CROSSING, NORMAL,
               TANGENT, Line2D([], [], color=INK, ls="--", lw=1.3, label="Exact circle"),
               Line2D([], [], color=ORANGE, lw=2, marker="o", ms=5, label="Cell vertices and segments")]
    legend_below(fig, handles)
    return fig


def marching_squares(mesh):
    """Join the two crossings in each active cell: positions only, no normals."""
    segments = []
    for cell in mesh.cell_vertices:
        crossings = [point for point, _ in cell_samples(mesh, cell)]
        if len(crossings) != 2:
            raise ValueError("This figure expects two crossings per active cell")
        segments.append(crossings)
    return segments


def square_figure(mesh, corners):
    """The same crossings, joined two ways. Each panel enlarges the top corner."""
    positions = np.array([sample[0] for sample in mesh.samples.values()])
    outline = corners[[0, 1, 3, 2, 0]]  # box_corners lists them by sign, not in order
    top = outline[np.argmax(outline[:, 1])]
    dual = [mesh.vertices[list(edge)] for edge in mesh.faces]
    panels = (("Marching Squares", marching_squares(mesh), PURPLE, None),
              ("Dual Contouring", dual, ORANGE, mesh.vertices))

    def draw(ax, segments, color, vertices, size):
        ax.add_patch(Polygon(outline, color=INSIDE, lw=0, zorder=0))
        ax.plot(*outline.T, "--", color=INK, lw=1.2, zorder=2)
        ax.add_collection(LineCollection(segments, colors=color, linewidths=2, zorder=3))
        ax.scatter(*positions.T, color=BLUE, s=size, zorder=4)
        if vertices is not None:
            ax.scatter(*vertices.T, color=ORANGE, s=size, zorder=5)

    fig = figure(460)
    for ax, (title, segments, color, vertices) in zip(fig.subplots(1, 2), panels):
        axes2d(ax, (-3.15, 3.15), ticks=[-3, 0, 3])
        ax.set_title(title)
        draw_grid(ax, mesh.grid)
        draw(ax, segments, color, vertices, 20)
        zoom = ax.inset_axes([0.33, 0.3, 0.36, 0.36], xlim=top[0] + np.array([-0.4, 0.4]),
                             ylim=top[1] + np.array([-0.55, 0.25]))
        zoom.set_aspect("equal")
        zoom.set_xticks([])
        zoom.set_yticks([])
        draw(zoom, segments, color, vertices, 30)
        for side in zoom.spines.values():
            side.set_color(CELL_EDGE)
        ax.indicate_inset_zoom(zoom, edgecolor=CELL_EDGE, alpha=1)
    handles = [Patch(color=INSIDE, label="Inside, $f<0$"),
               Line2D([], [], color=INK, ls="--", lw=1.3, label="Exact square"), CROSSING,
               Line2D([], [], color=PURPLE, lw=2, label="Marching Squares segments"),
               Line2D([], [], color=ORANGE, lw=2, marker="o", ms=5, label="Dual Contouring segments")]
    legend_below(fig, handles)
    return fig


def camera(elev, azim):
    elev, azim = np.radians(elev), np.radians(azim)
    return np.array([np.cos(elev) * np.cos(azim), np.cos(elev) * np.sin(azim), np.sin(elev)])


def shaded(polygons, base, view):
    """Flat shading: a light above and to the left of the viewer."""
    up = np.array([0.0, 0.0, 1.0])
    left = np.cross(up, view)
    light = view + 0.9 * up + 0.5 * left
    light /= np.linalg.norm(light)
    colors = []
    for polygon in polygons:
        normal = np.cross(polygon[2] - polygon[0], polygon[3] - polygon[1])
        length = np.linalg.norm(normal)
        brightness = 0.5 + 0.5 * max(0.0, normal @ light / length) if length else 0.5
        colors.append(np.clip(np.array(to_rgb(base)) * (0.45 + 0.65 * brightness), 0, 1))
    return colors


def mesh_axes(ax, mesh, view=(22, 35), base=MESH, limit=2.7, zoom=1.25):
    polygons = [mesh.vertices[list(face)] for face in mesh.faces]
    ax.add_collection3d(Poly3DCollection(polygons, facecolors=shaded(polygons, base, camera(*view)),
                                         edgecolors=INK, linewidths=0.5, zorder=1))
    ax.set(xlim=(-limit, limit), ylim=(-limit, limit), zlim=(-limit, limit))
    ax.set_box_aspect((1, 1, 1), zoom=zoom)
    ax.view_init(*view)
    ax.set_axis_off()


def sphere_figure(mesh):
    fig = plt.figure(figsize=(480 / 96, 420 / 96), layout="constrained")
    ax = fig.add_subplot(projection="3d")
    mesh_axes(ax, mesh, zoom=1.4)
    ax.set_title(f"{len(mesh.vertices)} cell vertices, {len(mesh.faces)} quads", pad=0)
    return fig


def cube_edges(half, rotation, center):
    corners = box_corners(half, rotation, center)
    pairs = [(a, b) for a in range(8) for b in range(a + 1, 8) if bin(a ^ b).count("1") == 1]
    return corners, pairs


def cube_figure(bounded, unbounded, view=(22, 35)):
    fig = figure(430)
    corners, pairs = cube_edges(*CUBE)
    look = camera(*view)
    half, rotation, center = CUBE
    # A corner or edge of the convex cube is visible if one of its faces faces the viewer.
    signs = np.array([[1 if (k >> (2 - axis)) & 1 else -1 for axis in range(3)] for k in range(8)])
    facing = {(axis, sign): (sign * rotation[:, axis]) @ look > 0 for axis in range(3) for sign in (-1, 1)}
    visible_corner = [any(facing[(axis, s[axis])] for axis in range(3)) for s in signs]
    titles = ("Vertices kept in their cells", "Unconstrained vertices")
    for k, (mesh, title) in enumerate(zip((bounded, unbounded), titles)):
        ax = fig.add_subplot(1, 2, k + 1, projection="3d", computed_zorder=False)
        mesh_axes(ax, mesh, view, limit=2.3)
        for a, b in pairs:
            axis = int(np.flatnonzero(signs[a] != signs[b])[0])
            shared = [i for i in range(3) if i != axis]
            if any(facing[(i, signs[a][i])] for i in shared):
                ax.plot(*corners[[a, b]].T, color=INK, ls=(0, (2, 2)), lw=1.0, zorder=2)
        ax.scatter(*corners[visible_corner].T, c=INK, s=22, depthshade=False, zorder=3)
        ax.set_title(title, pad=0)
    handles = [Patch(facecolor=MESH, edgecolor=INK, label="Dual Contouring quads"),
               Line2D([], [], color=INK, ls=(0, (2, 2)), lw=1.0, marker="o", ms=4,
                      label="Exact cube: edges and corners")]
    legend_below(fig, handles, ncol=2)
    return fig


def two_circles_figure(mesh, field):
    centers, radius = CIRCLES
    theta = np.linspace(0, 2 * np.pi, 300)
    degree = np.bincount(np.ravel(mesh.faces), minlength=len(mesh.vertices))
    shared = mesh.vertices[degree == 4]
    fig = figure(470)
    axes = fig.subplots(1, 2)
    for ax, title in zip(axes, ("Two separate circles", "One vertex per cell joins them")):
        axes2d(ax, (-3.65, 3.65), ticks=[-3.5, -0.5, 0.5, 3.5])
        ax.set_title(title)
        draw_grid(ax, mesh.grid)
        for center in centers:
            ax.plot(*(center[:, None] + radius * np.array([np.cos(theta), np.sin(theta)])),
                    "--", color=INK, lw=1.2, zorder=2)
        ax.add_patch(Rectangle((-0.5, -0.5), 1, 1, fill=False, ec=INK, lw=1.6, zorder=3))
    corner_signs(axes[0], field, mesh.grid)
    positions = np.array([sample[0] for sample in mesh.samples.values()])
    axes[0].scatter(*positions.T, color=BLUE, s=22, zorder=4)
    normals(axes[0], mesh.samples.values(), 0.32)
    segments = [mesh.vertices[list(edge)] for edge in mesh.faces]
    axes[1].add_collection(LineCollection(segments, colors=ORANGE, linewidths=2, zorder=3))
    axes[1].scatter(*mesh.vertices.T, color=ORANGE, s=24, zorder=5)
    axes[1].scatter(*shared.T, s=260, facecolors="none", edgecolors=INK, linewidths=1.4, zorder=6)
    axes[1].annotate("four segments\nmeet here", shared[0], xytext=(22, -44),
                     textcoords="offset points", fontsize=10.5)
    handles = [*SIGN_HANDLES, CROSSING, NORMAL,
               Line2D([], [], color=INK, ls="--", lw=1.3, label="Exact circles"),
               Line2D([], [], color=ORANGE, lw=2, marker="o", ms=5, label="Cell vertices and segments")]
    legend_below(fig, handles)
    return fig


def mesh_traces(mesh, name, color, visible):
    faces = np.array(mesh.faces)
    triangles = np.vstack([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]])
    surface = go.Mesh3d(x=mesh.vertices[:, 0], y=mesh.vertices[:, 1], z=mesh.vertices[:, 2],
                        i=triangles[:, 0], j=triangles[:, 1], k=triangles[:, 2], color=color,
                        flatshading=True, name=f"{name}: surface", showlegend=True,
                        hoverinfo="skip", visible=visible)
    edges = sorted({tuple(sorted((a, b))) for face in mesh.faces
                    for a, b in zip(face, face[1:] + face[:1])})
    lines = []
    for a, b in edges:
        lines.extend([mesh.vertices[a].tolist(), mesh.vertices[b].tolist(), [None] * 3])
    x, y, z = zip(*lines)
    wire = go.Scatter3d(x=x, y=y, z=z, mode="lines", name=f"{name}: quad edges",
                        line={"color": INK, "width": 3}, hoverinfo="skip", visible=visible)
    points = go.Scatter3d(x=mesh.vertices[:, 0], y=mesh.vertices[:, 1], z=mesh.vertices[:, 2],
                          mode="markers", name=f"{name}: cell vertices",
                          marker={"color": ORANGE, "size": 3},
                          visible="legendonly" if visible else False)
    return [surface, wire, points]


def write_interactive(sphere, bounded, unbounded):
    traces, groups = [], []
    for mesh, name, color in ((sphere, "Sphere", MESH), (bounded, "Cube in cells", MESH),
                              (unbounded, "Cube, unconstrained", MESH)):
        groups.append(len(traces))
        traces.extend(mesh_traces(mesh, name, color, visible=not traces))
    theta, phi = np.meshgrid(np.linspace(0, 2 * np.pi, 60), np.linspace(0, np.pi, 30))
    traces.append(go.Surface(x=2.5 * np.cos(theta) * np.sin(phi), y=2.5 * np.sin(theta) * np.sin(phi),
                             z=2.5 * np.cos(phi), opacity=0.3, colorscale=[[0, GREEN], [1, GREEN]],
                             showscale=False, name="Exact sphere", visible="legendonly",
                             showlegend=True, hoverinfo="skip"))
    corners, pairs = cube_edges(*CUBE)
    lines = []
    for a, b in pairs:
        lines.extend([corners[a].tolist(), corners[b].tolist(), [None] * 3])
    x, y, z = zip(*lines)
    traces.append(go.Scatter3d(x=x, y=y, z=z, mode="lines", name="Exact cube", visible=False,
                               line={"color": GREEN, "width": 5, "dash": "dash"}, hoverinfo="skip"))
    fig = go.Figure(traces)
    n = len(traces)

    def visibility(group, extra):
        shown = [False] * n
        start = groups[group]
        shown[start], shown[start + 1], shown[start + 2] = True, True, "legendonly"
        shown[extra] = "legendonly"
        return shown

    buttons = [{"label": "Sphere", "method": "update", "args": [{"visible": visibility(0, n - 2)}]},
               {"label": "Cube, vertices in cells", "method": "update",
                "args": [{"visible": visibility(1, n - 1)}]},
               {"label": "Cube, unconstrained", "method": "update",
                "args": [{"visible": visibility(2, n - 1)}]}]
    axis = {"range": [-3, 3], "nticks": 5}
    fig.update_layout(
        scene={"xaxis": axis, "yaxis": axis, "zaxis": axis, "aspectmode": "cube",
               "camera": {"eye": {"x": 1.5, "y": 1.5, "z": 1.1}}},
        updatemenus=[{"type": "buttons", "direction": "right", "buttons": buttons,
                      "x": 0, "xanchor": "left", "y": 1.0, "yanchor": "bottom", "showactive": True,
                      "pad": {"t": 0, "b": 6}}],
        margin={"l": 0, "r": 0, "t": 40, "b": 0},
        legend={"orientation": "h", "y": 0, "x": 0, "yanchor": "top"},
        font={"family": "Arial, sans-serif", "color": INK}, height=560)
    plot = fig.to_html(full_html=False, include_plotlyjs=True, div_id="dual-contouring-meshes",
                       config={"responsive": True, "displaylogo": False})
    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dual Contouring: Sphere and Cube Meshes</title>
<style>body{{margin:0;padding:12px 16px;font:15px/1.5 Arial,sans-serif;color:{INK};background:#fff}}
p{{margin:0 0 8px}}*{{box-sizing:border-box}}</style></head>
<body><p>Sphere: {len(sphere.vertices)} vertices, {len(sphere.faces)} quads. Cube: {len(bounded.vertices)} vertices,
{len(bounded.faces)} quads. Drag to rotate, scroll to zoom. Click a legend label to show the cell vertices
or the exact shape.</p>
{plot}</body></html>'''
    (HERE / "sphere_mesh.html").write_text(html)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview-dir", type=Path)
    args = parser.parse_args()
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    if args.preview_dir:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
    circle = contour(sphere_field, sphere_gradient, GRID, 2)
    sphere = contour(sphere_field, sphere_gradient, GRID, 3)
    square = contour(*box_field(*SQUARE), GRID, 2)
    cube = contour(*box_field(*CUBE), GRID, 3)
    cube_free = contour(*box_field(*CUBE), GRID, 3, bounded=False)
    circles_fields = circles_field(*CIRCLES)
    circles = contour(*circles_fields, CIRCLES_GRID, 2)
    figures = [("corner_fit", corner_figure()), ("flat_patch", flat_patch_figure()),
               ("box_constraint", box_constraint_figure()), ("edge_to_quad", edge_figure()),
               ("circle_pipeline", circle_figure(circle)),
               ("square_comparison", square_figure(square, box_corners(*SQUARE))),
               ("sphere_mesh", sphere_figure(sphere)), ("cube_bounds", cube_figure(cube, cube_free)),
               ("two_circles", two_circles_figure(circles, circles_fields[0]))]
    for name, fig in figures:
        fig.savefig(IMAGE_DIR / f"{name}.svg", metadata={"Date": None})
        if args.preview_dir:
            fig.savefig(args.preview_dir / f"{name}.png", dpi=192)
        plt.close(fig)
        print(IMAGE_DIR / f"{name}.svg")
    write_interactive(sphere, cube, cube_free)
    print(HERE / "sphere_mesh.html")


if __name__ == "__main__":
    main()

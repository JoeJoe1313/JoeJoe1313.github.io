"""Claims made in content/articles/2026-10-12-dual-contouring.md."""

import importlib
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.claim

ROOT = Path(__file__).parents[4]
CODE = ROOT / "content/code/2026-10-12-dual-contouring"


@pytest.fixture
def dual_contouring(monkeypatch):
    monkeypatch.syspath_prepend(str(CODE))
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    return importlib.import_module("dual_contouring")


@pytest.fixture
def grid():
    return np.arange(-3.0, 4.0)


def test_circle_has_20_vertices_and_20_segments(dual_contouring, grid):
    mesh = dual_contouring.contour(
        dual_contouring.sphere_field, dual_contouring.sphere_gradient, grid, 2
    )

    assert (len(mesh.vertices), len(mesh.faces)) == (20, 20)


def test_sphere_has_128_vertices_126_quads_and_252_edges(dual_contouring, grid):
    mesh = dual_contouring.contour(
        dual_contouring.sphere_field, dual_contouring.sphere_gradient, grid, 3
    )
    edges = {
        frozenset(edge)
        for face in mesh.faces
        for edge in zip(face, face[1:] + face[:1])
    }

    assert (len(mesh.vertices), len(mesh.faces), len(edges)) == (128, 126, 252)


def test_circle_cell_vertex_is_25_over_14(dual_contouring):
    points = np.array([[1.5, 2], [2, 1.5]])

    vertex = dual_contouring.qef_vertex(points, points / 2.5)

    np.testing.assert_allclose(vertex, [25 / 14, 25 / 14])


def edge_uses(mesh):
    return Counter(
        frozenset(edge)
        for face in mesh.faces
        for edge in zip(face, face[1:] + face[:1])
    )


def corner_distances(mesh, corners):
    return np.array(
        [np.min(np.linalg.norm(mesh.vertices - corner, axis=1)) for corner in corners]
    )


@pytest.fixture
def cube(dual_contouring):
    dc = dual_contouring
    field = dc.box_field(*dc.CUBE)
    return {
        "bounded": dc.contour(*field, dc.GRID, 3),
        "unbounded": dc.contour(*field, dc.GRID, 3, bounded=False),
        "field": field[0],
        "corners": dc.box_corners(*dc.CUBE),
    }


def test_flat_patch_minimum_norm_is_above_the_origin_and_anchored_is_the_centroid(
    dual_contouring,
):
    points = np.array([[3.0, 2.5], [4.0, 2.5]])
    normals = np.array([[0.0, 1.0], [0.0, 1.0]])
    rhs = np.einsum("ij,ij->i", normals, points)

    world = np.linalg.lstsq(normals, rhs, rcond=None)[0]
    anchored = dual_contouring.qef_vertex(points, normals)

    np.testing.assert_allclose(world, [0, 2.5], atol=1e-12)
    np.testing.assert_allclose(anchored, [3.5, 2.5], atol=1e-12)


def test_square_has_20_segments_and_every_corner_exactly(dual_contouring):
    dc = dual_contouring

    mesh = dc.contour(*dc.box_field(*dc.SQUARE), dc.GRID, 2)

    assert (len(mesh.vertices), len(mesh.faces)) == (20, 20)
    assert np.all(corner_distances(mesh, dc.box_corners(*dc.SQUARE)) < 1e-9)


def test_cube_has_84_vertices_82_quads_and_euler_characteristic_2(cube):
    mesh = cube["bounded"]

    uses = edge_uses(mesh)

    assert (len(mesh.vertices), len(mesh.faces), len(uses)) == (84, 82, 164)
    assert set(uses.values()) == {2}


def test_cube_quads_do_not_depend_on_the_bounds(cube):
    assert cube["bounded"].faces == cube["unbounded"].faces


def test_cube_in_cells_keeps_4_of_8_corners_and_8_vertices_off_the_surface(cube):
    mesh = cube["bounded"]

    distances = corner_distances(mesh, cube["corners"])
    offsets = np.array([cube["field"](vertex) for vertex in mesh.vertices])

    assert np.sum(distances < 1e-9) == 4
    assert np.sum(np.abs(offsets) > 1e-9) == 8
    assert offsets.min() == pytest.approx(-0.115, abs=5e-4)


def test_unconstrained_cube_has_every_corner_and_28_vertices_outside_cells(cube):
    mesh = cube["unbounded"]
    grid = mesh.grid

    distances = corner_distances(mesh, cube["corners"])
    offsets = np.array([cube["field"](vertex) for vertex in mesh.vertices])
    outside = sum(
        np.any(mesh.vertices[index] < grid[list(cell)] - 1e-9)
        or np.any(mesh.vertices[index] > grid[np.asarray(cell) + 1] + 1e-9)
        for cell, index in mesh.cell_vertices.items()
    )

    assert np.all(distances < 1e-9)
    assert np.all(np.abs(offsets) < 1e-9)
    assert outside == 28


def test_each_cut_corner_is_seen_fully_only_by_a_neighboring_cell(
    dual_contouring, cube
):
    dc = dual_contouring
    mesh = cube["bounded"]
    samples = {}
    for key, sample in mesh.samples.items():
        for cell in dc.incident_cells(key[0], tuple(key[1:]), 3):
            samples.setdefault(cell, []).append(sample)

    def faces_seen(cell):
        return len({tuple(np.round(n, 9)) for _, n in samples.get(cell, [])})

    cut = corner_distances(mesh, cube["corners"]) > 1e-9
    assert cut.sum() == 4
    for corner in cube["corners"][cut]:
        home = tuple(np.floor(corner - dc.GRID[0]).astype(int))
        finders = [
            cell
            for cell in samples
            if faces_seen(cell) == 3
            and np.allclose(dc.qef_vertex(*zip(*samples[cell])), corner)
        ]

        assert faces_seen(home) in (0, 2)
        assert len(finders) == 1 and finders[0] != home


def test_other_cube_rotation_has_two_edges_shared_by_four_quads(dual_contouring):
    dc = dual_contouring
    rotated = (1.6, dc.rotation(0.3, -0.4, 0.5), np.zeros(3))
    field, gradient = dc.box_field(*rotated)

    mesh = dc.contour(field, gradient, dc.GRID, 3)
    shared = [edge for edge, count in edge_uses(mesh).items() if count == 4]
    cells = {index: cell for cell, index in mesh.cell_vertices.items()}

    assert len(shared) == 2
    for edge in shared:
        a, b = (np.array(cells[index]) for index in edge)
        axis = int(np.flatnonzero(a != b)[0])
        u, v = (k for k in range(3) if k != axis)
        corner = a.copy()
        corner[axis] = max(a[axis], b[axis])
        signs = []
        for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
            point = corner.copy()
            point[u] += du
            point[v] += dv
            signs.append(field(dc.GRID[point]) < 0)
        assert signs in ([True, False, True, False], [False, True, False, True])


def test_two_circles_meet_at_one_vertex_with_four_segments(dual_contouring):
    dc = dual_contouring

    mesh = dc.contour(*dc.circles_field(*dc.CIRCLES), dc.CIRCLES_GRID, 2)
    degree = Counter(np.bincount(np.ravel(mesh.faces)))

    assert (len(mesh.vertices), len(mesh.faces)) == (23, 24)
    assert degree == {2: 22, 4: 1}


def test_running_the_implementation_prints_the_sizes_in_the_article():
    result = subprocess.run(
        [sys.executable, str(CODE.relative_to(ROOT) / "dual_contouring.py")],
        cwd=ROOT,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "Circle: 20 vertices, 20 segments",
        "Sphere: 128 vertices, 126 quads",
        "Square: 20 vertices, 20 segments",
        "Cube, bounded: 84 vertices, 82 quads",
        "Cube, unbounded: 84 vertices, 82 quads",
        "Two circles: 23 vertices, 24 segments",
    ]


def test_published_checks_pass_when_run_as_the_article_says():
    result = subprocess.run(
        [sys.executable, str(CODE.relative_to(ROOT) / "test_dual_contouring.py")],
        cwd=ROOT,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr

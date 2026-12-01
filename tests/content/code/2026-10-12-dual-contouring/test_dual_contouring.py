"""Claims made in content/articles/2026-10-12-dual-contouring.md."""

import importlib
import os
import subprocess
import sys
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


def test_published_checks_pass_when_run_as_the_article_says():
    result = subprocess.run(
        [sys.executable, str(CODE.relative_to(ROOT) / "test_dual_contouring.py")],
        cwd=ROOT,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr

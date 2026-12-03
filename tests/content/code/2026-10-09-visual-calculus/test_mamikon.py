"""Claims made in content/articles/2026-10-09-visual-calculus.md."""

import importlib
import re
import sys
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.claim

ROOT = Path(__file__).parents[4]
CODE = ROOT / "content/code/2026-10-09-visual-calculus"
EXAMPLES = [
    "ring",
    "triangle",
    "ellipse",
    "exponential",
    "parabola",
    "cycloid",
    "bicycle",
    "tractrix",
    "hodograph",
]


@pytest.fixture(scope="module")
def mamikon():
    sys.path.insert(0, str(CODE))
    dont_write_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        yield importlib.import_module("mamikon")
    finally:
        sys.dont_write_bytecode = dont_write_bytecode
        sys.path.remove(str(CODE))
        sys.modules.pop("mamikon", None)


@pytest.fixture(scope="module")
def examples(mamikon):
    return mamikon.examples()


@pytest.mark.parametrize("name", EXAMPLES)
def test_sweep_and_cluster_have_the_closed_form_area(examples, name):
    sweep, cluster, exact = examples[name]

    assert (sweep, cluster) == pytest.approx((exact, exact), rel=1e-3)


def test_every_example_is_checked(examples):
    assert list(examples) == EXAMPLES


def test_ring_has_outer_radius_2_5_and_area_2_25_pi(mamikon):
    r, L = mamikon.RING["r"], mamikon.RING["L"]

    assert np.hypot(r, L) == pytest.approx(2.5)
    assert np.pi * L**2 == pytest.approx(2.25 * np.pi)


def test_interactive_figure_uses_the_ring_parameters(mamikon):
    page = (CODE / "annulus_segments.html").read_text()

    radius = float(re.search(r"const INNER_RADIUS = ([\d.]+);", page)[1])
    length = float(re.search(r"const TANGENT_LENGTH = ([\d.]+);", page)[1])

    assert (radius, length) == (mamikon.RING["r"], mamikon.RING["L"])


@pytest.mark.parametrize(
    "f, x, subtangent",
    [
        (lambda x: np.exp(x / 2), 0.7, 2.0),
        (lambda x: x**3, 1.5, 1.5 / 3),
        (lambda x: 1 / x, 1.5, -1.5),
    ],
    ids=["exponential-b", "power-x-over-n", "reciprocal-minus-x"],
)
def test_subtangent_table(f, x, subtangent):
    h = 1e-6
    slope = (f(x + h) - f(x - h)) / (2 * h)

    assert f(x) / slope == pytest.approx(subtangent, rel=1e-6)


def test_bicycle_frame_turns_monotonically_through_2_pi_over_3(mamikon):
    _, _, heading = mamikon.bicycle_tracks()

    assert np.all(np.diff(heading) >= 0)
    assert heading[-1] - heading[0] == pytest.approx(2 * np.pi / 3)


def test_front_wheel_stays_one_wheelbase_ahead(mamikon):
    rear, front, _ = mamikon.bicycle_tracks()

    np.testing.assert_allclose(np.linalg.norm(front - rear, axis=1), 1.0)


def test_tractrix_string_has_constant_length_and_is_tangent(mamikon):
    toy, child = mamikon.tractrix()
    string = child - toy
    direction = np.gradient(toy, axis=0)
    cross = string[:, 0] * direction[:, 1] - string[:, 1] * direction[:, 0]

    np.testing.assert_allclose(np.linalg.norm(string, axis=1), 1.0)
    np.testing.assert_allclose(cross[1:-1], 0, atol=1e-5)


def test_hodograph_is_a_circle_of_radius_mean_speed_off_the_origin(mamikon):
    _, velocity = mamikon.kepler_orbit(500, equal_time=True)
    centre, radius = mamikon.hodograph_circle()
    e = mamikon.KEPLER["e"]
    speeds = np.linalg.norm(velocity, axis=1)

    np.testing.assert_allclose(np.linalg.norm(velocity - centre, axis=1), radius)
    assert radius == pytest.approx((speeds.max() + speeds.min()) / 2, rel=1e-4)
    assert np.linalg.norm(centre) == pytest.approx(e * radius)


def test_kepler_velocity_is_tangent_to_the_orbit(mamikon):
    position, velocity = mamikon.kepler_orbit(2000)
    direction = np.gradient(position, axis=0)
    cross = velocity[:, 0] * direction[:, 1] - velocity[:, 1] * direction[:, 0]

    np.testing.assert_allclose(cross[1:-1], 0, atol=1e-4)

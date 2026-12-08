"""Claims made in content/articles/2026-12-08-lissajous-curves.md."""

import importlib
import sys
from math import gcd
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.claim

ROOT = Path(__file__).parents[4]
CODE = ROOT / "content/code/2026-12-08-lissajous-curves"


@pytest.fixture(scope="module")
def m():
    sys.path.insert(0, str(CODE))
    dont_write_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        yield importlib.import_module("lissajous")
    finally:
        sys.dont_write_bytecode = dont_write_bytecode
        sys.path.remove(str(CODE))
        sys.modules.pop("lissajous", None)


# The frequency ratio and the touches


@pytest.mark.parametrize("a, b", [(1, 1), (1, 2), (2, 3), (3, 2), (5, 4), (5, 6)])
def test_curve_touches_vertical_sides_a_times_and_horizontal_sides_b_times(m, a, b):
    t = m.period_samples(400_000)
    points = m.lissajous(a, b, m.open_phase(a, b), t)

    def count_peaks(values):
        v = np.abs(values)
        peak = (v > np.roll(v, 1)) & (v >= np.roll(v, -1)) & (v > 1 - 1e-6)
        return int(peak.sum())

    assert count_peaks(points[:, 0]) == 2 * a
    assert count_peaks(points[:, 1]) == 2 * b


def test_irrational_curve_does_not_close(m):
    a, b, delta = m.IRRATIONAL.values()
    start = m.lissajous(a, b, delta, [0.0])[0]
    later = m.lissajous(a, b, delta, np.linspace(1, 200 * np.pi, 200_001))

    assert np.min(np.linalg.norm(later - start, axis=1)) > 1e-4


# Collapsing phases


def test_three_two_collapses_at_pi_over_4_and_3_pi_over_4(m):
    phases = m.degenerate_phases(3, 2)

    np.testing.assert_allclose(phases % np.pi, [np.pi / 4, 3 * np.pi / 4] * 2)


@pytest.mark.parametrize("a, b", [(1, 1), (3, 2), (5, 4), (1, 5), (2, 3), (5, 6)])
def test_curve_reaches_a_corner_exactly_at_collapsing_phases(m, a, b):
    t = m.period_samples(200_001, start=0.0)

    hits = [
        m.corner_distance(m.lissajous(a, b, d, t)) for d in m.degenerate_phases(a, b)
    ]
    miss = m.corner_distance(m.lissajous(a, b, m.open_phase(a, b), t))

    assert max(hits) < 1e-8
    assert miss > 1e-2


@pytest.mark.parametrize("a, b", [(1, 1), (3, 2), (5, 4), (1, 5), (2, 3), (5, 6)])
def test_collapsing_phases_are_b_per_pi_spaced_pi_over_b(m, a, b):
    phases = m.degenerate_phases(a, b)

    np.testing.assert_allclose(np.diff(phases), np.pi / b)
    assert len(phases) == 2 * b


@pytest.mark.parametrize("a, b", [(1, 1), (3, 1), (3, 5), (1, 2), (2, 1), (4, 3)])
def test_phase_zero_collapses_when_both_odd_and_half_pi_when_a_even(m, a, b):
    t = m.period_samples(200_001, start=0.0)

    zero = m.corner_distance(m.lissajous(a, b, 0.0, t)) < 1e-8
    half = m.corner_distance(m.lissajous(a, b, np.pi / 2, t)) < 1e-8

    assert zero == (a % 2 == 1 and b % 2 == 1)
    assert half == (a % 2 == 0)


def test_two_one_with_half_pi_is_a_parabola(m):
    x, y = m.lissajous(2, 1, np.pi / 2, np.linspace(0, 2 * np.pi, 1001)).T

    np.testing.assert_allclose(x, 1 - 2 * y**2, atol=1e-12)


# Crossings


@pytest.mark.parametrize(
    "a, b, delta",
    [(1, 2, 0.3), (3, 2, 0.0), (3, 2, 1.1), (5, 4, 0.3), (3, 4, 0.2), (5, 2, 0.9)],
)
def test_non_collapsed_curve_has_2ab_minus_a_minus_b_crossings(m, a, b, delta):
    points, _ = m.crossings(a, b, delta)

    assert len(points) == 2 * a * b - a - b


def test_three_two_crossings_split_four_and_three_by_time_gap(m):
    _, times = m.crossings(*m.CROSSINGS.values())

    family = sorted(m.crossing_family(3, 2, times).tolist())

    assert family == ["a"] * 4 + ["b"] * 3


def test_crossings_passed_pi_apart_lie_on_the_vertical_axis(m):
    points, times = m.crossings(*m.CROSSINGS.values())

    on_axis = points[m.crossing_family(3, 2, times) == "b"]

    np.testing.assert_allclose(on_axis[:, 0], 0, atol=1e-3)


@pytest.mark.parametrize("a, b", [(1, 5), (3, 2), (5, 4), (6, 5), (7, 4)])
def test_collapsed_arc_has_half_of_a_minus_1_times_b_minus_1_crossings(m, a, b):
    arc = m.chebyshev_curve(a, b, np.linspace(0, np.pi, 3001))

    points, _ = m.polyline_crossings(arc, closed=False)

    assert len(points) == (a - 1) * (b - 1) // 2


# Chebyshev polynomials


def test_chebyshev_polynomials_have_the_quoted_coefficients(m):
    x = np.linspace(-1, 1, 101)

    np.testing.assert_allclose(m.T(2, x), 2 * x**2 - 1, atol=1e-12)
    np.testing.assert_allclose(m.T(3, x), 4 * x**3 - 3 * x, atol=1e-12)
    np.testing.assert_allclose(m.T(4, x), 8 * x**4 - 8 * x**2 + 1, atol=1e-12)
    np.testing.assert_allclose(m.T(5, x), 16 * x**5 - 20 * x**3 + 5 * x, atol=1e-12)


@pytest.mark.parametrize("a, b", [(1, 5), (3, 2), (5, 4)])
def test_collapsed_curve_lies_on_tb_of_x_equals_ta_of_y(m, a, b):
    x, y = m.chebyshev_curve(a, b, np.linspace(0, np.pi, 501)).T

    np.testing.assert_allclose(m.T(b, x), m.T(a, y), atol=1e-12)


@pytest.mark.parametrize("b", [2, 3, 5])
def test_one_to_b_curve_with_its_collapsing_phase_is_the_graph_of_tb(m, b):
    delta = (b - 1) * np.pi / (2 * b)

    x, y = m.lissajous(1, b, delta, np.linspace(0, 2 * np.pi, 1001)).T

    np.testing.assert_allclose(y, m.T(b, x), atol=1e-12)
    assert np.min(np.abs(m.degenerate_phases(1, b) - delta)) < 1e-12


# Padua points


@pytest.mark.parametrize("n", [2, 3, 4, 5, 10])
def test_padua_points_count_crossings_and_boundary_points(m, n):
    samples, points = m.padua_points(n)
    curve = m.padua_curve(n, np.linspace(0, np.pi, 3001))
    crossings, _ = m.polyline_crossings(curve, closed=False)
    on_boundary = np.max(np.abs(points), axis=1) > 1 - 1e-12

    assert len(samples) == n * (n + 1) + 1
    assert len(points) == (n + 1) * (n + 2) // 2
    assert len(crossings) == n * (n - 1) // 2
    assert on_boundary.sum() == 2 * n + 1
    gaps = np.linalg.norm(points[None, :] - crossings[:, None], axis=2).min(axis=1)
    assert np.all(gaps < 1e-3)


def test_padua_interpolation_matrix_of_degree_5_has_condition_number_2_9(m):
    _, points = m.padua_points(5)

    matrix = m.padua_matrix(points, 5)

    assert matrix.shape == (21, 21)
    assert np.linalg.cond(matrix) == pytest.approx(2.9, abs=0.05)


def test_article_quotes_lebesgue_constants_for_degrees_5_10_20(m):
    assert m.LEBESGUE == [5, 10, 20]


@pytest.mark.parametrize("n, value", [(5, 4.95), (10, 6.88), (20, 9.20)])
def test_padua_lebesgue_constant(m, n, value):
    assert m.lebesgue_constant(n) == pytest.approx(value, abs=0.005)


# Lissajous knots


@pytest.mark.parametrize("name", ["5_2", "6_1", "square knot", "10_58"])
def test_knot_shadow_has_2_nx_ny_minus_nx_minus_ny_crossings(m, name):
    (nx, ny, _), phases = m.KNOTS[name]

    _, points, _, _, gap = m.shadow_crossings(*m.KNOTS[name], n=2000)

    assert len(points) == 2 * nx * ny - nx - ny
    assert gap.min() > 0.01


@pytest.mark.parametrize("name", ["5_2", "6_1", "square knot", "10_58"])
def test_knot_satisfies_the_coprime_and_phase_conditions(m, name):
    n, phi = m.KNOTS[name]
    pairs = [(0, 1), (1, 2), (2, 0)]

    for i, j in pairs:
        assert gcd(n[i], n[j]) == 1
        q = (n[i] * phi[j] - n[j] * phi[i]) / np.pi
        assert abs(q - round(q)) > 0.01


def test_knot_shadow_collapses_when_phase_quantity_is_a_multiple_of_pi(m):
    t = m.period_samples(200_001, start=0.0)
    shadow = m.lissajous_knot((3, 2, 7), (np.pi / 2, 0.0, 0.0), t)[:, :2]

    assert m.corner_distance(shadow) < 1e-8


@pytest.mark.parametrize("name", ["5_2", "6_1", "square knot", "10_58"])
def test_half_period_shift_is_a_symmetry_of_the_knot(m, name):
    n, phi = m.KNOTS[name]
    t = np.linspace(0, 2 * np.pi, 501)
    signs = np.array([(-1) ** k for k in n])

    shifted = m.lissajous_knot(n, phi, t + np.pi)

    np.testing.assert_allclose(shifted, m.lissajous_knot(n, phi, t) * signs, atol=1e-12)
    assert (signs == -1).sum() >= 2


@pytest.mark.parametrize("name", ["5_2", "6_1", "square knot", "10_58"])
def test_pd_code_uses_every_edge_twice(m, name):
    code = m.pd_code(*m.KNOTS[name], n=2000)

    labels = np.concatenate(code)

    assert np.all(np.bincount(labels) == 2)
    assert len(labels) == 2 * len(set(labels.tolist()))


# Spherical Lissajous curves


def test_spherical_curve_lies_on_the_unit_sphere(m):
    curve = m.spherical_lissajous(*m.SPHERE.values(), np.linspace(0, 2 * np.pi, 999))

    np.testing.assert_allclose(np.linalg.norm(curve, axis=1), 1)


@pytest.mark.parametrize("m1, m2", [(5, 4), (3, 4), (5, 6)])
def test_spherical_curve_has_m1_minus_1_times_m2_plus_2_self_intersections(m, m1, m2):
    double, poles = m.spherical_nodes(m1, m2, 0.0, n=3000)

    assert len(double) == m2 * (m1 - 1)
    assert len(poles) == 2


def test_figure_10_curve_has_18_self_intersections(m):
    double, poles = m.spherical_nodes(*m.SPHERE.values())

    assert (len(double), len(poles)) == (16, 2)


# Aerial search


def test_expected_distance_matches_a_midpoint_rule(m):
    g = (np.arange(400) + 0.5) / 400 - 0.5
    gx, gy = np.meshgrid(g, g)

    for x, y in [(0.0, 0.0), (0.3, -0.1), (0.5, 0.5), (-0.45, 0.2)]:
        direct = np.mean(np.hypot(gx - x, gy - y))
        assert m.expected_distance(x, y) == pytest.approx(direct, abs=2e-4)


def test_long_run_mean_distance_is_0_58605(m):
    assert m.arcsine_mean_distance() == pytest.approx(0.58605, abs=5e-6)


def time_average(m, r, end=4000 * np.pi, n=40_001):
    u = np.linspace(0, end, n)
    x, y = 0.5 * np.cos(r * u), -0.5 * np.cos(u)
    return np.mean([m.expected_distance(p, q) for p, q in zip(x, y)])


def test_searcher_with_ratio_0_779_averages_0_58605(m):
    assert time_average(m, m.SEARCH["irrational"]) == pytest.approx(0.58605, abs=5e-5)


def test_searcher_with_ratio_1_averages_0_5812(m):
    assert time_average(m, 1.0) == pytest.approx(0.5812, abs=5e-5)


@pytest.mark.parametrize("r", [0.779, 0.5, 1.0])
def test_mean_squared_distance_is_5_over_12(m, r):
    u = np.linspace(0, 4000 * np.pi, 400_001)
    x, y = 0.5 * np.cos(r * u), -0.5 * np.cos(u)

    assert np.mean(x**2 + y**2) + 1 / 6 == pytest.approx(5 / 12, abs=1e-5)


def test_searcher_from_a_corner_with_rational_ratio_collapses(m):
    u = np.linspace(0, 16 * np.pi, 400_001)
    path = np.column_stack([np.cos(0.75 * u), -np.cos(u)])

    assert m.corner_distance(path[1:]) < 1e-8


@pytest.mark.parametrize(
    "r, seen",
    [(0.75, 0.27), (0.779, 0.47), (0.5, 0.13), (1 / 3, 0.18), (1.0, 0.08)],
)
def test_fraction_seen_after_flying_10(m, r, seen):
    assert m.coverage(r) == pytest.approx(seen, abs=0.005)


def test_parallel_track_sees_60_percent(m):
    radius, length, grid = (m.SEARCH[k] for k in ("radius", "length", "grid"))
    path, flown = m.parallel_track(2 * radius, length, radius / 3)

    seen = np.mean(m.first_seen(path, flown, radius, grid) <= length)

    assert seen == pytest.approx(0.60, abs=0.005)


def test_four_out_of_five_ratios_see_between_40_and_52_percent(m):
    seen = np.array([m.coverage(r) for r in np.linspace(0.005, 1.0, 600)])

    assert np.mean((seen >= 0.40) & (seen <= 0.52)) == pytest.approx(0.8, abs=0.03)


# Agents


@pytest.mark.parametrize("a, b", [(3, 2), (5, 4)])
@pytest.mark.parametrize("count", range(2, 13))
def test_agents_meet_exactly_when_count_shares_a_factor(m, a, b, count):
    closest = m.closest_approach(a, b, np.pi / 2, count, samples=6000)

    assert (closest > 0.05) == m.collision_free(a, b, count)


def test_five_agents_on_three_two_stay_0_503_apart(m):
    assert m.closest_approach(3, 2, np.pi / 2, 5) == pytest.approx(0.503, abs=5e-4)


def test_size_bound_is_0_163_and_below_half_the_closest_approach(m):
    bound = m.size_bound(3, 2, 5)

    assert bound == pytest.approx(0.163, abs=5e-4)
    assert bound < m.closest_approach(3, 2, np.pi / 2, 5) / 2


@pytest.mark.parametrize("a, b, delta", [(3, 2, np.pi / 2), (5, 4, 0.4), (3, 4, 1.0)])
def test_a_plus_b_agents_lie_on_their_ellipse(m, a, b, delta):
    for t in (0.0, 0.23, 1.7):
        x, y = m.agents(a, b, delta, a + b, [t])[0].T
        eta = (a + b) * t + delta

        np.testing.assert_allclose(
            x**2 + 2 * x * y * np.cos(eta) + y**2, np.sin(eta) ** 2, atol=1e-12
        )


def test_ellipse_is_the_papers_equation_17(m):
    a, b = 3, 2
    for s in (0.0, 0.4, 2.1):
        x, y = m.agents(a, b, np.pi / 2, a + b, [s])[0].T

        np.testing.assert_allclose(
            y**2 + x**2 - 2 * x * y * np.sin((a + b) * s),
            np.cos((a + b) * s) ** 2,
            atol=1e-12,
        )

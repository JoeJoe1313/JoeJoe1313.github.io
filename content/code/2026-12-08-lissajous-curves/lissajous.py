"""Lissajous curves: the computations behind the Lissajous Curves article.

Every example in the article is defined here once, with NumPy only. The figure
script, lissajous_figures.py, draws these arrays, and the article's tests check
the numbers it quotes against them. Run this file to print those numbers.

The plane curve is x = sin(a t + delta), y = sin(b t), equation (1) of the
article, with both amplitudes 1 unless an example says otherwise.
"""

from math import gcd

import numpy as np
from numpy.polynomial import chebyshev

# Examples, in the order of the figures
TABLE = [(1, 1), (1, 2), (1, 3), (2, 3), (3, 2), (3, 4), (5, 4), (5, 6)]  # Figure 2
IRRATIONAL = {"a": (1 + 5**0.5) / 2, "b": 1.0, "delta": np.pi / 2}  # Figure 3
IRRATIONAL_TIMES = [2 * np.pi, 20 * np.pi, 80 * np.pi]
PHASES = {"a": 3, "b": 2, "deltas": np.pi / 16 * np.arange(5)}  # Figure 4
CROSSINGS = {"a": 3, "b": 2, "delta": 0.0}  # Figure 5: 7 crossings
CHEBYSHEV = [(1, 5), (3, 2), (5, 4)]  # Figure 6: x = cos(a t), y = cos(b t)
PADUA = [4, 5]  # Figure 7: degrees n
LEBESGUE = [5, 10, 20]  # degrees whose Lebesgue constants the article quotes
KNOTS = {  # Figures 8 and 9: (n_x, n_y, n_z), (phi_x, phi_y, phi_z)
    "5_2": ((3, 2, 7), (0.7, 0.2, 0.0)),
    "6_1": ((3, 2, 5), (1.5, 0.2, 0.0)),
    "square knot": ((3, 5, 7), (0.7, 1.0, 0.0)),
    "10_58": ((3, 4, 7), (0.1, 0.7, 0.0)),
}
SPHERE = {"m1": 5, "m2": 4, "alpha": 0.0}  # Figure 10
SEARCH = {  # Figure 11: unit square, searcher starting in a corner
    "radius": 0.03,  # of the circular footprint
    "length": 10.0,  # distance flown
    "grid": 200,  # target cells per side
    "rational": 0.75,
    "irrational": 0.779,  # the best ratio in Steckenrider et al. (2024)
}
AGENTS = {"a": 3, "b": 2, "delta": np.pi / 2, "N": range(2, 13)}  # Figure 12


def lissajous(a, b, delta, t):
    """Points of equation (1) at the times t, as an (n, 2) array."""
    t = np.asarray(t, dtype=float)
    return np.column_stack([np.sin(a * t + delta), np.sin(b * t)])


def period_samples(n, start=0.0123, period=2 * np.pi):
    """n times over one period. The odd start keeps samples off the crossings."""
    return start + np.linspace(0, period, n, endpoint=False)


def degenerate_phases(a, b):
    """Phases in [0, 2 pi) at which the curve with coprime a, b collapses.

    Both coordinates are at an extreme at the same time t0, so the curve runs
    into a corner and comes back the way it went: b t0 = pi/2 + m pi and
    a t0 + delta = pi/2 + j pi.
    """
    m, j = np.meshgrid(np.arange(2 * b), np.arange(2))
    phases = np.pi / 2 + j * np.pi - a * (2 * m + 1) * np.pi / (2 * b)
    return np.unique(np.round(phases % (2 * np.pi), 12))


def open_phase(a, b):
    """The phase halfway between two collapsing phases."""
    return np.pi / 2 - (a - 1) * np.pi / (2 * b)


def corner_distance(points):
    """How close a sampled curve in [-1, 1]^2 comes to a corner (0 = touches)."""
    return np.min(np.maximum(1 - np.abs(points[:, 0]), 1 - np.abs(points[:, 1])))


def polyline_crossings(points, closed=True, chunk=500):
    """Where a 2D polyline crosses itself.

    Returns the crossing points and, for each, the two positions along the
    polyline as fractional sample indices. Only segments that don't share a
    vertex are compared, and crossings found twice at a vertex are merged.
    """
    pts = np.asarray(points, dtype=float)
    ends = np.vstack([pts, pts[:1]]) if closed else pts
    start, step = ends[:-1], np.diff(ends, axis=0)
    n = len(start)
    found = []
    for i0 in range(0, n, chunk):
        i = np.arange(i0, min(i0 + chunk, n))[:, None]
        j = np.arange(n)[None, :]
        d_i, d_j = step[i[:, 0], None, :], step[None, :, :]
        r = start[None, :, :] - start[i[:, 0], None, :]
        den = d_i[..., 0] * d_j[..., 1] - d_i[..., 1] * d_j[..., 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            s = (r[..., 0] * d_j[..., 1] - r[..., 1] * d_j[..., 0]) / den
            u = (r[..., 0] * d_i[..., 1] - r[..., 1] * d_i[..., 0]) / den
        gap = np.abs(i - j)
        if closed:
            gap = np.minimum(gap, n - gap)
        hit = (j > i) & (gap > 1) & (np.abs(den) > 1e-15)
        hit &= (s >= 0) & (s < 1) & (u >= 0) & (u < 1)
        for k, m in zip(*np.nonzero(hit)):
            p = start[i0 + k] + s[k, m] * step[i0 + k]
            found.append((p, i0 + k + s[k, m], m + u[k, m]))
    points_out, positions = [], []
    for p, ti, tj in found:
        if all(np.hypot(*(p - q)) > 1e-6 for q in points_out):
            points_out.append(p)
            positions.append((ti, tj))
    return np.array(points_out).reshape(-1, 2), np.array(positions).reshape(-1, 2)


def crossings(a, b, delta, n=2400):
    """Crossings of the closed curve (1), with the two times of each."""
    t = period_samples(n)
    points, positions = polyline_crossings(lissajous(a, b, delta, t))
    times = t[0] + positions * (t[1] - t[0])
    return points, times


def crossing_family(a, b, times):
    """'a' if the two passes are 2 pi k / a apart, 'b' if 2 pi m / b apart."""
    gap = (times[:, 1] - times[:, 0]) % (2 * np.pi)

    def near(q):
        steps = gap * q / (2 * np.pi)
        return np.abs(steps - np.round(steps)) < 1e-3

    return np.where(near(a), "a", np.where(near(b), "b", "?"))


def touches(a, b, delta):
    """Distinct points where the curve touches a vertical and a horizontal side.

    x = +-1 when a t + delta = pi/2 + k pi, and y = +-1 when b t = pi/2 + k pi.
    """

    def distinct(times):
        out = []
        for p in lissajous(a, b, delta, times):
            if all(np.hypot(*(p - q)) > 1e-9 for q in out):
                out.append(p)
        return np.array(out).reshape(-1, 2)

    k = np.arange(2 * max(a, b) + 2)
    return distinct((np.pi / 2 + k * np.pi - delta) / a), distinct(
        (np.pi / 2 + k * np.pi) / b
    )


def chebyshev_curve(a, b, t):
    """The collapsed curve x = cos(a t), y = cos(b t); t in [0, pi] traces it once."""
    t = np.asarray(t, dtype=float)
    return np.column_stack([np.cos(a * t), np.cos(b * t)])


def T(n, x):
    """The Chebyshev polynomial of the first kind T_n at x."""
    return chebyshev.chebval(x, [0] * n + [1])


def padua_curve(n, t):
    """The generating curve of the Padua points of degree n, t in [0, pi]."""
    t = np.asarray(t, dtype=float)
    return np.column_stack([-np.cos((n + 1) * t), -np.cos(n * t)])


def padua_points(n):
    """The curve at t_k = k pi / (n (n + 1)), with repeated points removed."""
    samples = padua_curve(n, np.arange(n * (n + 1) + 1) * np.pi / (n * (n + 1)))
    out = []
    for p in samples:
        if all(np.hypot(*(p - q)) > 1e-9 for q in out):
            out.append(p)
    return samples, np.array(out)


def padua_matrix(points, n):
    """Interpolation matrix in the basis T_i(x) T_j(y), i + j <= n."""
    tx = chebyshev.chebvander(points[:, 0], n)
    ty = chebyshev.chebvander(points[:, 1], n)
    pairs = [(i, d - i) for d in range(n + 1) for i in range(d + 1)]
    return np.column_stack([tx[:, i] * ty[:, j] for i, j in pairs])


def lebesgue_constant(n, grid=401):
    """Largest sum of |Lagrange basis polynomials| on a grid, at the Padua points."""
    _, points = padua_points(n)
    inverse = np.linalg.inv(padua_matrix(points, n))
    xs = np.linspace(-1, 1, grid)
    x, y = (v.ravel() for v in np.meshgrid(xs, xs))
    best = 0.0
    for k in range(0, len(x), 20_000):
        block = np.column_stack([x[k : k + 20_000], y[k : k + 20_000]])
        basis = padua_matrix(block, n) @ inverse
        best = max(best, np.abs(basis).sum(axis=1).max())
    return best


def lissajous_knot(frequencies, phases, t):
    """x = cos(n_x t + phi_x), y = cos(n_y t + phi_y), z = cos(n_z t + phi_z)."""
    t = np.asarray(t, dtype=float)[:, None]
    return np.cos(np.asarray(frequencies) * t + np.asarray(phases))


def shadow_crossings(frequencies, phases, n=3000):
    """Crossings of the knot's shadow on the xy-plane, and which strand is over.

    Returns the curve, the crossing points, and for each crossing the sample
    positions of the over-strand and the under-strand, and the height gap.
    """
    t = period_samples(n)
    curve = lissajous_knot(frequencies, phases, t)
    points, positions = polyline_crossings(curve[:, :2])
    z = np.append(curve[:, 2], curve[0, 2])
    low = np.floor(positions).astype(int)
    heights = z[low] + (positions - low) * (z[low + 1] - z[low])
    over_first = heights[:, 0] > heights[:, 1]
    over = np.where(over_first, positions[:, 0], positions[:, 1])
    under = np.where(over_first, positions[:, 1], positions[:, 0])
    return curve, points, over, under, np.abs(heights[:, 0] - heights[:, 1])


def pd_code(frequencies, phases, n=3000):
    """A planar diagram code of the knot, read from its shadow on the xy-plane.

    The shadow's crossings, in order along the curve, cut it into 2c edges,
    numbered from 0. Each crossing lists the incoming under-edge first and then
    the other three counterclockwise, as SnapPy and KnotTheory expect.
    """
    curve, _, over, under, _ = shadow_crossings(frequencies, phases, n)
    events = sorted([(p, c, True) for c, p in enumerate(over)])
    events += [(p, c, False) for c, p in enumerate(under)]
    events.sort()
    m = len(events)
    seen = {}
    for k, (position, c, is_over) in enumerate(events):
        seen.setdefault(c, {})[is_over] = (k, position)
    shadow = np.vstack([curve[:, :2], curve[:1, :2]])

    def direction(position):
        k = int(position)
        return shadow[k + 1] - shadow[k]

    code = []
    for c in range(len(over)):
        (ku, pu), (ko, po) = seen[c][False], seen[c][True]
        du, do = direction(pu), direction(po)
        u_in, u_out, o_in, o_out = (ku - 1) % m, ku, (ko - 1) % m, ko
        turn = -du[0] * do[1] + du[1] * do[0]
        if turn > 0:  # the outgoing over-edge comes next, counterclockwise
            code.append((u_in, o_out, u_out, o_in))
        else:
            code.append((u_in, o_in, u_out, o_out))
    return code


def spherical_lissajous(m1, m2, alpha, t):
    """Erb's spherical Lissajous curve on the unit sphere."""
    t = np.asarray(t, dtype=float)
    phi = m1 * t - alpha * np.pi
    return np.column_stack(
        [np.sin(m2 * t) * np.cos(phi), np.sin(m2 * t) * np.sin(phi), np.cos(m2 * t)]
    )


def spherical_nodes(m1, m2, alpha, n=4000):
    """Self-intersections of the spherical curve: the double points and the poles.

    The curve is projected stereographically from a point of the sphere far from
    it, which keeps every crossing, and the crossings of the projected curve are
    mapped back. Several passes through a pole meet there and are merged.
    """
    curve = spherical_lissajous(m1, m2, alpha, period_samples(n, start=0.00137))
    rng = np.random.default_rng(0)
    candidates = rng.normal(size=(500, 3))
    candidates /= np.linalg.norm(candidates, axis=1, keepdims=True)
    gaps = [np.min(np.linalg.norm(curve - c, axis=1)) for c in candidates]
    c = candidates[int(np.argmax(gaps))]
    axis = np.cross(c, [0.0, 0.0, 1.0])
    k = np.array(
        [[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]]
    )
    rotation = np.eye(3) + k + k @ k * (1 - c[2]) / (axis @ axis)
    q = curve @ rotation.T
    plane, _ = polyline_crossings(q[:, :2] / (1 - q[:, 2:]))
    r2 = np.sum(plane**2, axis=1)
    back = np.column_stack([2 * plane / (1 + r2[:, None]), (r2 - 1) / (1 + r2)])
    nodes = back @ rotation
    polar = np.abs(np.abs(nodes[:, 2]) - 1) < 1e-3
    double = []
    for p in nodes[~polar]:
        if all(np.linalg.norm(p - q) > 1e-3 for q in double):
            double.append(p)
    poles = sorted({float(np.sign(z)) for z in nodes[polar, 2]})
    return np.array(double).reshape(-1, 3), np.array([[0, 0, s] for s in poles])


def corner_area(p, q):
    """Integral of the distance to the origin over the rectangle [0, p] x [0, q]."""
    if p <= 0 or q <= 0:
        return 0.0
    d = np.hypot(p, q)
    return (2 * p * q * d + p**3 * np.log((q + d) / p) + q**3 * np.log((p + d) / q)) / 6


def expected_distance(x, y):
    """Mean distance from (x, y) to a uniform target in [-1/2, 1/2]^2."""
    return sum(
        corner_area(0.5 + sx * x, 0.5 + sy * y) for sx in (1, -1) for sy in (1, -1)
    )


def arcsine_mean_distance(k=200):
    """Mean of expected_distance over x, y = cos(theta)/2 with theta uniform.

    The midpoint rule in theta is Gauss-Chebyshev quadrature for the arcsine
    density of the searcher's position.
    """
    c = 0.5 * np.cos((np.arange(k) + 0.5) * np.pi / k)
    return np.mean([expected_distance(x, y) for x in c for y in c])


def search_path(r, length, step, du=0.002):
    """The searcher X = cos(r u)/2, Y = -cos(u)/2 at constant speed, from (1/2, -1/2).

    Returns points spaced `step` apart along the path and the distance flown to
    each of them.
    """
    u = np.arange(0, 4 * length / (1 + r) + 20, du)
    x, y = 0.5 * np.cos(r * u), -0.5 * np.cos(u)
    flown = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    if flown[-1] < length:
        raise ValueError(f"path too short: {flown[-1]:.2f} < {length}")
    s = np.arange(0, length, step)
    return np.column_stack([np.interp(s, flown, x), np.interp(s, flown, y)]), s


def parallel_track(spacing, length, step):
    """Back-and-forth tracks `spacing` apart, from the bottom-left of the square."""
    corners, y, right = [], -0.5 + spacing / 2, True
    while y < 0.5:
        xs = (-0.5 + spacing / 2, 0.5 - spacing / 2)
        corners += [(xs[0], y), (xs[1], y)] if right else [(xs[1], y), (xs[0], y)]
        y, right = y + spacing, not right
    corners = np.array(corners)
    flown = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(corners, axis=0).T))])
    s = np.arange(0, min(length, flown[-1]), step)
    path = np.column_stack(
        [np.interp(s, flown, corners[:, 0]), np.interp(s, flown, corners[:, 1])]
    )
    return path, s


def first_seen(path, flown, radius, grid):
    """Distance flown until each cell of a grid x grid raster is within `radius`.

    Cells that are never seen get infinity. The mean over cells of the
    indicator (first_seen <= L) is the fraction of the square seen after L.
    """
    h = 1.0 / grid
    centres = (np.arange(grid) + 0.5) * h - 0.5
    reach = int(np.ceil(radius / h)) + 1
    offsets = np.arange(-reach, reach + 1)
    ox, oy = (v.ravel() for v in np.meshgrid(offsets, offsets))
    ix = np.floor((path[:, 0] + 0.5) / h).astype(int)[:, None] + ox
    iy = np.floor((path[:, 1] + 0.5) / h).astype(int)[:, None] + oy
    inside = (ix >= 0) & (ix < grid) & (iy >= 0) & (iy < grid)
    ix, iy = np.clip(ix, 0, grid - 1), np.clip(iy, 0, grid - 1)
    near = np.hypot(centres[ix] - path[:, :1], centres[iy] - path[:, 1:]) <= radius
    near &= inside
    first = np.full(grid * grid, np.inf)
    np.minimum.at(
        first, (iy * grid + ix)[near], np.broadcast_to(flown[:, None], ix.shape)[near]
    )
    return first.reshape(grid, grid)


def coverage(r, radius=SEARCH["radius"], length=SEARCH["length"], grid=None):
    """Fraction of the unit square seen by the Lissajous searcher with ratio r."""
    grid = grid or SEARCH["grid"]
    path, flown = search_path(r, length, radius / 3)
    return np.mean(first_seen(path, flown, radius, grid) <= length)


def agents(a, b, delta, count, t):
    """count agents on the curve (1), spaced 2 pi / count apart in time.

    Returns an array of shape (len(t), count, 2).
    """
    t = np.asarray(t, dtype=float)[:, None] + 2 * np.pi * np.arange(count) / count
    return np.stack([np.sin(a * t + delta), np.sin(b * t)], axis=-1)


def closest_approach(a, b, delta, count, samples=20_000, A=1.0, B=1.0):
    """Smallest distance between two of the agents over one period."""
    p = agents(a, b, delta, count, np.linspace(0, 2 * np.pi, samples, endpoint=False))
    p = p * np.array([A, B])
    best = np.inf
    for i in range(count):
        for j in range(i + 1, count):
            best = min(best, np.min(np.linalg.norm(p[:, i] - p[:, j], axis=1)))
    return best


def collision_free(a, b, count):
    """The condition derived in the article: count shares no factor with a or b."""
    return gcd(count, a) == 1 and gcd(count, b) == 1


def size_bound(a, b, count, A=1.0, B=1.0):
    """Borkar et al.'s bound on the agents' radius, for count = a + b agents."""
    return np.sin(np.pi / count) * A * B / np.sqrt(A**2 * a**2 + B**2 * b**2)


def formation_ellipse(a, b, delta, t, phi):
    """The 1:1 curve (sin(phi), sin(gamma - phi)) that a + b agents lie on."""
    gamma = (a + b) * t + delta
    phi = np.asarray(phi, dtype=float)
    return np.column_stack([np.sin(phi), np.sin(gamma - phi)])


def main():
    a, b, delta = CROSSINGS.values()
    points, times = crossings(a, b, delta)
    families = crossing_family(a, b, times)
    print(f"{a}:{b} crossings: {len(points)}, families {sorted(families)}")
    print(f"collapsing phases of 3:2 / pi: {degenerate_phases(3, 2) / np.pi}")
    for n in sorted(set(PADUA + LEBESGUE)):
        _, pad = padua_points(n)
        print(f"Padua n={n}: {len(pad)} points, Lebesgue {lebesgue_constant(n):.2f}")
    for name, (freq, phase) in KNOTS.items():
        _, pts, *_ = shadow_crossings(freq, phase)
        print(f"knot {name}: shadow crossings {len(pts)}")
    double, poles = spherical_nodes(*SPHERE.values())
    print(f"sphere {SPHERE}: {len(double)} double points, {len(poles)} poles")
    print(f"arcsine mean distance: {arcsine_mean_distance():.4f}")
    for r in (SEARCH["rational"], SEARCH["irrational"]):
        print(f"coverage r={r}: {coverage(r):.3f}")
    path, flown = parallel_track(2 * SEARCH["radius"], SEARCH["length"], 0.01)
    seen = first_seen(path, flown, SEARCH["radius"], SEARCH["grid"])
    print(f"coverage parallel track: {np.mean(seen <= SEARCH['length']):.3f}")
    a, b, delta, counts = AGENTS.values()
    for count in counts:
        print(f"{count} agents: closest {closest_approach(a, b, delta, count):.3f}")
    print(f"size bound for 5 agents: {size_bound(a, b, a + b):.3f}")


if __name__ == "__main__":
    main()

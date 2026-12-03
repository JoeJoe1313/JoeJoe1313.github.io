"""Tangent sweeps and tangent clusters for the Visual Calculus article.

Every example in the article is built here, with NumPy only, as two arrays:
the points of tangency and the free ends of the tangent segments. The figure
script draws these arrays, and the tests compare the areas they enclose.
Run this file to print the swept and cluster area of every example.
"""

import numpy as np

RING = {"r": 2.0, "L": 1.5}  # Figure 1: R = 2.5, area 2.25 pi
TRIANGLE = np.array([[0.0, 0.0], [3.2, 0.0], [1.0, 2.4]])
ELLIPSE = {"a": 1.9, "b": 1.0}
SWEEP_LENGTH = 1.0  # tangent length around the triangle and the ellipse
EXPONENTIAL = {"a": 1.0, "b": 1.0}
PARABOLA = {"a": 1.0}
CYCLOID = {"r": 1.0}
BICYCLE = {
    "d": 1.0,
    "turn": 2 * np.pi / 3,
    "start": -np.pi / 3,
    "straight": 1.0,
    "bend": 3.4,
}
TRACTRIX = {"d": 1.0}
KEPLER = {"e": 0.5, "tau": 0.5}  # semi-major axis 1 and GM = 1


def polygon_area(points):
    """Signed area of a closed polygon (shoelace formula), positive if CCW."""
    x, y = np.asarray(points).T
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def cluster_area(vectors):
    """Area of the fan from the origin to the tips of the translated segments."""
    v = np.asarray(vectors)
    return abs(0.5 * np.sum(v[:-1, 0] * v[1:, 1] - v[1:, 0] * v[:-1, 1]))


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def triangle_sweep(n=200):
    """Free end of a tangent segment carried once around the triangle.

    Along a side the segment slides on its own line; at a vertex it turns
    through the exterior angle. Returns the path and each vertex's angles.
    """
    L = SWEEP_LENGTH
    path, sectors = [], []
    for k, vertex in enumerate(TRIANGLE):
        before = unit(vertex - TRIANGLE[k - 1])
        after = unit(TRIANGLE[(k + 1) % 3] - vertex)
        start = np.arctan2(*before[::-1])
        cross = before[0] * after[1] - before[1] * after[0]
        turn = np.arctan2(cross, np.dot(before, after))
        angles = start + np.linspace(0, turn, n)
        path.append(vertex + L * np.column_stack([np.cos(angles), np.sin(angles)]))
        sectors.append((vertex, start, turn))
    return np.vstack(path), sectors


def ellipse_sweep(n=4000):
    """Points of tangency on the ellipse and the free ends, counterclockwise."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    a, b = ELLIPSE["a"], ELLIPSE["b"]
    curve = np.column_stack([a * np.cos(t), b * np.sin(t)])
    tangent = unit(np.column_stack([-a * np.sin(t), b * np.cos(t)]))
    return curve, curve + SWEEP_LENGTH * tangent


def exponential_sweep(left=-14.0, n=6000):
    """Tangents to y = exp(x/b), each cut off at the x-axis, at x - b."""
    a, b = EXPONENTIAL["a"], EXPONENTIAL["b"]
    t = np.linspace(left, a, n)
    curve = np.column_stack([t, np.exp(t / b)])
    foot = np.column_stack([t - b, np.zeros_like(t)])
    return curve, foot


def power_sweep(n_power=2, n=4000):
    """Tangents to y = x^n on [0, a], each cut off at the x-axis, at x - x/n."""
    a = PARABOLA["a"]
    t = np.linspace(0, a, n)
    curve = np.column_stack([t, t**n_power])
    foot = np.column_stack([t - t / n_power, np.zeros_like(t)])
    return curve, foot


def cycloid_sweep(n=4000):
    """Point P on the cycloid and the top Q of the rolling disk."""
    r = CYCLOID["r"]
    theta = np.linspace(0, 2 * np.pi, n)
    p = r * np.column_stack([theta - np.sin(theta), 1 - np.cos(theta)])
    q = r * np.column_stack([theta, 2 * np.ones_like(theta)])
    return p, q


def bicycle_tracks(n=3000):
    """Rear and front tracks of a bicycle that turns left through BICYCLE["turn"].

    The rear track's curvature is a raised-cosine bump between two straight
    runs, so its direction turns monotonically. The front wheel is always the
    wheelbase d ahead along the rear track's tangent.
    """
    d, turn = BICYCLE["d"], BICYCLE["turn"]
    straight, bend = BICYCLE["straight"], BICYCLE["bend"]
    s = np.linspace(0, 2 * straight + bend, n)
    u = np.clip((s - straight) / bend, 0, 1)
    heading = BICYCLE["start"] + turn * (u - np.sin(2 * np.pi * u) / (2 * np.pi))
    ds = np.diff(s, prepend=0)
    direction = np.column_stack([np.cos(heading), np.sin(heading)])
    mid = 0.5 * (direction + np.roll(direction, 1, axis=0))
    mid[0] = direction[0]
    rear = np.cumsum(mid * ds[:, None], axis=0)
    return rear, rear + d * direction, heading


def tractrix(stop=9.0, n=4000):
    """Toy (on the tractrix) and child (on the x-axis), string length d."""
    d = TRACTRIX["d"]
    u = np.linspace(0, stop, n)
    toy = d * np.column_stack([u - np.tanh(u), 1 / np.cosh(u)])
    child = np.column_stack([d * u, np.zeros_like(u)])
    return toy, child


def kepler_orbit(n=4000, equal_time=False):
    """Positions and velocities on an ellipse with the attracting focus at 0.

    Units: semi-major axis 1 and GM = 1, so the period is 2 pi. With
    equal_time, the n samples are equally spaced in time; otherwise they are
    equally spaced in the eccentric anomaly.
    """
    e = KEPLER["e"]
    b = np.sqrt(1 - e**2)
    if equal_time:
        mean = np.linspace(0, 2 * np.pi, n, endpoint=False)
        E = mean.copy()
        for _ in range(50):  # Newton's method for Kepler's equation
            E -= (E - e * np.sin(E) - mean) / (1 - e * np.cos(E))
    else:
        E = np.linspace(0, 2 * np.pi, n, endpoint=False)
    position = np.column_stack([np.cos(E) - e, b * np.sin(E)])
    rate = 1 / (1 - e * np.cos(E))
    velocity = np.column_stack([-np.sin(E), b * np.cos(E)]) * rate[:, None]
    return position, velocity


def hodograph_circle():
    """Centre and radius V of the velocity circle: V = (v_P + v_A) / 2."""
    e = KEPLER["e"]
    v_peri = np.sqrt((1 + e) / (1 - e))
    v_apo = np.sqrt((1 - e) / (1 + e))
    radius = (v_peri + v_apo) / 2
    return np.array([0.0, e * radius]), radius


def examples():
    """Swept area, cluster area, and closed form for every example."""
    rows = {}
    r, L = RING["r"], RING["L"]
    t = np.linspace(0, 2 * np.pi, 4000, endpoint=False)
    circle = r * np.column_stack([np.cos(t), np.sin(t)])
    tangent = np.column_stack([-np.sin(t), np.cos(t)])
    rows["ring"] = (
        polygon_area(circle + L * tangent) - polygon_area(circle),
        cluster_area(np.vstack([L * tangent, L * tangent[:1]])),
        np.pi * L**2,
    )

    path, sectors = triangle_sweep()
    rows["triangle"] = (
        polygon_area(path) - polygon_area(TRIANGLE),
        sum(SWEEP_LENGTH**2 * turn / 2 for _, _, turn in sectors),
        np.pi * SWEEP_LENGTH**2,
    )

    curve, free = ellipse_sweep()
    rows["ellipse"] = (
        polygon_area(free) - polygon_area(curve),
        cluster_area(np.vstack([free - curve, free[:1] - curve[:1]])),
        np.pi * SWEEP_LENGTH**2,
    )

    a, b = EXPONENTIAL["a"], EXPONENTIAL["b"]
    curve, foot = exponential_sweep()
    rows["exponential"] = (
        abs(polygon_area(np.vstack([curve, foot[::-1]]))),
        cluster_area(curve - foot),
        b * np.exp(a / b) / 2,
    )

    a = PARABOLA["a"]
    curve, foot = power_sweep()
    rows["parabola"] = (
        abs(polygon_area(np.vstack([curve, foot[::-1]]))),
        cluster_area(curve - foot),
        a * a**2 / 4 - (a**3 / 3) / 2,
    )

    r = CYCLOID["r"]
    p, q = cycloid_sweep()
    rows["cycloid"] = (
        abs(polygon_area(np.vstack([p, q[::-1]]))),
        cluster_area(p - q),
        np.pi * r**2,
    )

    d = BICYCLE["d"]
    rear, front, _ = bicycle_tracks()
    rows["bicycle"] = (
        abs(polygon_area(np.vstack([rear, front[::-1]]))),
        cluster_area(front - rear),
        d**2 * BICYCLE["turn"] / 2,
    )

    d = TRACTRIX["d"]
    toy, child = tractrix()
    rows["tractrix"] = (
        abs(polygon_area(np.vstack([toy, child[::-1]]))),
        cluster_area(child - toy),
        np.pi * d**2 / 4,
    )

    tau = KEPLER["tau"]
    position, velocity = kepler_orbit()
    tips = tau * velocity
    _, radius = hodograph_circle()
    rows["hodograph"] = (
        polygon_area(position + tips) - polygon_area(position),
        cluster_area(np.vstack([tips, tips[:1]])),
        np.pi * (tau * radius) ** 2,
    )
    return rows


if __name__ == "__main__":
    print(f"{'Example':<12} {'Sweep':>8} {'Cluster':>8} {'Exact':>8}")
    for name, (sweep, cluster, exact) in examples().items():
        print(f"{name:<12} {sweep:8.4f} {cluster:8.4f} {exact:8.4f}")

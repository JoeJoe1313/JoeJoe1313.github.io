---
Title: Lissajous Curves
Date: 2026-12-08 07:00
Category: Mathematics
Tags: mathematics, geometry, visualization, python
Slug: lissajous-curves
Status: published
---

[TOC]

Send one sine wave to the horizontal deflection of an oscilloscope and another to the vertical one, and the spot of light draws a **Lissajous curve** (/ˈlɪsəʒuː/), also called a Lissajous figure or a Bowditch curve. According to [Wikipedia](https://en.wikipedia.org/wiki/Lissajous_curve), Nathaniel Bowditch studied these curves in 1815, and Jules Antoine Lissajous investigated them in more detail in 1857. They are easy to draw and pleasant to look at, and they turn up in places one might not expect: in Chebyshev polynomials, in point sets for polynomial interpolation, in knot theory, on the sphere, and in the flight plans of search drones.

In this post we are going to build the curves from their equations and work out three facts about them: when they close, when they collapse into an arc, and where they cross themselves. Then we follow those three facts through Chebyshev polynomials and the Padua points, Lissajous knots, spherical Lissajous curves, aerial search patterns, and teams of drones patrolling along one curve.

# Two Perpendicular Oscillations

A Lissajous curve is traced by a point whose two coordinates oscillate harmonically, at right angles to each other:

$$\label{eq:1}
x(t) = A \sin(a t + \delta), \qquad y(t) = B \sin(b t), \tag{1}
$$

where $t$ is time, $A$ and $B$ are the amplitudes, $a$ and $b$ are the angular frequencies, and $\delta$ is the **phase**, the head start of the horizontal oscillation. Since $|x| \le A$ and $|y| \le B$, the curve stays inside the rectangle $[-A, A] \times [-B, B]$, and the amplitudes only stretch it to fit. Until we get to the applications, we take $A = B = 1$ and draw everything in the square $[-1, 1]^2$.

You can watch $\eqref{eq:1}$ at work in **Figure 1** below. Above the square, the horizontal oscillation $x(t)$ runs down toward the curve, and on the left, the vertical oscillation $y(t)$ runs toward it from the side. The dashed lines carry the two current values to the moving point. The sliders change the frequencies and the phase. The line under the controls counts what the figure draws, and we will come back to it, and to the agents, later in the post.

<figure style="margin: 1.5rem auto; max-width: 100%">
<iframe src="{static}/code/2026-12-08-lissajous-curves/lissajous_machine.html" title="Interactive figure: a Lissajous curve drawn by a horizontal and a vertical oscillation, with sliders for the frequencies, the phase, and the number of agents" loading="lazy" style="display: block; width: 100%; height: 600px; box-sizing: border-box; border: 1px solid #dce2e8; border-radius: 10px"></iframe>
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> A Lissajous curve and the two oscillations that draw it</figcaption>
</figure>

One phase is enough. If both coordinates have a phase, $x = \sin(at + \delta_x)$ and $y = \sin(bt + \delta_y)$, we can simply start the clock at a different moment. Substituting $t = s - \delta_y / b$ gives

$$
x = \sin\left(a s + \delta_x - \frac{a}{b}\delta_y\right), \qquad y = \sin(b s),
$$

which is $\eqref{eq:1}$ with $\delta = \delta_x - \frac{a}{b}\delta_y$. Shifting the time moves the point along the curve, but it doesn't change the curve. Cosines are covered as well, since $\cos\theta = \sin(\theta + \pi/2)$.

## Equal Frequencies: Ellipses

Let's start with $a = b = 1$, so that $x = \sin(t + \delta)$ and $y = \sin t$. The sine addition formula gives

$$
x = \sin t \cos\delta + \cos t \sin\delta = y\cos\delta + \cos t \sin\delta.
$$

If we move $y\cos\delta$ to the left and square both sides, using $\cos^2 t = 1 - y^2$, we get

$$
(x - y\cos\delta)^2 = (1 - y^2)\sin^2\delta,
$$

and after expanding the square and using $\cos^2\delta + \sin^2\delta = 1$,

$$
x^2 - 2xy\cos\delta + y^2 = \sin^2\delta.
$$

For $\sin\delta \ne 0$ this is an ellipse, and its shape depends on the phase alone. For $\delta = \pi/2$ it is the circle $x^2 + y^2 = 1$. For $\delta = 0$ or $\delta = \pi$ the right-hand side vanishes, and the ellipse flattens into the diagonal $y = x$ or $y = -x$. Setting $y = 0$ shows that the ellipse crosses the $x$-axis at $x = \pm|\sin\delta|$, and the sign of the $xy$ term shows which way it tilts, so the ellipse on the screen gives the phase difference between two signals of the same frequency, up to its sign.

## The Frequency Ratio

When the frequencies differ, we get figures like the ones in **Figure 2**. Only the ratio $a/b$ matters for the shape: replacing $t$ by $ct$ multiplies both frequencies by $c$, and changes only how fast the point moves. So when the ratio is rational, $a/b = p/q$ in lowest terms, we may take $a = p$ and $b = q$ to be coprime integers. Both coordinates then repeat after $t = 2\pi$, and the curve is **closed**.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/ratio_table.svg" width="760" height="410" class="zoomable" style="display: block; margin: 0 auto" alt="Eight closed Lissajous curves in a two-by-four grid, for the frequency ratios 1:1, 1:2, 1:3, 2:3, 3:2, 3:4, 5:4 and 5:6. The 1:1 curve is a circle and 1:2 is a figure eight. Small squares mark where each curve touches the sides of its square: a times on each vertical side and b times on each horizontal side."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 2.** Closed Lissajous curves for eight frequency ratios $a{:}b$</figcaption>
</figure>

There is a simple way to read the ratio off a figure. Over one period, the angle $at + \delta$ runs through an interval of length $2\pi a$, so $x(t) = \sin(at + \delta)$ reaches $1$ exactly $a$ times and $-1$ exactly $a$ times. The curve therefore touches each vertical side of the square $a$ times, and, in the same way, each horizontal side $b$ times. In **Figure 2**, the 3:2 curve touches the left and right sides three times each, and the top and bottom twice each. Each curve in the figure is drawn at the phase $\delta = \pi/2 - (a-1)\pi/(2b)$; we will see below why this particular phase.

If $a/b$ is irrational, the curve never closes. A period $\tau$ would need both $a\tau$ and $b\tau$ to be multiples of $2\pi$, and then $a/b = a\tau/(b\tau)$ would be rational. Instead, the curve comes arbitrarily close to every point of the square. The reason is that the pair of angles $(at + \delta, bt)$, taken modulo $2\pi$, moves along a line of irrational slope on a torus, and by Kronecker's theorem such a line comes arbitrarily close to every point of the torus. **Figure 3** shows the curve with $a/b$ equal to the golden ratio $(1+\sqrt{5})/2$, after longer and longer times. The dots mark where the point starts and where it is at the end of each time span.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/irrational_ratio.svg" width="760" height="300" class="zoomable" style="display: block; margin: 0 auto" alt="Three panels of the same curve with frequency ratio equal to the golden ratio, drawn for t up to 2 pi, 20 pi and 80 pi. After 2 pi the curve is an open loop; after 20 pi it is a tangle of loops; after 80 pi it covers the square almost evenly. Dots mark the start and the end point."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 3.** A curve with $a/b = (1+\sqrt{5})/2$ after longer and longer times</figcaption>
</figure>

A ratio that is close to a simple fraction behaves differently on a short time scale. Take $b = 2$ and $a = 3 + \varepsilon$ with a small $\varepsilon$. Then $x = \sin(3t + \varepsilon t + \delta)$ is the 3:2 curve whose phase $\delta + \varepsilon t$ slowly drifts, by $2\pi\varepsilon$ every period. The figure keeps its 3:2 shape but seems to turn, which is what irrational ratios look like on an oscilloscope. Tick **Let δ drift** in **Figure 1** to see it.

## The Phase: When the Curve Collapses

For a fixed ratio, the phase changes the shape. **Figure 4** shows the 3:2 curve as $\delta$ goes from $0$ to $\pi/4$. The loops narrow, and at $\delta = \pi/4$ the curve collapses into an arc. The point now travels from one corner of the square to the other and back along the same path.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/phase_collapse.svg" width="760" height="200" class="zoomable" style="display: block; margin: 0 auto" alt="Five panels of the 3:2 Lissajous curve for the phases 0, pi/16, pi/8, 3 pi/16 and pi/4. The loops close up as the phase grows, and at pi/4 the curve is a single arc with one crossing, running between two marked corners of the square."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 4.** The 3:2 curve collapses as $\delta$ reaches $\pi/4$</figcaption>
</figure>

When does this happen? A point that retraces its path turns around at some time $t_0$, so that $x(t_0 + u) = x(t_0 - u)$ and $y(t_0 + u) = y(t_0 - u)$ for every $u$. Differentiating at $u = 0$ shows that both velocities vanish at $t_0$. For a sine, a vanishing derivative means an extreme value, so $x(t_0) = \pm 1$ and $y(t_0) = \pm 1$: the point is at a corner of the square. Conversely, a sine is symmetric about each of its extremes, so if both coordinates reach an extreme at the same time $t_0$, the point comes back the way it went. **A Lissajous curve collapses into a back-and-forth arc exactly when it runs into a corner of its rectangle.**

The corner condition is $bt_0 = \pi/2 + m\pi$ and $at_0 + \delta = \pi/2 + j\pi$, for some integers $m$ and $j$. Eliminating $t_0$ gives the **collapsing phases**

$$\label{eq:2}
\delta = \frac{\pi}{2} - \frac{(2m + 1)\,a\pi}{2b} \pmod{\pi}. \tag{2}
$$

For 3:2, they are $\delta = \pi/4$ and $\delta = 3\pi/4$, modulo $\pi$. For the 1:1 ellipse, $\eqref{eq:2}$ gives $\delta = 0$ modulo $\pi$, which is the flattened diagonal we found above. Increasing $m$ by one changes $\delta$ by $a\pi/b$, and since $a$ and $b$ are coprime, these steps reach every multiple of $\pi/b$. So there are $b$ collapsing phases in every interval of length $\pi$, spaced $\pi/b$ apart. Halfway between two of them is the phase $\delta = \pi/2 - (a-1)\pi/(2b)$, which is the one used for every curve in **Figure 2**.

!!! note
    Two popular choices of phase collapse more often than one might expect. By $\eqref{eq:2}$, $\delta = 0$ collapses whenever $a$ and $b$ are both odd, and $\delta = \pi/2$ whenever $a$ is even. For example, $a = 2$, $b = 1$, $\delta = \pi/2$ is not a figure eight but the parabola $x = \cos 2t = 1 - 2\sin^2 t = 1 - 2y^2$.

## Where the Curve Crosses Itself

The 3:2 curve in **Figure 5** crosses itself seven times. Let's find all the crossings of a curve that doesn't collapse. A crossing is a pair of different times $t \ne s$, within one period, with $x(t) = x(s)$ and $y(t) = y(s)$. Two sines are equal when their angles differ by a multiple of $2\pi$, or add up to $\pi$ plus a multiple of $2\pi$:

$$
\sin u = \sin v \iff u - v \in 2\pi\mathbb{Z} \quad \text{or} \quad u + v \in \pi + 2\pi\mathbb{Z}.
$$

Applying this to both coordinates gives four combinations:

- **Both differences**: $a(t - s)$ and $b(t - s)$ are multiples of $2\pi$. Since $a$ and $b$ are coprime, so is $t - s$, and then $t = s$, which is not a crossing.
- **Both sums**: the two conditions fix only the sum $t + s$. If some sum $\sigma$ satisfies both, then every pair $t$, $\sigma - t$ lands on the same point, and the curve retraces itself. This is the collapsed case, which we have excluded.
- **Difference in $x$, sum in $y$**: $t - s = 2\pi k/a$ for some $k = 1, \dots, a - 1$, and $b(t + s) = \pi$ modulo $2\pi$.
- **Sum in $x$, difference in $y$**: $t - s = 2\pi k/b$ for some $k = 1, \dots, b - 1$, and $a(t + s) + 2\delta = \pi$ modulo $2\pi$.

So **the two passes through a crossing are a multiple of $2\pi/a$ or a multiple of $2\pi/b$ apart in time**. We can also count them. In the third case, once $k$ is chosen, $t = s + 2\pi k/a$, and the sum condition becomes $2bs = \pi - 2\pi bk/a$ modulo $2\pi$. That fixes $s$ up to multiples of $\pi/b$, which gives $2b$ values of $s$ in one period, and $2b(a-1)$ ordered pairs $(t, s)$ in all. The fourth case gives $2a(b-1)$ ordered pairs. No point is passed three times: two of its three pairs of passes would be of the same kind and share a time, and the other two passes would then be apart by a multiple of both $2\pi/a$ and $2\pi/b$, so they would coincide. Each crossing is therefore counted exactly twice, as $(t, s)$ and as $(s, t)$, and a curve that doesn't collapse has

$$\label{eq:3}
b(a-1) + a(b-1) = 2ab - a - b \tag{3}
$$

crossings. For 3:2, $\eqref{eq:3}$ gives $12 - 5 = 7$.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 420px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/crossings.svg" width="420" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="The 3:2 Lissajous curve with phase 0 and its seven crossings. Three crossings on the vertical axis are marked with diamonds: the point passes them pi apart in time. The other four are marked with circles: the point passes them 2 pi/3 or 4 pi/3 apart."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 5.** The crossings of the 3:2 curve with $\delta = 0$</figcaption>
</figure>

In **Figure 5**, the three crossings on the vertical axis are passed $\pi$ apart, a multiple of $2\pi/2$, and the other four are passed $2\pi/3$ or $4\pi/3$ apart. We can check this without the formula. The module [lissajous.py]({static}/code/2026-12-08-lissajous-curves/lissajous.py) samples the curve at 2400 times, finds where the polyline crosses itself, and sorts the crossings by the time between the two passes: `"a"` for a multiple of $2\pi/a$, and `"b"` for a multiple of $2\pi/b$.

```python
from lissajous import crossing_family, crossings

points, times = crossings(3, 2, 0.0)
print(len(points), sorted(crossing_family(3, 2, times).tolist()))
```

This prints

```
7 ['a', 'a', 'a', 'a', 'b', 'b', 'b']
```

The count agrees with $\eqref{eq:3}$ for every ratio we tried, for example 31 crossings for 5:4. We will need the time gaps between the passes when we put several drones on one curve.

# Lissajous Curves and Chebyshev Polynomials

The **Chebyshev polynomial** of the first kind $T_n$ is defined by

$$
T_n(\cos\theta) = \cos(n\theta).
$$

It is a polynomial because of the product-to-sum formula $\cos((n+1)\theta) + \cos((n-1)\theta) = 2\cos\theta\cos(n\theta)$, which we derived with Euler's formula in [Trigonometric Identities the Euler Way]({filename}/articles/2025-08-04-trigonometric-identities.md#product-to-sum-formulas). With $x = \cos\theta$ it reads

$$
T_{n+1}(x) = 2x\,T_n(x) - T_{n-1}(x),
$$

and starting from $T_0 = 1$ and $T_1 = x$, it gives $T_2 = 2x^2 - 1$, $T_3 = 4x^3 - 3x$, $T_4 = 8x^4 - 8x^2 + 1$, and $T_5 = 16x^5 - 20x^3 + 5x$.

Now take a collapsed Lissajous curve, and start the clock at the corner it runs into. Both coordinates are then at an extreme at $t = 0$, so they are cosines: after reflecting the square, if needed, $x = \cos(at)$ and $y = \cos(bt)$. Then

$$
T_b(x) = T_b(\cos at) = \cos(abt) = T_a(\cos bt) = T_a(y),
$$

so **a collapsed Lissajous curve lies on the algebraic curve $T_b(x) = T_a(y)$**. Writing $u = \cos t$ also gives it a polynomial parametrization, $x = T_a(u)$ and $y = T_b(u)$ with $u \in [-1, 1]$, traced once forward and once back as $t$ runs over a period. The converse holds inside the square: if $x = \cos u$ and $y = \cos v$ satisfy $\cos(bu) = \cos(av)$, then $bu = \pm av + 2\pi k$, and because $a$ and $b$ are coprime there is a time $t$ with $at = \pm u$ and $bt = \pm v$ modulo $2\pi$. So inside the square, the arc is the whole algebraic curve, and outside the square the algebraic curve goes on, as the three examples in **Figure 6** show.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/chebyshev_curves.svg" width="760" height="300" class="zoomable" style="display: block; margin: 0 auto" alt="Three collapsed Lissajous curves drawn over the Chebyshev curves they lie on. Left: x = cos t, y = cos 5t is the graph of T5, oscillating five times between minus one and one. Middle: the 3:2 arc lies on T2(x) = T3(y) and crosses itself once. Right: the 5:4 arc lies on T4(x) = T5(y) and crosses itself six times. Outside the square, each Chebyshev curve continues beyond the arc."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 6.** Collapsed Lissajous curves on the curves $T_b(x) = T_a(y)$</figcaption>
</figure>

The simplest case is $a = 1$. Then $x = \cos t$ and $y = \cos(bt)$, so $y = T_b(x)$: **the collapsed $1{:}b$ curve is the graph of the Chebyshev polynomial $T_b$** over $[-1, 1]$, traced back and forth, as on the left of **Figure 6**. In the form $\eqref{eq:1}$, this is $a = 1$ and $\delta = (b - 1)\pi/(2b)$, which is $\eqref{eq:2}$ with $m = 0$. The graph touches $y = \pm 1$ at $t = k\pi/b$, that is, at $x = \cos(k\pi/b)$ for $k = 0, \dots, b$. These are the **Chebyshev points**, a classic choice of nodes for interpolating functions of one variable.

How many times does a collapsed arc cross itself? We count on one pass, $t \in [0, \pi]$, with $x = \cos(at)$ and $y = \cos(bt)$. This time $\cos u = \cos v$ means that $u - v$ or $u + v$ is a multiple of $2\pi$, and as before, a crossing $s < t$ mixes a difference in one coordinate with a sum in the other. In both mixed cases, $t$ and $s$ come out as

$$
t = \pi\left(\frac{k}{a} + \frac{j}{b}\right), \qquad s = \pi\,\left|\frac{k}{a} - \frac{j}{b}\right|,
$$

for integers $k, j \ge 1$ with $k/a + j/b < 1$. The pairs $(k, j)$ with $1 \le k \le a - 1$ and $1 \le j \le b - 1$ fill a rectangle of $(a-1)(b-1)$ lattice points. The map $(k, j) \mapsto (a - k, b - j)$ swaps the points below the line $k/a + j/b = 1$ with those above it, and no point lies on the line, since $a$ and $b$ are coprime. So exactly half of them are below, and a collapsed arc has

$$\label{eq:4}
\frac{(a-1)(b-1)}{2} \tag{4}
$$

crossings: 0, 1 and 6 in **Figure 6**.

## Padua Points

Suppose we want to approximate a function $f(x, y)$ on the square $[-1, 1]^2$ by a polynomial of total degree at most $n$, by interpolation: the polynomial must equal $f$ at a set of points. Such a polynomial has one coefficient for each monomial $x^i y^j$ with $i + j \le n$, which is $(n+1)(n+2)/2$ coefficients. So we need exactly that many points, placed so that the interpolating polynomial always exists and is unique (the points are then called **unisolvent**), and so that it doesn't amplify errors in the data. The **Lebesgue constant** measures that amplification: it is the largest factor by which an error in the values of $f$ can grow in the interpolant.

The **Padua points** are a remarkably good answer. They are named after the University of Padua, where Caliari, De Marchi and Vianello [first described them in 2005](https://doi.org/10.1016/j.amc.2004.07.001). They are unisolvent, and their Lebesgue constant grows only like $O(\log^2 n)$, which is the minimal order of growth, as the same authors summarize in their [Padua2D paper](https://doi.org/10.1145/1391989.1391994). And their construction is a Lissajous curve. In [*Bivariate Lagrange interpolation at the Padua points: the generating curve approach*](https://doi.org/10.1016/j.jat.2006.03.008), Bos, Caliari, De Marchi, Vianello and Xu describe them with a **generating curve**, which for degree $n$ is

$$
\gamma(t) = \big({-\cos((n+1)t)},\ {-\cos(nt)}\big), \qquad t \in [0, \pi],
$$

which is a collapsed $(n+1){:}n$ curve, reflected through the origin. The Padua points are its values at the equally spaced times $t_k = k\pi/(n(n+1))$, for $k = 0, \dots, n(n+1)$, as in **Figure 7**.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/padua_points.svg" width="760" height="410" class="zoomable" style="display: block; margin: 0 auto" alt="Two panels of Padua points with their generating curves. Left, degree 4: a 5:4 arc with 6 crossings and 9 points on the boundary of the square, 15 points in all. Right, degree 5: a 6:5 arc with 10 crossings and 11 boundary points, 21 points in all. Crossings are filled circles and boundary points are open squares."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 7.** The Padua points of degree $n = 4$ and $n = 5$ on their generating curves</figcaption>
</figure>

With what we know about collapsed curves, we can see why there are exactly $(n+1)(n+2)/2$ of them. By $\eqref{eq:4}$ with $a = n + 1$ and $b = n$, the generating curve has $n(n-1)/2$ crossings, and the formula for their times shows that both passes through every crossing are sample times:

$$
\pi\left(\frac{k}{n+1} \pm \frac{j}{n}\right) = \frac{(kn \pm j(n+1))\,\pi}{n(n+1)}.
$$

The curve touches the vertical sides at $t = j\pi/(n+1)$ and the horizontal sides at $t = j\pi/n$, which are sample times too. That makes $n + 2$ and $n + 1$ boundary points, with the two ends $t = 0$ and $t = \pi$ counted in both, so $2n + 1$ boundary points in all. Two different samples can only land on the same point at a crossing, so the $n(n+1) + 1$ samples give

$$
n(n+1) + 1 - \frac{n(n-1)}{2} = \frac{(n+1)(n+2)}{2}
$$

distinct points. The crossings lie inside the square, so this is also the number of crossings plus boundary points, $n(n-1)/2 + 2n + 1$, and the Padua points are exactly the crossings of the generating curve together with the points where it touches the boundary. For $n = 5$, that is $10 + 11 = 21$ points.

We can check the claims about interpolation numerically. For $n = 5$, the module builds the $21 \times 21$ interpolation matrix in the basis $T_i(x)\,T_j(y)$ with $i + j \le 5$. Its condition number is 2.9, so it is far from singular. Measured on a $401 \times 401$ grid, the Lebesgue constant is 4.95 for $n = 5$, 6.88 for $n = 10$, and 9.20 for $n = 20$: the number of points grows elevenfold, from 21 to 231, while the Lebesgue constant doesn't even double.

# Lissajous Knots

Adding a third oscillation gives a curve in space,

$$
x = \cos(n_x t + \phi_x), \qquad y = \cos(n_y t + \phi_y), \qquad z = \cos(n_z t + \phi_z),
$$

with integer frequencies $n_x$, $n_y$ and $n_z$, so that it closes after $t = 2\pi$. Its shadows on the three coordinate planes are Lissajous curves. When the curve doesn't meet itself, it is a closed loop in space, a knot, and it is called a **Lissajous knot**. They were introduced by Bogle, Hearst, Jones and Stoilov in [*Lissajous knots*](https://doi.org/10.1142/S0218216594000095) (1994), and [Wikipedia](https://en.wikipedia.org/wiki/Lissajous_knot) gives their two conditions: the three frequencies are pairwise coprime, and none of

$$
n_x\phi_y - n_y\phi_x, \qquad n_y\phi_z - n_z\phi_y, \qquad n_z\phi_x - n_x\phi_z
$$

is an integer multiple of $\pi$.

Both conditions say something we have already met. If $n_x$ and $n_y$ have a common factor $g > 1$, the times $t$ and $t + 2\pi/g$ have the same $x$ and $y$. The difference of their heights, $z(t + 2\pi/g) - z(t)$, is a sinusoid in $t$ with mean zero, so it vanishes at some $t$, and there the curve meets itself. The phase conditions are about collapsing. The shadow on the $xy$-plane runs into a corner when $n_x t_0 + \phi_x$ and $n_y t_0 + \phi_y$ are both multiples of $\pi$. Eliminating $t_0$ gives $n_x\phi_y - n_y\phi_x = (n_x m - n_y j)\pi$ for integers $m$ and $j$, and since $n_x$ and $n_y$ are coprime, every multiple of $\pi$ has this form. So **the first condition says exactly that the shadow on the $xy$-plane doesn't collapse**, and the other two say the same about the other two shadows.

A non-collapsed shadow on the $xy$-plane has $2n_x n_y - n_x - n_y$ crossings, by $\eqref{eq:3}$. At each of them, $z$ decides which strand passes over the other, and the shadow with these over- and under-crossings is a knot diagram. **Figure 8** shows three of the examples listed on Wikipedia. The three-twist knot $5_2$ and the stevedore knot $6_1$ both have 3:2 shadows with 7 crossings, which differ only in their phases. The square knot, two trefoils of opposite handedness tied one after the other, has a 3:5 shadow with 22 crossings.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/knot_shadows.svg" width="760" height="290" class="zoomable" style="display: block; margin: 0 auto" alt="Knot diagrams of three Lissajous knots, drawn on their shadows in the xy-plane with gaps where a strand passes under another. Left: the knot 5_2 with frequencies 3, 2, 7. Middle: the knot 6_1 with frequencies 3, 2, 5, also on a 3:2 shadow with seven crossings. Right: the square knot with frequencies 3, 5, 7, whose 3:5 shadow has 22 crossings."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 8.** Lissajous knots drawn on their shadows, labeled with $(n_x, n_y, n_z)$</figcaption>
</figure>

The phases in **Figure 8** are $(\phi_x, \phi_y, \phi_z) = (0.7, 0.2, 0)$ for $5_2$, $(1.5, 0.2, 0)$ for $6_1$, and $(0.7, 1.0, 0)$ for the square knot. We can check the knot types with [SnapPy](https://snappy.computop.org/). The function `pd_code` in the module turns the shadow into a **planar diagram code**, which numbers the pieces of the curve between crossings and lists the four pieces that meet at each crossing. SnapPy simplifies the diagram, splits it into prime knots, and identifies each one:

```python
import snappy
from lissajous import KNOTS, pd_code

for name, (frequencies, phases) in KNOTS.items():
    knot = snappy.Link(pd_code(frequencies, phases))
    knot.simplify("global")
    for part in knot.deconnect_sum():
        tau = part.knot_floer_homology()["tau"]
        found = part.exterior().identify()[:2]
        print(name, len(part.crossings), found, "tau", tau)
```

would result in:

```
5_2 5 [m015(0,0), 5_2(0,0)] tau 1
6_1 6 [m032(0,0), 6_1(0,0)] tau 0
square knot 3 [] tau 1
square knot 3 [] tau -1
10_58 10 [10_58(0,0), K10a20(0,0)] tau 0
```

The 7-crossing diagrams simplify to 5 and 6 crossings, and SnapPy recognizes their complements as those of $5_2$ and $6_1$. The square knot splits into two knots with 3 crossings each. SnapPy's `identify` can't name them, because a trefoil's complement isn't hyperbolic, but a nontrivial knot with 3 crossings is a trefoil, and the opposite signs of the Ozsváth–Szabó invariant $\tau$, which SnapPy computes from knot Floer homology, show that the two trefoils have opposite handedness. That is the square knot and not the granny knot, which is two trefoils of the same handedness.

!!! note
    The last line is the fourth example in [Wikipedia's list](https://en.wikipedia.org/wiki/Lissajous_knot), $(n_x, n_y, n_z) = (3, 4, 7)$ with phases $(0.1, 0.7, 0)$, which the list calls the knot $8_{21}$. SnapPy identifies this curve as $10_{58}$ instead. This used SnapPy 3.3.2.

Lissajous knots are also very symmetric. Replacing $t$ by $t + \pi$ multiplies each coordinate by $(-1)^{n}$, where $n$ is its frequency. If all three frequencies are odd, as for the square knot, this maps every point $(x, y, z)$ of the knot to $(-x, -y, -z)$, so the knot is symmetric under reflection through the origin. Otherwise exactly one frequency is even, since they are pairwise coprime, and if it is $n_x$, the knot is symmetric under the rotation $(x, y, z) \mapsto (x, -y, -z)$ by $180°$ about the $x$-axis. Symmetries like these rule many knots out. As Wikipedia summarizes, neither the trefoil nor the figure-eight knot is a Lissajous knot, and no torus knot is. Lamm showed that there are nevertheless [infinitely many Lissajous knots](https://doi.org/10.1007/BF02677455). You can turn all four knots in **Figure 9**. **View from above** shows the shadow from **Figure 8**.

<figure style="margin: 1.5rem auto; max-width: 100%">
<iframe src="{static}/code/2026-12-08-lissajous-curves/lissajous_3d.html" title="Interactive figure: Lissajous knots and a spherical Lissajous curve drawn as tubes that can be rotated" loading="lazy" style="display: block; width: 100%; height: 570px; box-sizing: border-box; border: 1px solid #dce2e8; border-radius: 10px"></iframe>
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 9.</strong> Lissajous knots and a spherical Lissajous curve in 3D</figcaption>
</figure>

# Spherical Lissajous Curves

The idea of combining two harmonic motions also works on a sphere. Wolfgang Erb defines a [**spherical Lissajous curve**](https://www.math.unipd.it/~erb/LSphere.html) as

$$
\ell(t) = \big(\sin(m_2 t)\cos(m_1 t - \alpha\pi),\ \sin(m_2 t)\sin(m_1 t - \alpha\pi),\ \cos(m_2 t)\big),
$$

with positive integer frequencies $m_1$ and $m_2$ and a rotation parameter $\alpha$. In spherical coordinates, the polar angle $\theta = m_2 t$ grows steadily, so the height $z = \cos(m_2 t)$ oscillates harmonically and the point keeps passing over the poles, while the longitude $\varphi = m_1 t - \alpha\pi$ turns at a constant rate. Since $\sin^2(m_2 t) + \cos^2(m_2 t) = 1$, the point stays on the unit sphere. If $m_1$ and $m_2$ are coprime, the curve closes after $t = 2\pi$.

All the curves in this post are built the same way. A point moves along a straight line on a torus, at constant speed: the two angles are $(at + \delta, bt)$ in the plane, three angles on a three-dimensional torus for a knot, and $(m_2 t, m_1 t - \alpha\pi)$ here. A fixed map then turns the angles into a point: two sines onto the square, three cosines onto the cube, or spherical coordinates onto the sphere. This is why rational frequencies give closed curves in every case.

Erb's interest is in the **self-intersections**. For coprime $m_1$ and $m_2$ with $m_2$ even, he shows that the curve meets itself at $(m_1 - 1)m_2 + 2$ points: the two poles, each passed $m_2$ times, and $m_2(m_1 - 1)$ further points, each passed twice. **Figure 10** shows the curve with $(m_1, m_2) = (5, 4)$ and $\alpha = 0$, which has $4 \cdot 4 + 2 = 18$ self-intersections. The module checks this count without the formula. It projects the curve stereographically from a point of the sphere that the curve doesn't pass through, which keeps every self-intersection, and it finds 16 double points and both poles among the crossings of the projected curve.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/spherical_lissajous.svg" width="760" height="380" class="zoomable" style="display: block; margin: 0 auto" alt="Two views of the spherical Lissajous curve with frequencies 5 and 4 on the unit sphere. The part on the front of the sphere is drawn dark, the back faint. Dots mark its 18 self-intersections. Left: an oblique view. Right: the view from above the north pole, where the curve forms a symmetric rosette of loops with the pole at the center."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 10.** The spherical Lissajous curve with $(m_1, m_2) = (5, 4)$ and its 18 self-intersections</figcaption>
</figure>

These self-intersections are useful for the same reason as the Padua points. In [*A spectral interpolation scheme on the unit sphere based on the nodes of spherical Lissajous curves*](https://arxiv.org/abs/1802.06546), Erb uses them as nodes for interpolating functions on the sphere, and applies the interpolation to estimating the rotation of an object from measurements at the nodes. His [page](https://www.math.unipd.it/~erb/LSphere.html) links a Matlab implementation and points to an application of spherical Lissajous curves in MRI, for correcting rigid body motion. The last button in **Figure 9** shows this curve in 3D.

# Aerial Search Patterns

A drone searching an area for a person or an object has to fly some pattern. In [*Lissajous curves as aerial search patterns*](https://doi.org/10.1038/s41598-024-60803-2) (Scientific Reports, 2024), Steckenrider, Miller, Blankenship, Trujillo and Bluman study Lissajous curves for this. Their motivation is that updating a search pattern during the flight is computationally expensive, especially for small drones, while a fixed pattern can be planned before the flight. They note that Lissajous patterns can be generated quickly, are easy to tune, and need no prior information about where the target is likely to be.

They fly over the unit square, starting at a corner, along

$$
X(t) = \tfrac12\cos(r\omega t), \qquad Y(t) = -\tfrac12\cos(\omega t),
$$

where $r$ is the frequency ratio. They assume that the target's distribution looks the same after a rotation by $90°$, which lets them consider only $0 < r \le 1$. Note that starting at a corner means, by our earlier result, that **for every rational $r$ the path collapses**: it is a Chebyshev arc, flown to another corner and back.

Their two main findings concern the frequency ratio:

- **Average distance**: For a target placed uniformly at random, the distance between searcher and target, averaged over a long flight, approaches about 0.586 for every ratio they tried. They state this as a conjecture based on numerical results, and they prove that the average of the squared distance is exactly $5/12$.
- **Simulated searches**: In Monte Carlo simulations with 10,000 random targets, a square field of view, and a detection probability that grows with the time a target spends in view, they score each ratio by the expected time for the search to succeed, with a certainty threshold of 85%. Ratios close to simple fractions performed poorly, and the best ratio was about $0.779$.

The first finding has a short explanation. For irrational $r$, the angles $(r\omega t, \omega t)$ are spread evenly over the torus in the long run, so the searcher's $X$ and $Y$ become independent, each with the **arcsine distribution** of $\frac12\cos\theta$ for a uniformly random angle $\theta$. Its density, $1/(\pi\sqrt{1/4 - x^2})$ on $(-\frac12, \frac12)$, is largest near the edges, where the searcher slows down to turn. The long-run average distance is an integral against this distribution, which doesn't depend on $r$ at all. The module evaluates it with the expected distance from a point to a uniform target in closed form, and gets $0.58605$. Following the path with $r = 0.779$ for $\omega t$ up to $4000\pi$ also gives $0.58605$. Rational ratios are not spread evenly over the torus, and $r = 1$, for example, gives $0.5812$. The squared distance from a point $(x, y)$ to a uniform target is $x^2 + y^2 + 1/6$ on average, and since $\frac14\cos^2$ averages to $1/8$, the long-run average is $1/8 + 1/8 + 1/6 = 5/12$, for every ratio.

To see the second finding, let's simplify their simulation: the searcher flies at constant speed, sees everything within a distance of $0.03$, and the square is divided into $200 \times 200$ cells. The top row of **Figure 11** shows what three searchers have seen after flying a distance of 10, ten times the side of the square.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/aerial_search.svg" width="760" height="560" class="zoomable" style="display: block; margin: 0 auto" alt="Top: three searchers after flying a distance of 10 over the unit square, with the area they have seen shaded. The Lissajous searcher with ratio 3/4 flies the same arc back and forth and has seen 27 percent of the square. The one with ratio 0.779 has spread out and seen 47 percent. A parallel-track searcher, flying back and forth along horizontal lines, has seen the bottom 60 percent. Bottom: the fraction seen against the frequency ratio, mostly around 0.47, with sharp dips at 1/4, 1/3, 1/2, 2/3 and 3/4, and a dashed line at 0.60 for the parallel track."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 11.** What a searcher sees after flying a distance of 10, and how it depends on the frequency ratio $r$</figcaption>
</figure>

With $r = 3/4$, the path collapses and the searcher flies the same arc out and back, so it sees only 27% of the square. With $r = 0.779$, it sees 47%. The bottom of **Figure 11** repeats this for 600 ratios. Four out of five of them see between 40% and 52%, but there are sharp dips at simple fractions: 13% at $1/2$, 18% at $1/3$, and 8% at $r = 1$, where the path is just a diagonal of the square. Ratios just next to a simple fraction follow the collapsed path for a long time before drifting away from it. This is the same pattern of spikes at rational ratios that the paper reports.

**Figure 11** also shows a limit of Lissajous patterns. A **parallel-track** search, flying back and forth along straight lines one footprint width apart, hardly ever looks at the same ground twice, and it sees 60% in the same distance. The Lissajous path crosses itself, and its passes crowd together near the edges, where they overlap. So for a stationary target and a sensor that never misses, a Lissajous pattern is not the fastest way to cover a square. The paper's case for Lissajous patterns rests on other properties: they are both **cyclical**, revisiting each region again and again, which matters for a moving target, and **comprehensive**, eventually covering the whole area. The authors cite earlier work in which they reached an 80% confidence of finding the target sooner when optimized for the target's size, and did especially well against standard patterns when the target was trying to evade the searcher.

# Planning Multi-Agent Trajectories

What if several drones patrol the same area? Borkar, Sinha, Vachhani and Arya proposed in [2016](https://doi.org/10.1109/IROS.2016.7759231) to put them all on one Lissajous curve. In their [2018 follow-up](https://arxiv.org/abs/1812.04904), Borkar, Hangal, Arya, Sinha and Vachhani summarize the strategy. A rectangle $2A \times 2B$ is patrolled along $x = A\cos(as)$, $y = B\sin(bs)$, with coprime $a$ and $b$, and $a$ odd so that the curve doesn't collapse. In our notation, this is $\delta = \pi/2$, which by $\eqref{eq:2}$ collapses exactly when $a$ is even. $N = a + b$ agents are placed at equal spacings of the parameter and move at the same parametric speed. The strategy is designed to meet three objectives:

- **O1**: "Complete and periodic coverage of the rectangular region of interest."
- **O2**: "Collision-free patrolling for agents having finite non-zero size with agent speed bounded above by $V_{max}$."
- **O3**: "Finite time entrapment and detection of a rogue element held at the center of the region."

The crossing analysis tells us when such a formation is collision-free. Write $p(t) = (x(t), y(t))$ for the point of the curve at time $t$, and place $N$ agents on a non-collapsed curve, $2\pi/N$ apart in time. Two agents whose offset is $\Delta$ are at $p(t)$ and $p(t + \Delta)$, and they meet if and only if the curve passes through one point at two times $\Delta$ apart. That is a crossing, and the passes through a crossing are a multiple of $2\pi/a$ or of $2\pi/b$ apart. The offsets in the formation are $2\pi i/N$, and $i/N$ equals some $k/a$ with $0 < k < a$ exactly when $N$ and $a$ have a common factor. So:

**$N$ agents spaced evenly in time on a non-collapsed $a{:}b$ curve never meet if and only if $N$ has no common factor with $a$ or with $b$.**

The choice $N = a + b$ always works, because $\gcd(a + b, a) = \gcd(b, a) = 1$, and in the same way $\gcd(a+b, b) = 1$. **Figure 12** shows the 3:2 curve with $\delta = \pi/2$, the paper's form. Only $N = 5$, $7$ and $11$ of the counts from 2 to 12 have no factor in common with 6, and only for them do the agents stay apart.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-08-lissajous-curves/agents.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="Left: the 3:2 Lissajous curve with five agents on it, spaced evenly in time, and a dashed ellipse that passes through all five. Right: a bar chart of the closest approach between two agents over one period, for 2 to 12 agents. Only 5, 7 and 11 agents have positive bars, about 0.50, 0.41 and 0.28; for every other number, two agents meet, marked with a cross."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 12.** Agents on the 3:2 curve with $\delta = \pi/2$. Left: five agents and their ellipse | Right: closest approach for $N$ agents</figcaption>
</figure>

Real drones aren't points. The paper gives a bound on the agents' radius below which they are guaranteed not to collide,

$$
\rho = \sin\left(\frac{\pi}{N}\right) \frac{AB}{\sqrt{A^2a^2 + B^2b^2}},
$$

which for the 3:2 curve with $A = B = 1$ and $N = 5$ is $0.163$. In **Figure 12** the closest approach of five agents is $0.503$, so agents of radius up to half of that, $0.251$, would never touch, and the bound is on the safe side.

The left side of **Figure 12** shows another property from the paper: the $a + b$ agents always lie on an ellipse. We can see why with the 1:1 curves from the beginning. Agent $j$ is at $x_j = \sin(at + \delta + 2\pi aj/N)$ and $y_j = \sin(bt + 2\pi bj/N)$. Since $N = a + b$, the offset $2\pi bj/N$ equals $-2\pi aj/N$ modulo $2\pi$. With $\psi_j = at + \delta + 2\pi aj/N$ and $\eta = (a+b)t + \delta$, this gives

$$
x_j = \sin\psi_j, \qquad y_j = \sin(\eta - \psi_j),
$$

so all the agents lie on the 1:1 curve $(\sin\psi, \sin(\eta - \psi))$, an ellipse whose phase turns as $\eta$ grows. For the paper's $\delta = \pi/2$, this is their equation (17). The ellipse flattens into a diagonal whenever $\eta$ is a multiple of $\pi$.

The follow-up paper adds reconfiguration: agents can be added, removed, or replaced while the formation keeps patrolling, by moving all of them from one Lissajous curve to another with smooth transition trajectories. The authors test it in MATLAB simulations, in software-in-the-loop simulations of quadrotors, and with real quadrotors in a motion-capture arena. **Figure 13** is **Figure 1** again, set to the paper's 3:2 curve with five agents, and the dashed ellipse appears whenever $N = a + b$. Set **Agents** to 4: two agents meet on the vertical axis, at the crossings that are passed $\pi$ apart.

<figure style="margin: 1.5rem auto; max-width: 100%">
<iframe src="{static}/code/2026-12-08-lissajous-curves/lissajous_machine.html#a=3&amp;b=2&amp;d=0.5&amp;n=5" title="Interactive figure: five agents spaced evenly in time on the 3:2 Lissajous curve, with the ellipse they lie on" loading="lazy" style="display: block; width: 100%; height: 600px; box-sizing: border-box; border: 1px solid #dce2e8; border-radius: 10px"></iframe>
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 13.</strong> Five agents on the 3:2 curve, and the ellipse they lie on</figcaption>
</figure>

!!! note
    All the numbers in this post come from [lissajous.py]({static}/code/2026-12-08-lissajous-curves/lissajous.py), which needs only NumPy. The [figure script]({static}/code/2026-12-08-lissajous-curves/lissajous_figures.py) draws Figures 2–8 and 10–12 with Matplotlib 3.11, and the SnapPy check above used SnapPy 3.3.2. Figures 1, 9 and 13 are single HTML pages with no dependencies.

# Conclusion

Three facts did most of the work in this post. A Lissajous curve closes exactly when its frequency ratio is rational. It collapses into a back-and-forth arc exactly when it runs into a corner. And the two passes through any crossing are a multiple of $2\pi/a$ or of $2\pi/b$ apart. The collapsed arcs are Chebyshev curves, and sampling one at equal time steps gives the Padua points. The crossings of a shadow carry the over- and under-crossings of a Lissajous knot. Collapsing paths explain why simple frequency ratios make poor search patterns, and the time gaps at the crossings decide how many drones can share one curve. Not bad for two sine waves.

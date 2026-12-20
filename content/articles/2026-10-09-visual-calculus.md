---
Title: Visual Calculus
Date: 2026-10-09 07:00
Modified: 2026-12-03 07:00
Category: Mathematics
Tags: mathematics, calculus, geometry, visualization
Slug: visual-calculus
Status: published
---

[TOC]

Imagine riding a bicycle through a shallow puddle and leaving two curved tire tracks behind you. Can we find the area between those tracks without knowing an equation for either one? Under the usual idealization that the wheels roll without slipping sideways, the bicycle itself gives us the geometry we need: a segment of constant length, joining the rear wheel to the front wheel, is always tangent to the rear wheel's path. This is one of the examples in Tom Apostol's [*A Visual Approach to Calculus Problems*](https://calteches.library.caltech.edu/4007/), and it is a lovely invitation to think about integration geometrically.

The idea behind it is **Mamikon's theorem**: move tangent segments so that they start at a common point, and the area they sweep remains the same. A curved strip can become a disk, and an area under an exponential can be related to a triangle. Let's see why this works and how far we can take it: we will find the areas under an exponential, a parabola, and a cycloid arch, return to the bicycle, and end with a short proof.

# The Ring That Started It

Start with two concentric circles. A chord of the outer circle touches the inner circle, and its length is $2L$. What is the area of the ring between the circles?

If their radii are $r$ and $R$, the radius to the point of tangency is perpendicular to the chord. The resulting right triangle gives

$$
R^2=r^2+L^2.
$$

Therefore the area of the ring is

$$
A=\pi(R^2-r^2)=\pi L^2.
$$

The inner radius has disappeared. Every such ring has the same area as a disk of radius $L$, however large its hole becomes.

According to Apostol, this problem is where Mamikon Mnatsakanian's method began. He conceived it in 1959, as an undergraduate at Yerevan University in Armenia. He later became a professor of astrophysics in Yerevan, and published the method in 1981, in Russian, in an Armenian journal, where it went largely unnoticed. In the mid-1990s, in California, he showed it to Apostol at Project MATHEMATICS!, Apostol's video project at Caltech, and the two went on to publish several papers together. The history and some classroom demonstrations are described in [Apostol's 2000 article, pp. 23–26](https://calteches.library.caltech.edu/4007/).

Mamikon's question was more interesting than the calculation: **can we see why the inner circle does not matter?**

Take just half of the chord, from its point of tangency to the outer circle. It is a tangent segment of length $L$. As it travels once around the inner circle, it sweeps out the entire ring. Now translate each segment, keeping its length and direction, until all the points of tangency coincide. The segments become the radii of a disk.

You can try this in **Figure 1** below. Drag the **Turn** slider, or press **Play**, to move the segment around the circle. On the left, the shaded region is what the segment has swept so far; on the right is what the same segments cover once they all start at one point $O$. The thick segment runs from its point of tangency $P$ to its free end $E$; after the translation, $P$ is at $O$ and $E$ is at $E'$. Both panels are drawn at the same scale, and the areas under the figure are measured from the shaded regions.

<figure style="margin: 1.5rem auto; max-width: 100%">
<iframe src="{static}/code/2026-10-09-visual-calculus/annulus_segments.html" title="Interactive figure: a tangent segment sweeping a ring, and the disk its translated copies fill" loading="lazy" style="display: block; width: 100%; height: 520px; box-sizing: border-box; border: 1px solid #dce2e8; border-radius: 10px"></iframe>
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> A ring as a tangent sweep, and its tangent cluster</figcaption>
</figure>

At every angle the two areas agree. The figure starts with $r=2$ and $L=1.5$, so $R=2.5$, and after a full turn both areas are $2.25\pi\approx7.069$. Now drag the **Inner radius** slider: the ring gets thinner as $r$ grows, and wider as it shrinks, but after a full turn its area is still $7.069$. The thin lines are a sample of the segments; the shaded regions are what a continuously moving segment covers. You can also [open the interactive figure separately]({static}/code/2026-10-09-visual-calculus/annulus_segments.html).

# Tangent Sweeps and Tangent Clusters

We need two names for this construction:

- A **tangent sweep** is the region traced by a segment that stays tangent to a curve at one endpoint. Its length may vary as it moves.
- A **tangent cluster** is formed by translating those segments parallel to themselves until their points of tangency coincide.

**Mamikon's theorem states that the tangent sweep and its corresponding tangent cluster have equal areas.** Apostol and Mnatsakanian give the statement and a differential-geometric proof in [*Subtangents—An Aid to Visual Calculus*, Sections 1 and 5](https://doi.org/10.1080/00029890.2002.11919882).

For ordinary areas of regions, we must check that each region is swept just once. If segments retrace or overlap a region, the theorem compares areas counted with multiplicity; an oriented version keeps track of signs. We will first use examples where the relevant pieces do not overlap.

Why should translation preserve the swept area? Think of a very short part of the motion. Movement along the tangent contributes no area to first order: the segment is sliding along its own line. The turning of the segment produces a thin, almost triangular piece. Bringing the tangent segments to a common point preserves that turning and their lengths, and hence preserves these small contributions to the area.

For a convex polygon this is especially easy to picture, as with the triangle on the left of **Figure 2** below. A segment sliding along a straight side sweeps no area: it only moves along its own line, the dashed extension of that side. At each vertex it turns through the exterior angle $\varphi_k$ and sweeps a circular sector of radius $L$. The exterior angles add to $2\pi$, so the three sectors assemble into one disk, the cluster on the right. Approximating a smooth convex curve by polygons suggests the same result for an oval, such as the ellipse in the middle.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-09-visual-calculus/tangent_sweeps.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="Left: a triangle with a circular sector of radius L at each vertex, outside the triangle, labelled with the exterior angles phi 1, phi 2, and phi 3; dashed lines extend the sides past each vertex. Middle: an ellipse with tangent segments of the same length L, which sweep a band around it that is thin along the flat sides and wide around the ends. Right: a disk of radius L divided into three sectors with the angles phi 1, phi 2, and phi 3.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> Tangent segments of one length around a triangle and an ellipse, and their common cluster</figcaption>
</figure>

Consequently, a constant tangent length $L$ gives area $\pi L^2$ around any smooth, closed convex curve. Because the curve is convex and every segment points forward along it, no point is swept twice. The outer boundary is traced by the free end of the tangent segment, and it is generally **not** another ellipse or a curve at constant perpendicular distance from the inner one. In **Figure 2** the band is thin along the flat sides of the ellipse, where the segment nearly lies along the curve, and wide around its ends, where the curve turns away from the segment. In this figure and the later ones, each sweep is drawn at the same scale as its cluster, so their areas can be compared by eye.

For a partial sweep with constant length and a monotone change of tangent direction through an angle $\Delta\theta$, with $|\Delta\theta|\le2\pi$, the cluster is a circular sector:

$$
A=\frac12 L^2|\Delta\theta|,
$$

with angles measured in radians. We will return to this formula when we get back on the bicycle.

There is also a useful variation: we can bring the **other** endpoints of the tangent segments together instead. The resulting cluster is a centrally reflected copy of the first, so its area is the same. This is the version we will use for curves whose tangent segments end on the horizontal axis.

# Subtangents: A Geometric Way to Read a Derivative

For a graph $y=f(x)$, take the tangent at $P=(x,f(x))$, with $f(x)\ne0$, and let it meet the horizontal axis at $Q$. Write

$$
Q=(x-s(x),0).
$$

The signed horizontal displacement $s(x)$ is the **subtangent**. Since the tangent's slope is its vertical rise divided by its horizontal run,

$$
f'(x)=\frac{f(x)}{s(x)},
\qquad
s(x)=\frac{f(x)}{f'(x)},
$$

where $f'(x)\ne0$. The subtangent is a projection of the tangent segment, not the segment's full length. The tangent segment $PQ$, the vertical from $P$, and the axis bound a right triangle with height $f(x)$ and base $s(x)$, which we will call the **subtangent triangle**. It is shaded on the left of **Figure 3** below.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-09-visual-calculus/subtangent.svg" width="760" height="320" class="zoomable" style="display: block; margin: 0 auto" alt="Left: a curve y equals f of x with a point P, its tangent meeting the horizontal axis at Q, and the shaded right triangle with height f of x and horizontal base s of x, from x minus s of x to x. Right: the curve y equals e to the x over b with three tangents at different points; the three shaded subtangent triangles have different heights but the same base b.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 3.</strong> The subtangent of a curve, and of an exponential</figcaption>
</figure>

Knowing the subtangent locates a second point on the tangent line. The construction is simple: drop a perpendicular from $P$ to the horizontal axis, move horizontally by $-s(x)$, and join the resulting point to $P$. For some familiar functions, this becomes particularly convenient:

| Curve | Subtangent $s(x)$ | Horizontal intercept of the tangent |
| --- | --- | --- |
| $y=e^{x/b}$, $b\ne0$ | $b$ | $x-b$ |
| $y=x^n$, $x>0$, $n\ne0$ | $x/n$ | $x-x/n$ |
| $y=1/x$, $x>0$ | $-x$ | $2x$ |

These examples come from [Apostol and Mnatsakanian, Sections 2–3](https://doi.org/10.1080/00029890.2002.11919882). Notice that a negative subtangent places the intercept to the right of the point's vertical projection. Also, multiplying $f$ by a nonzero constant does not change $s$, because the same factor appears in $f'$.

This gives a geometric characterization of exponentials. If the subtangent is a nonzero constant $b$, then $f'=f/b$, whose nonzero solutions are $f(x)=Ce^{x/b}$. We can recognize the whole family by the same little horizontal distance appearing in every subtangent triangle, as on the right of **Figure 3**.

# The Area Under an Exponential

Let

$$
y=e^{x/b},\qquad b>0,
$$

and choose a right endpoint $x=a$. Write $Y=e^{a/b}$. We want the area $A$ under the curve from $-\infty$ to $a$.

Every tangent segment from $(t,e^{t/b})$ to the horizontal axis ends at $(t-b,0)$. Move each of these intercepts to the origin. Its other endpoint becomes

$$
(b,e^{t/b}).
$$

As $t$ runs from $-\infty$ to $a$, the translated endpoints run up the vertical line at horizontal coordinate $b$, from height approaching zero to height $Y$. Their segments fill a right triangle of base $b$ and height $Y$. In **Figure 4** below, one segment is drawn thicker in both panels: its point $P$ on the curve moves to $P'$, and its point on the axis moves to $O$.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-09-visual-calculus/exponential.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="Left: the area under y equals e to the x over b, up to x equals a, divided into a tangent sweep, filled with tangent segments that end on the axis, and the subtangent triangle below the last tangent, from a minus b to a. Right: the same segments, moved so that their axis endpoints meet at O, fill a right triangle of base b and height Y. One segment, from the point P on the curve, is drawn thick, and in the cluster it ends at P prime.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 4.</strong> The area under an exponential as a tangent sweep and a subtangent triangle</figcaption>
</figure>

Here is the detail that makes the argument work: **the tangent sweep is not the entire area under the exponential**. It leaves out the subtangent triangle below the final tangent, with vertices $(a-b,0)$, $(a,0)$, and $(a,Y)$. That triangle also has base $b$ and height $Y$.

Mamikon's theorem therefore gives

$$
A-\frac12 bY=\frac12 bY,
$$

and so

$$
\boxed{A=bY=be^{a/b}.}
$$

The full area is **twice** the area of either triangle. This is the construction in [Apostol's article, p. 27](https://calteches.library.caltech.edu/4007/). In **Figure 4** the far-left tail is cut off for display; the argument uses the limit as the endpoint moves to $-\infty$.

Integration confirms the same result:

$$
\int_{-\infty}^{a}e^{x/b}\,dx=be^{a/b}.
$$

The geometric argument makes the factor $b$ visible as a horizontal length.

# The Parabola and Higher Powers

Next consider $y=x^2$ between $0$ and $a$, where $a>0$. Let its area be $A$ and write $Y=a^2$.

The subtangent at $(t,t^2)$ is $t/2$, so its tangent meets the axis at $(t/2,0)$. Translating that intercept to the origin sends the point on the parabola to

$$
\left(\frac{t}{2},t^2\right).
$$

If we call the new horizontal coordinate $q$, these endpoints lie on $y=(2q)^2$: a horizontally compressed copy of the original parabola. **Figure 5** below shows both regions, again with one segment drawn thicker.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-09-visual-calculus/parabola.svg" width="760" height="370" class="zoomable" style="display: block; margin: 0 auto" alt="Left: the area under y equals x squared from 0 to a, divided into a tangent sweep and the subtangent triangle below the last tangent, from a over 2 to a. Right: the tangent cluster, between the straight line from O to the point (a over 2, Y) and the compressed parabola y equals (2q) squared; the region below the compressed parabola is labelled A over 2. A thick segment from P on the parabola ends at P prime on the compressed parabola.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 5.</strong> The area under a parabola as a tangent sweep and a subtangent triangle</figcaption>
</figure>

The final tangent cuts off a subtangent triangle of base $a/2$ and height $Y$, hence area $aY/4$. The sweep has area

$$
S=A-\frac{aY}{4}.
$$

On the cluster side, the straight segment from the origin to $(a/2,Y)$ bounds another triangle of area $aY/4$. Beneath the compressed parabola is an area $A/2$, because compressing horizontally by a factor of two halves every area. The cluster is the difference:

$$
C=\frac{aY}{4}-\frac A2.
$$

Equating $S$ and $C$ gives

$$
A-\frac{aY}{4}=\frac{aY}{4}-\frac A2,
\qquad
\boxed{A=\frac{aY}{3}=\frac{a^3}{3}.}
$$

Thus the area under this part of the parabola is one-third of its enclosing rectangle. This is Apostol's parabola construction, expressed as an equality between the sweep and cluster areas. See [pp. 28–29 of his article](https://calteches.library.caltech.edu/4007/).

The same reasoning works for $y=x^n$ with $n>1$. Now $Y=a^n$, the subtangent is $x/n$, and the cluster endpoints lie on $y=(nq)^n$. Horizontal compression divides the area by $n$, while each of the two triangles has area $aY/(2n)$. Hence

$$
A-\frac{aY}{2n}=\frac{aY}{2n}-\frac An,
$$

which yields

$$
\boxed{A=\frac{aY}{n+1}=\frac{a^{n+1}}{n+1}.}
$$

The familiar denominator $n+1$ emerges from adding the original area to its compressed copy.

# A Cycloid Arch Contains Three Disks' Worth of Area

A **cycloid** is the curve traced by a point on the rim of a circular disk rolling along a straight line without slipping. If the radius is $r$, one complete turn carries the disk a horizontal distance $2\pi r$, and the highest point of the arch is $2r$ above the line. The enclosing rectangle therefore has area

$$
(2\pi r)(2r)=4\pi r^2.
$$

We will find the area **above** the cycloid, inside that rectangle, and subtract it.

Let $P$ be the tracing point, $B$ the disk's contact point with the ground, and $Q$ the top of the disk, as on the left of **Figure 6** below. At each instant the disk rotates about $B$, so the velocity of $P$ is perpendicular to $BP$. Since $BQ$ is a diameter, the inscribed angle $BPQ$ is a right angle. Thus $PQ$ is tangent to the cycloid.

As the disk rolls, $Q$ moves along the top edge of the rectangle. The segments $PQ$ sweep the region between that edge and the cycloid.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-09-visual-calculus/cycloid.svg" width="760" height="300" class="zoomable" style="display: block; margin: 0 auto" alt="Left: one cycloid arch inside a rectangle of width 2 pi r and height 2 r, with tangent chords joining the arch to the top edge; one position of the rolling disk is dashed, with its contact point B, its top Q, and the tracing point P, and the chord PQ is drawn thick. The area under the arch is labelled 3 pi r squared. Right: the chords, moved so that their upper endpoints meet at O, fill a disk of radius r that has O on its boundary; the thick chord ends at P prime.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 6.</strong> The region above a cycloid arch and its tangent cluster</figcaption>
</figure>

Now translate every $Q$ to a fixed point $O$ on that top line. This also brings all the rolling disks to the same position. The other endpoints, the translated copies of $P$, run around the circumference of that fixed disk. The tangent segments have become chords from $O$ that fill the disk: one half of the arch supplies one semicircle, and the other half supplies the other. Note that $O$ is on the boundary of the cluster disk, not at its center.

The cluster has area $\pi r^2$, so the region above the arch has that area too. Subtracting it from the rectangle gives

$$
\boxed{A_{\text{cycloid}}=4\pi r^2-\pi r^2=3\pi r^2.}
$$

This argument appears in [Apostol, p. 30](https://calteches.library.caltech.edu/4007/), and in [Peter Lynch's *Mamikon's Visual Calculus and the Hodograph*](https://maths.ucd.ie/~plynch/Publications/MT-Mamikon-and-Hodograph.pdf).

For comparison, the usual parametrization is

$$
x=r(\theta-\sin\theta),\qquad
y=r(1-\cos\theta),\qquad 0\le\theta\le2\pi.
$$

It leads to

$$
A=\int_0^{2\pi}r^2(1-\cos\theta)^2\,d\theta=3\pi r^2.
$$

Both methods work. The geometric one explains the factor three through the decomposition of a rectangle into the arch area and a tangent sweep equal to one disk.

# Back to the Bicycle: The Bicyclix and the Tractrix

Model the bicycle as a rigid segment of length $d$, its wheelbase, joining the two contact points with the ground. The rear wheel rolls in the direction of the frame, so that segment is tangent to the rear wheel's track. Its other endpoint traces the front wheel's track. Mamikon calls the curve traced this way a **bicyclix**, as [Lynch](https://maths.ucd.ie/~plynch/Publications/MT-Mamikon-and-Hodograph.pdf) reports.

The region between the tracks, closed by the bicycle's initial and final positions, is a tangent sweep. If the frame turns monotonically through an angle $\Delta\theta$ and the sweep does not overlap itself, then

$$
\boxed{A=\frac12 d^2|\Delta\theta|.}
$$

The angle here is the change in the **frame's direction**, not the steering angle of the front wheel relative to the frame. If the rear track is a simple closed convex curve and the bicycle makes one complete turn, the area between the tracks is $\pi d^2$.

In **Figure 7** below, the frame turns left through $\Delta\theta=2\pi/3$, so the area between the tracks is $\pi d^2/3$: a third of a disk of radius $d$, whatever the shape of the bend. On the straight stretches at either end, the front wheel runs in the rear wheel's track and the frame sweeps no area, just like the segment along a side of the triangle in **Figure 2**.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-09-visual-calculus/bicycle.svg" width="760" height="420" class="zoomable" style="display: block; margin: 0 auto" alt="Left: the rear-wheel track of a bicycle, which runs straight, turns left through a U-shaped bend, and runs straight again, and the dashed front-wheel track, which swings outside it in the bend. Frame positions join the two tracks, the start and end positions are drawn thick, and the region between the tracks is shaded. Right: the frame positions, moved to a common point O, fill a circular sector of radius d and angle delta theta.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 7.</strong> The tracks of a bicycle turning through 120 degrees, and their tangent cluster</figcaption>
</figure>

For a winding ride that changes its turning direction, the contributions must be split into pieces. With a consistent orientation, the signed swept area is $d^2\Delta\theta/2$, using the accumulated, unwrapped change of direction. This may differ from the ordinary area of the visible union of the tracks. Lynch discusses such crossings in [his bicycle example](https://maths.ucd.ie/~plynch/Publications/MT-Mamikon-and-Hodograph.pdf).

The **tractrix** is a special case: the front endpoint moves along a straight line while the rear endpoint follows it at a fixed distance. A toy pulled by a taut string gives the same construction, as in **Figure 8** below. Starting with the string perpendicular to the line and pulling indefinitely, its direction approaches parallel to the line. The tangent cluster is a quarter-disk, so the area between this branch of the tractrix and its asymptote, closed by the initial string, is

$$
A=\frac12 d^2\frac\pi2=\frac{\pi d^2}{4}.
$$

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-09-visual-calculus/tractrix.svg" width="760" height="240" class="zoomable" style="display: block; margin: 0 auto" alt="Left: a child walks to the right along a horizontal line, pulling a toy on a string of length d that starts perpendicular to the line. The toy's path, a tractrix, falls toward the line, and the strings at several moments fill the region between the tractrix and the line. Right: the strings, moved to a common point O, fill a quarter of a disk of radius d.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 8.</strong> A tractrix and its tangent cluster</figcaption>
</figure>

We did not need to solve for the tractrix's equation to find its area. The fixed string length and its quarter-turn were enough.

# A Family Hidden Behind the Examples

The tractrix has a constant tangent length; the exponential has a constant subtangent. Apostol and Mnatsakanian connect these in [Section 4 of their paper](https://doi.org/10.1080/00029890.2002.11919882).

Let $\ell$ be the length of a tangent segment ending on a fixed baseline, and $s$ its nonnegative horizontal projection in the configuration under consideration. Suppose a curve satisfies

$$
\alpha\ell+\beta s=\gamma,
$$

where $\alpha$ and $\beta$ are nonnegative and not both zero. Translating the baseline endpoints to the origin makes $\ell$ the distance from the origin to the cluster endpoint and $s$ its horizontal coordinate.

If $\beta=0$, the endpoints lie on a circle. If $\alpha=0$, they lie on a vertical line. If both coefficients are positive, rearranging gives

$$
\ell=\frac{\beta}{\alpha}\left(\frac{\gamma}{\beta}-s\right).
$$

Put a vertical directrix at horizontal coordinate $\gamma/\beta$. The term in parentheses is the endpoint's distance to that line, while $\ell$ is its distance to the origin. This is precisely the focus–directrix definition of a conic, with eccentricity $\beta/\alpha$.

So the cluster boundary is part of an ellipse, parabola, or hyperbola according to that ratio. Constant tangents and constant subtangents are limiting cases of one geometric construction. Finding the original curve may require a differential equation, while recognizing its tangent cluster can be much easier.

# Velocity Vectors and Hamilton's Hodograph

Lynch's article adds a connection to mechanics. A velocity vector is tangent to a body's trajectory. Translate all those velocity vectors to a common origin, and the curve traced by their tips is called a **hodograph**. The region swept by the arrows is the corresponding tangent cluster.

For an elliptic Kepler orbit under an inverse-square central force, Hamilton showed that the hodograph is a circle. The velocity changes both direction and magnitude, yet its tips trace this particularly simple curve. Its radius $V$ is the mean of the fastest and slowest speeds, $V=(v_P+v_A)/2$, where $v_P$ is the speed at the point closest to the Sun and $v_A$ at the farthest. See [Lynch's discussion and Figure 8](https://maths.ucd.ie/~plynch/Publications/MT-Mamikon-and-Hodograph.pdf). The common origin of the vectors is not the circle's center: it is a distance $eV$ from it, where $e$ is the orbit's eccentricity.

**Figure 9** below shows an orbit with $e=0.5$, with velocity vectors drawn at 24 equally spaced times. They are long and sparse near the Sun, where the planet moves fast, and short and crowded far from it. On the right, the same vectors start at one point, and their tips lie on a circle around a center that is off that point.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-09-visual-calculus/hodograph.svg" width="760" height="400" class="zoomable" style="display: block; margin: 0 auto" alt="Left: an elliptical orbit around the Sun, at one focus, with velocity arrows at 24 equally spaced times. The arrows are long near the Sun and short far from it, and they sweep a shaded band around the orbit. Right: the same arrows drawn from one common origin. Their tips lie on a circle, and the circle's center, marked with a cross, is above the origin.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 9.</strong> Velocity vectors around a Kepler orbit, and the hodograph</figcaption>
</figure>

There is a units issue to make explicit when interpreting this as an area in the orbital plane. A velocity is not a displacement. Choose a fixed time scale $\tau$ and draw tangent segments $\tau\mathbf v$ along the orbit. If the velocity-space hodograph has radius $V$, the scaled cluster has radius $\tau V$. The orbit is convex and every segment points forward along it, so no point is swept twice, and Mamikon's theorem gives the swept area as

$$
A_{\text{sweep}}=\pi(\tau V)^2.
$$

This is the area swept by those tangent segments; it is not the area enclosed by the elliptical orbit. The distinction matters because the cluster is built from velocity vectors, not position vectors.

Hodographs also appear in meteorology, where plotting wind vectors at different heights from a common origin makes changes in wind speed and direction visible. The shared idea is to remove the original locations of vectors so that their directions and lengths can be studied together.

# Why the Theorem Works

The pictures suggest the theorem, but we can also check exactly which part of the motion contributes area. The following is a compact version of the differential-geometric argument in [Apostol and Mnatsakanian, Section 5](https://doi.org/10.1080/00029890.2002.11919882).

Let $\mathbf X(\sigma)$ be a smooth curve parametrized by arc length $\sigma$, and let $\mathbf T(\sigma)=\mathbf X'(\sigma)$ be its unit tangent. Choose tangent segments of length $L(\sigma)$. Their sweep is parametrized by

$$
\mathbf F(\sigma,u)=\mathbf X(\sigma)+u\mathbf T(\sigma),
\qquad 0\le u\le L(\sigma).
$$

The corresponding cluster, with its vertex at the origin, is

$$
\mathbf G(\sigma,u)=u\mathbf T(\sigma).
$$

Their derivatives are

$$
\mathbf F_\sigma=\mathbf T+u\mathbf T',\qquad
\mathbf F_u=\mathbf T,
$$

$$
\mathbf G_\sigma=u\mathbf T',\qquad
\mathbf G_u=\mathbf T.
$$

Taking cross products, the extra translation term vanishes because $\mathbf T\times\mathbf T=0$:

$$
\mathbf F_\sigma\times\mathbf F_u
=u\mathbf T'\times\mathbf T
=\mathbf G_\sigma\times\mathbf G_u.
$$

Both parametrizations therefore have the same local area element. Since $\mathbf T'$ is perpendicular to $\mathbf T$ and has magnitude equal to the curvature $\kappa(\sigma)$,

$$
dA=u\kappa(\sigma)\,du\,d\sigma,
$$

and integrating over the same parameter domain gives

$$
A_{\text{sweep}}=A_{\text{cluster}}
=\frac12\int L(\sigma)^2\kappa(\sigma)\,d\sigma.
$$

For a plane curve, $\kappa(\sigma)\,d\sigma=|d\theta|$, so this becomes the familiar sector-area expression

$$
A=\frac12\int L(\theta)^2\,|d\theta|,
$$

interpreted piece by piece when the tangent changes its direction of rotation. It also explains why overlapping sweeps require multiplicity accounting: these integrals measure the area of the parametrized sweep, including every pass.

The cross-product argument works for a space curve too. There the tangent sweep is a developable surface, and its translated cluster lies on a cone, possibly with singular points. Their **surface areas** agree; they need not lie in one plane.

## Checking It Numerically

The proof is short, but it is reassuring to measure the areas directly. The [geometry module]({static}/code/2026-10-09-visual-calculus/mamikon.py) builds every example in this post as two arrays: the points of tangency, and the free ends of the segments. It measures the tangent sweep as a polygon, with the shoelace formula, and the tangent cluster as a fan of thin triangles from the common point. Neither measurement uses the theorem.

!!! note
    The code needs only NumPy. It was run with Python 3.12 and NumPy 2.5.

Running it,

```bash
python mamikon.py
```

prints the two areas and the closed form for each example:

```
Example         Sweep  Cluster    Exact
ring           7.0686   7.0686   7.0686
triangle       3.1415   3.1416   3.1416
ellipse        3.1416   3.1416   3.1416
exponential    1.3591   1.3591   1.3591
parabola       0.0833   0.0833   0.0833
cycloid        3.1416   3.1416   3.1416
bicycle        1.0472   1.0472   1.0472
tractrix       0.7853   0.7853   0.7854
hodograph      1.0472   1.0472   1.0472
```

Every pair agrees to within $1.3\times10^{-4}$. The small differences come from approximating curves by polygons, and from cutting off the infinite tails: the exponential starts at $x=-14$ instead of $-\infty$, and the tractrix stops when the toy is 8 string lengths along. The [figure script]({static}/code/2026-10-09-visual-calculus/visual_calculus_figures.py) draws Figures 2–9 from the same arrays with Matplotlib 3.11. Figure 1 is a single HTML page with no dependencies.

# What Visual Calculus Adds

The useful question to carry into another problem is: **can I choose tangent segments whose translated endpoints form a simpler boundary?** Constant length suggests a circle. Constant subtangent suggests a line. A rolling disk supplies tangent chords whose translated endpoints lie on another disk.

Recognizing that construction is the creative step. As [Lynch observes](https://maths.ucd.ie/~plynch/Publications/MT-Mamikon-and-Hodograph.pdf), these methods do not offer the generality of ordinary calculus: a convenient geometric cluster is not always available. Even in our examples, derivatives helped us identify the subtangents, and a limiting argument underlies the smooth sweeps.

# Conclusion

What the geometry offers is an explanation for the answer's shape. The exponential's area becomes two triangles. The power rule follows from horizontal compression. The cycloid's factor of three comes from removing one disk's worth of area from a rectangle containing four. Those are relationships we can see, and then return to when the formulas become too familiar to notice.

# References

1. Tom M. Apostol, [*A Visual Approach to Calculus Problems*](https://calteches.library.caltech.edu/4007/), *Engineering & Science* **63**(3), 2000, pp. 22–31. The historical introduction and the annulus, exponential, parabola, bicycle, tractrix, and cycloid constructions.
2. Tom M. Apostol and Mamikon A. Mnatsakanian, [*Subtangents—An Aid to Visual Calculus*](https://doi.org/10.1080/00029890.2002.11919882), *The American Mathematical Monthly* **109**(6), 2002, pp. 525–533. Subtangents, the conic family, and the proof for tangent surfaces.
3. Peter Lynch, [*Mamikon's Visual Calculus and the Hodograph*](https://maths.ucd.ie/~plynch/Publications/MT-Mamikon-and-Hodograph.pdf), *Mathematics Today*, April 2022, pp. 212–214. The linked file is the author's proof. It discusses bicycle tracks, the cycloid, and Hamilton's hodograph.

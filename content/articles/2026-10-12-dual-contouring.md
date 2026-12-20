---
Title: Dual Contouring of Hermite Data
Date: 2026-10-12 07:00
Modified: 2026-12-03 07:00
Category: Mathematics
Tags: mathematics, geometry
Slug: dual-contouring
Status: published
---

[TOC]

An implicit surface is easy to describe with an equation. A sphere, for example, is the set of points where $x^2+y^2+z^2-r^2=0$. Turning that equation into vertices and faces is a different problem: we have to decide both where the vertices go and which of them to connect. **Dual Contouring** makes these two decisions separately. It fits each vertex to local tangent planes, and then uses the sign changes on a grid to connect the vertices into a mesh.

The method was introduced by Tao Ju, Frank Losasso, Scott Schaefer, and Joe Warren in [*Dual Contouring of Hermite Data*](https://www.cs.rice.edu/~jwarren/papers/dualcontour.pdf), presented at SIGGRAPH 2002. Its input is a grid whose edges carry the points where the surface crosses them, together with the surface normals at those points. Positions and normals together are called **Hermite data**. The normals are what let the method place a vertex on a sharp edge or corner that lies between grid samples. The paper describes the method as a hybrid of two earlier ones: it places vertices like Extended Marching Cubes, by minimizing a quadratic error, and connects them like SurfaceNets, with one face per crossed grid edge.

In this post we are going to develop the construction in two dimensions first, work through its least-squares problem, and then build three-dimensional meshes: a sphere, and a cube whose sharp edges do not line up with the grid. At the end, we look at what one vertex per cell cannot represent.

# Why Place a Vertex Inside a Cell?

Suppose a curve crosses two edges of a square cell, as in **Figure 1** below. **Marching Squares**, the two-dimensional analogue of **Marching Cubes**, puts its vertices on the grid edges, at the crossing points, and joins them with a segment. If the curve has a sharp corner inside the cell, that segment cuts across it.

Now suppose we also know the normal at each crossing. Each normal determines a tangent line. Intersecting the two tangent lines gives us the corner, even though the corner itself does not lie on a grid edge.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-12-dual-contouring/corner_fit.svg" width="760" height="430" class="zoomable" style="display: block; margin: 0 auto" alt="Two copies of one square cell, crossed by a boundary with a right-angled corner inside the cell. The inside of the shape is shaded and only one grid corner is inside. On the left, a segment joins the two edge crossings and cuts the corner off. On the right, normals at the two crossings define a vertical and a horizontal tangent line, which meet at the corner (0.25, 0.7), where the cell vertex is placed.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 1.</strong> A sharp corner in one cell. Left: Marching Squares | Right: Dual Contouring</figcaption>
</figure>

In **Figure 1**, the shaded region is the inside of the shape, where $f<0$, and the filled grid corner is the only one inside it. On the left, the segment between the two crossings cuts the corner off. On the right, the two tangent lines meet exactly at the corner, and that is where Dual Contouring puts the cell's vertex. The figure shows only how one vertex is placed: joining the vertices of neighboring cells is a separate step.

The same idea works in three dimensions, where tangent lines become tangent planes. Two independent planes locate a line; a third can locate a corner on that line.

The word *dual* refers to the exchange of roles between cells and mesh elements:

| Construction | In 2D | In 3D |
| --- | --- | --- |
| Active grid cell | Supplies one contour vertex | Supplies one mesh vertex |
| Sign-changing interior grid edge | Supplies a segment joining two cell vertices | Supplies a quad joining four cell vertices |

An **active cell** is a cell with at least one crossed edge, and the vertex it supplies is its **cell vertex**. These are the rules for the basic, one-vertex-per-cell version of Dual Contouring on a uniform grid. Vertex positions and connectivity come from different information: tangent constraints determine the first, while the signs at the grid corners determine the second.

# Extracting Hermite Data

Let $f:\mathbb R^d\to\mathbb R$, with $d=2$ or $3$, describe our shape through the zero set

$$
S=\{\mathbf x:f(\mathbf x)=0\}.
$$

We will use $f<0$ for the inside and $f>0$ for the outside. A nonzero isovalue $\tau$ can be handled by replacing $f$ with $f-\tau$.

## Find the Edge Crossings

For a grid edge with endpoints $\mathbf a$ and $\mathbf b$, opposite signs mean

$$
f(\mathbf a)f(\mathbf b)<0.
$$

If $f$ is continuous along the edge, there is at least one zero between the endpoints. Linear interpolation gives the estimate

$$
t=\frac{f(\mathbf a)}{f(\mathbf a)-f(\mathbf b)},
\qquad
\mathbf p=(1-t)\mathbf a+t\mathbf b.
$$

This is the exact crossing of the **linear interpolant** on that edge, not necessarily of the original field. If we can evaluate the original function, we can refine the crossing with bisection. The examples below do that, so their geometry is not limited by linear interpolation of the field.

A sign test has limits. Equal endpoint signs do not prove that the edge has no crossings: it could cross twice. A small closed component could also fit entirely inside a cell without changing any corner signs. The grid must resolve the features we want to extract. A field that is exactly zero at a grid corner needs a tie-breaking rule that every cell sharing that corner applies in the same way.

## Attach a Unit Normal

Where the gradient is nonzero, a normal is

$$
\mathbf n=\frac{\nabla f(\mathbf p)}{\|\nabla f(\mathbf p)\|}.
$$

For sampled fields, the gradient can be estimated with finite differences. For example,

$$
\frac{\partial f}{\partial x}(\mathbf p)
\approx
\frac{f(\mathbf p+h\mathbf e_x)-f(\mathbf p-h\mathbf e_x)}{2h}.
$$

The step $h$ should reflect the field's resolution and numerical accuracy. Normalizing a zero or nearly zero gradient does not produce meaningful geometric information.

The pair $(\mathbf p,\mathbf n)$ is a **Hermite sample**: it tells us both where the surface is and its local orientation. The field need not be a signed distance function. For the sphere field $f(\mathbf x)=\|\mathbf x\|^2-r^2$, the gradient is simply $2\mathbf x$.

A normal may be undefined at a sharp corner itself. That is not a contradiction: samples on the different smooth faces approaching the corner supply distinct tangent constraints. Averaging those normals together before fitting would discard useful information.

Compute each grid-edge sample once and share it with its incident cells. This makes the crossing position, normal, and sign convention consistent across cell boundaries.

# The Quadratic Error Function

For an active cell, collect its $m$ Hermite samples $(\mathbf p_i,\mathbf n_i)$. The tangent plane through $\mathbf p_i$ is

$$
\mathbf n_i^\mathsf T(\mathbf x-\mathbf p_i)=0.
$$

Because $\mathbf n_i$ is a unit vector, the left side is the signed perpendicular distance from $\mathbf x$ to that plane. We would like one point to satisfy all these constraints. On a curved surface, or with noisy data, they may not intersect at a single point. Instead, we minimize

$$
\boxed{Q(\mathbf x)=\sum_{i=1}^{m}
\left[\mathbf n_i^\mathsf T(\mathbf x-\mathbf p_i)\right]^2.}
$$

This is the **quadratic error function**, or **QEF**. It measures distance to the sampled tangent planes, not distance to the samples themselves and not the exact distance to the surface. Consequently, its minimizer need not satisfy $f(\mathbf x)=0$.

If normals are not normalized, their lengths implicitly weight the constraints: doubling a normal multiplies its contribution by four. Deliberate confidence weights are possible, but they should be an explicit choice.

## Matrix Form and the Normal Equations

Put the normals into the rows of a matrix and their plane offsets into a vector:

$$
A=\begin{bmatrix}
\mathbf n_1^\mathsf T\\
\vdots\\
\mathbf n_m^\mathsf T
\end{bmatrix},
\qquad
\mathbf b=\begin{bmatrix}
\mathbf n_1^\mathsf T\mathbf p_1\\
\vdots\\
\mathbf n_m^\mathsf T\mathbf p_m
\end{bmatrix}.
$$

Here $A$ is $m\times d$, not $d\times d$. Then

$$
Q(\mathbf x)=\|A\mathbf x-\mathbf b\|_2^2
=\mathbf x^\mathsf T A^\mathsf T A\mathbf x
-2\mathbf x^\mathsf T A^\mathsf T\mathbf b
+\mathbf b^\mathsf T\mathbf b.
$$

Differentiating gives

$$
\nabla Q(\mathbf x)=2A^\mathsf T(A\mathbf x-\mathbf b),
$$

so an unconstrained minimizer satisfies

$$
A^\mathsf T A\mathbf x=A^\mathsf T\mathbf b.
$$

These equations explain the optimization, but explicitly forming and inverting $A^\mathsf T A$ is a poor default implementation. For a full-column-rank matrix, its condition number is the square of that of $A$. Nearly dependent normals therefore become harder to handle numerically. QR- or SVD-based least-squares methods work with the original constraints more reliably. The paper makes the same point in Section 2.3: instead of $A^\mathsf TA$, it stores each QEF through a QR decomposition of $A$ with $\mathbf b$ appended as a column, which keeps the accuracy of the original constraints.

## A Corner We Can Solve by Hand

In **Figure 1**, the two Hermite samples are

$$
\mathbf p_1=(0.25,0),\quad \mathbf n_1=(-1,0),
\qquad
\mathbf p_2=(1,0.7),\quad \mathbf n_2=(0,1).
$$

The tangent constraints are $x=0.25$ and $y=0.7$, so

$$
Q(x,y)=(x-0.25)^2+(y-0.7)^2.
$$

Its unique minimizer is $(0.25,0.7)$, the exact corner. The average of the crossing positions, $(0.625,0.35)$, would land elsewhere. It is the **directions of the tangent constraints**, rather than the positions alone, that recover the feature.

# Flat Patches and Rank-Deficient Fits

A singular system is not always a failure. It can accurately describe the geometry we sampled.

If every sample lies on $z=5$ and every normal is $(0,0,1)$, then

$$
Q(x,y,z)=m(z-5)^2.
$$

Every point on that plane is a minimizer. The data determine $z$, while leaving $x$ and $y$ free. A minimum-norm solution in world coordinates would choose $(0,0,5)$, even if the cell were far from the origin.

For ideal three-dimensional data, the rank has a useful interpretation:

| Independent normal directions | Rank of $A$ | Remaining freedom among minimizers |
| --- | --- | --- |
| One plane orientation | 1 | A plane of possible positions |
| Two independent orientations | 2 | A line of possible positions |
| Three independent orientations | 3 | A unique position |

A smoothly curved patch can also have rank three. With noisy normals, exact rank is less informative than the sizes of the singular values; this table describes ideal constraints, not a complete feature classifier.

## Anchor the Solution Near the Samples

Let the sample centroid be

$$
\mathbf c=\frac1m\sum_{i=1}^m\mathbf p_i,
$$

and write $\mathbf x=\mathbf c+\mathbf y$. We now solve

$$
\min_{\mathbf y}\|A\mathbf y-(\mathbf b-A\mathbf c)\|^2.
$$

Choosing the minimum-norm displacement $\mathbf y$ selects the minimizer closest to $\mathbf c$. With the Moore–Penrose pseudoinverse,

$$
\boxed{\mathbf x=\mathbf c+A^+(\mathbf b-A\mathbf c).}
$$

This resolves the unconstrained directions without pulling the vertex toward the world's origin. **Figure 2** shows the flat case in two dimensions. Both crossings of the cell $[3,4]\times[2,3]$ lie on the line $y=2.5$ and have the normal $(0,1)$, so every point of that line minimizes $Q$.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-12-dual-contouring/flat_patch.svg" width="760" height="330" class="zoomable" style="display: block; margin: 0 auto" alt="A grid from 0 to 4 with the cell from 3 to 4 by 2 to 3 shaded. Two edge crossings on the line y = 2.5 have upward normals, and the whole line y = 2.5 is marked as minimizers. The minimum-norm solution, (0, 2.5), lies three cells away, directly above the origin. The solution closest to the centroid, (3.5, 2.5), lies in the middle of the cell.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 2.</strong> A flat patch, where the QEF has a whole line of minimizers</figcaption>
</figure>

The minimum-norm solution in world coordinates is the point of the line closest to the origin, $(0,2.5)$, three cells away from the samples. The anchored solution is the centroid itself, $(3.5,2.5)$, in the middle of the cell. Because the centroid is an average of points on the cell's edges, it always lies inside the cell.

For nonempty arrays of positions and **unit** normals, the calculation is short. Here it is with the samples from **Figure 2**:

```python
import numpy as np

points = np.array([[3.0, 2.5], [4.0, 2.5]])
normals = np.array([[0.0, 1.0], [0.0, 1.0]])

center = points.mean(axis=0)
rhs = np.einsum("ij,ij->i", normals, points - center)
offset, _, rank, singular_values = np.linalg.lstsq(normals, rhs, rcond=None)
vertex = center + offset
print(vertex, rank, singular_values)
```

which prints the anchored vertex, the rank of $A$, and its singular values:

```
[3.5 2.5] 1 [1.41421356 0.        ]
```

Computing the right-hand side from $\mathbf p_i-\mathbf c$ also avoids subtracting two large world-coordinate dot products. NumPy's [`lstsq` documentation](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html) describes its rank cutoff and minimum-norm behavior. A larger singular-value cutoff can suppress poorly constrained directions, but it can also remove real geometric detail.

The original paper does the same (Section 2.3): it uses a pseudoinverse that typically truncates singular values smaller than $0.1$, and minimizes the distance to the centroid of the crossing points. Unlike that absolute threshold, NumPy's `rcond` is relative to the largest singular value. The centroid, which they call the **mass point**, and its treatment when QEFs are merged are discussed further by Schaefer and Warren in [*Dual Contouring: “The Secret Sauce”*](https://www.cs.rice.edu/~jwarren/papers/techreport02408.pdf).

# Keeping the Vertex in Its Cell

The unconstrained QEF minimizer can lie outside the cell. Centering the solve improves its behavior but does not impose bounds. If we want the vertex to stay inside a box, the problem is

$$
\min_{\mathbf l\le\mathbf x\le\mathbf u}Q(\mathbf x),
$$

where the inequalities apply coordinate by coordinate.

**Clamping an unconstrained minimizer is generally not the same as solving this constrained problem.** Consider

$$
Q(x,y)=\frac{(x+y-2)^2}{2}+\frac{(x+2y-2)^2}{5}
$$

on $[0,1]^2$. The denominators normalize the two line normals. The unconstrained minimum is $(2,0)$. Clamping produces $(1,0)$, with error $0.7$. Once $x$ is fixed at its upper bound, we should optimize $y$ again:

$$
\frac{d}{dy}Q(1,y)=(y-1)+\frac{4(2y-1)}{5}=0
\quad\Longrightarrow\quad
y=\frac9{13}.
$$

The actual box-constrained minimum is therefore

$$
\left(1,\frac9{13}\right),\qquad Q=\frac1{13}.
$$

**Figure 3** shows why clamping misses it. The level sets of $Q$ are long, thin ellipses centered at $(2,0)$, because the two tangent lines meet at a shallow angle. Clamping moves straight to the nearest point of the cell, regardless of their shape. The constrained minimum is where the smallest level set that still reaches the cell touches it.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-12-dual-contouring/box_constraint.svg" width="760" height="360" class="zoomable" style="display: block; margin: 0 auto" alt="The unit cell next to two tangent lines that meet outside it at (2, 0), the unconstrained minimum. An arrow from (2, 0) to (1, 0) shows clamping, which gives Q = 0.7. A thin ellipse, the level set Q = 1/13, touches the right side of the cell at (1, 9/13), the box-constrained minimum.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 3.</strong> Clamping compared with minimizing the QEF inside the cell</figcaption>
</figure>

The accompanying implementation solves the interior problem and, when necessary, enumerates the box's faces, edges, and corners. Each coordinate can be free, fixed at its lower bound, or fixed at its upper bound: at most $3^3=27$ small subproblems in 3D. It keeps feasible candidates and selects the one with the lowest QEF value. This is a compact way to implement a bounded solver for the examples here.

Bounds are a placement choice, not a topology guarantee. They prevent extreme extrapolation, but they can also restrict the fit, and we will see that cost on a cube in **Figure 8**. The original paper does not bound the vertex: it relies on the truncated pseudoinverse to keep poorly constrained vertices near the centroid. Neither clamping nor a proper constrained solve repairs an incorrect connectivity rule.

# Connectivity: Build Faces Around Crossed Edges

After fitting the cell vertices, we still have only a point cloud. The second stage supplies the segments or faces.

## Two Dimensions

An interior grid edge belongs to two square cells. If its endpoint signs differ, connect those cells' vertices with one contour segment. Enumerate each grid edge once to avoid duplicate segments.

Merely connecting every pair of neighboring active cells is incorrect: their shared edge might not cross the contour at all. The shared edge's sign change is what authorizes the connection.

## Three Dimensions

An interior grid edge belongs to **four** cubes. A sign change creates a quad through their four vertices, ordered cyclically around the edge, as in **Figure 4**.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-12-dual-contouring/edge_to_quad.svg" width="760" height="420" class="zoomable" style="display: block; margin: 0 auto" alt="Four cubes around a shared vertical grid edge. The edge goes from an inside grid corner at the bottom to an outside grid corner at the top, and the surface crosses it in the middle. One vertex in each cube, labeled v0 to v3 in order around the edge, forms a quad around the edge. A dashed diagonal from v0 to v2 splits the quad into two triangles.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 4.</strong> One crossed grid edge gives one quad</figcaption>
</figure>

The crossed edge in **Figure 4** goes from an inside grid corner to an outside one, and the edge crossing between them is its Hermite sample. The quad joins the vertices $v_0,\ldots,v_3$ of the four cubes that share the edge, in order around it. For our negative-inside convention, choose the winding so the face points toward the positive side. Use the same vertex index wherever a cell participates in a face. If a renderer needs triangles, a quad $(v_0,v_1,v_2,v_3)$ can be split along the dashed diagonal into $(v_0,v_1,v_2)$ and $(v_0,v_2,v_3)$. For nonplanar quads, the chosen diagonal affects the displayed geometry.

The complete uniform-grid pipeline is therefore:

```text
for each grid edge with opposite endpoint signs:
    compute and cache its crossing and normal

for each cell incident to a crossed edge:
    collect its cached Hermite samples
    fit one cell vertex

for each crossed interior grid edge:
    gather incident cells in cyclic order
    emit a segment in 2D or an oriented quad in 3D
```

A surface that reaches the sampling box needs an explicit boundary policy. The examples below instead use a box large enough to contain the whole surface.

# A Complete Circle Example

Take

$$
f(x,y)=x^2+y^2-2.5^2
$$

on the grid whose coordinates are $-3,-2,\ldots,3$. At an edge crossing $\mathbf p$, the unit normal is $\mathbf p/2.5$.

The grid contains $6\times6$ cells. Only 20 are active. Solving their QEFs and connecting across crossed edges produces 20 vertices and 20 segments forming a single closed loop, as **Figure 5** shows.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-12-dual-contouring/circle_pipeline.svg" width="760" height="470" class="zoomable" style="display: block; margin: 0 auto" alt="A circle of radius 2.5 on a square grid from -3 to 3. The left panel shows which grid corners are inside, the 20 active cells, and the edge crossings with their outward normals. The right panel shows the closed polygon of 20 cell vertices, close to the dashed circle, with an enlarged view of the cell from 1 to 2 in both coordinates. There, the tangent lines at the crossings (1.5, 2) and (2, 1.5) meet at the cell vertex (25/14, 25/14), just outside the circle.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 5.</strong> The circle on a 6 × 6 grid. Left: Hermite data | Right: the contour, with one cell enlarged</figcaption>
</figure>

The same samples supply the local fits and the crossing-based connectivity. The fitted polygon follows the dashed circle closely, but its vertices are not constrained to lie on it. The enlarged view shows the cell $[1,2]\times[1,2]$. Its two crossings are $(1.5,2)$ and $(2,1.5)$, and their tangent lines are

$$
1.5x+2y=6.25,
\qquad
2x+1.5y=6.25.
$$

Subtracting the equations gives $x=y$, and hence

$$
\mathbf x=\left(\frac{25}{14},\frac{25}{14}\right).
$$

This point lies inside the cell but just outside the circle, at distance $25\sqrt2/14\approx2.525$ from the origin. It is exactly the intersection of the two tangent lines. That small example makes the QEF's objective concrete: agreement with tangent constraints does not mean projection onto the original surface.

# Sharp Corners: A Rotated Square

The circle is smooth, so it does not show what the normals are for. Let's replace it with a square that does not line up with the grid. For a square of half-width $s$, rotation $R$, and center $\mathbf c$, a convenient field is

$$
f(\mathbf x)=\left\|R^\mathsf T(\mathbf x-\mathbf c)\right\|_\infty-s,
$$

where $\|\cdot\|_\infty$ is the largest absolute value of a coordinate, here in the square's own frame. The field is negative inside the square and zero on its boundary, and on each side its gradient is that side's outward unit normal. We use $s=1.8$, a rotation by $20^\circ$, $\mathbf c=(0.1,0.05)$, and the same grid as the circle.

**Figure 6** compares Marching Squares and Dual Contouring on exactly the same crossings.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-12-dual-contouring/square_comparison.svg" width="760" height="460" class="zoomable" style="display: block; margin: 0 auto" alt="A square rotated by 20 degrees on the grid from -3 to 3, with the same edge crossings in both panels and the top corner enlarged. On the left, Marching Squares joins the crossings in each cell, and its polygon cuts off all four corners. On the right, the Dual Contouring polygon has a vertex exactly at each corner of the square.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 6.</strong> A rotated square, with its top corner enlarged. Left: Marching Squares | Right: Dual Contouring</figcaption>
</figure>

Both contours have 20 segments. Marching Squares joins the two crossings in each active cell, so it cuts off every corner of the square. Dual Contouring reproduces all four corners exactly. In two dimensions this is not luck. Each side that leaves a corner's cell has to cross one of the cell's edges, so if the two sides leave through different edges, the cell has one sample from each side, and the two tangent lines meet at the corner.

# From the Circle to a Sphere

Now use the same grid in three dimensions:

$$
f(x,y,z)=x^2+y^2+z^2-2.5^2.
$$

There are $6^3=216$ cells. The implementation produces **128 vertices and 126 quads**, shown in **Figure 7**.

<figure style="margin: 1.5rem auto; max-width: 480px">
<img src="{static}/images/2026-10-12-dual-contouring/sphere_mesh.svg" width="480" height="420" class="zoomable" style="display: block; margin: 0 auto" alt="A coarse, shaded quadrilateral approximation of a sphere, with 128 cell vertices and 126 quadrilateral faces.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 7.</strong> The sphere on a 6 × 6 × 6 grid</figcaption>
</figure>

Every face in **Figure 7** comes from one sign-changing grid edge. For this mesh, every undirected edge belongs to exactly two faces, adjacent faces traverse a shared edge in opposite directions, and both display triangles of every quad face outward. It has 252 distinct quad edges, so

$$
V-E+F=128-252+126=2,
$$

as expected for a sphere. These are useful checks on this example, not a proof that the same algorithm handles every sign configuration correctly.

## Sharp Edges: A Rotated Cube

The cube is the three-dimensional version of the square: the same field, with a $3\times3$ rotation. We use half-width $1.6$, rotations by $0.5$, $0.6$, and $0.3$ radians about the $x$, $y$, and $z$ axes, and the same grid as the sphere. The mesh has 84 vertices and 82 quads. It is closed in the same sense as the sphere: every edge belongs to two quads, and $V-E+F=84-164+82=2$.

Unlike the square, the cube does not come out exact. **Figure 8** shows two versions of it that differ only in where the vertices are placed.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-12-dual-contouring/cube_bounds.svg" width="760" height="430" class="zoomable" style="display: block; margin: 0 auto" alt="Two meshes of the same rotated cube, drawn over the dashed edges and dotted corners of the exact cube. On the left, with vertices kept in their cells, several corners are cut off and the mesh pulls away from the exact edges near them. On the right, with unconstrained vertices, the mesh follows every exact edge and reaches every corner.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 8.</strong> A rotated cube with one set of quads. Left: vertices kept in their cells | Right: unconstrained vertices</figcaption>
</figure>

With the vertices kept in their cells, on the left of **Figure 8**, only 4 of the 8 corners are reproduced, and 8 of the 84 vertices lie off the surface, up to $0.115$ inside the cube. Without bounds, on the right, every corner is exact and every vertex lies on the cube. The connectivity is identical: the same 82 quads, with their vertices in different places.

The reason is that Hermite samples come only from grid edges. In 2D, a side that leaves a cell has to cross one of its edges. In 3D, a face of the cube can leave a cell through the middle of a cell face, without crossing any of the cell's twelve edges. For each of the four cut corners, the cell that contains the corner sees only two of the cube's three faces, or none at all when only the tip of the corner pokes into it. A neighboring cell sees all three, and its QEF has its minimum exactly at the corner, outside that neighbor. Bounds keep the neighbor's vertex in its own cell, so the corner is lost. Without them, 28 of the 84 vertices leave their cells, and the cube comes out right.

In **Figure 9**, you can rotate the sphere and both cubes. The buttons switch between the meshes, and the legend can show the cell vertices and the exact shape.

<figure style="margin: 1.5rem auto; max-width: 100%">
<iframe src="{static}/code/2026-10-12-dual-contouring/sphere_mesh.html" title="Interactive Dual Contouring meshes of a sphere and a rotated cube" loading="lazy" style="display: block; width: 100%; height: 700px; box-sizing: border-box; border: 1px solid #dce2e8; border-radius: 10px"></iframe>
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 9.</strong> The sphere and both cubes, interactive</figcaption>
</figure>

Drag to rotate a mesh, and scroll to zoom. You can also [open the interactive figure separately]({static}/code/2026-10-12-dual-contouring/sphere_mesh.html).

## Run the Examples

The [contour implementation]({static}/code/2026-10-12-dual-contouring/dual_contouring.py) requires only NumPy. The [figure generator]({static}/code/2026-10-12-dual-contouring/make_figures.py) additionally uses Matplotlib and Plotly. From the repository root, with those dependencies installed:

```bash
python content/code/2026-10-12-dual-contouring/dual_contouring.py
python content/code/2026-10-12-dual-contouring/make_figures.py
python content/code/2026-10-12-dual-contouring/test_dual_contouring.py
```

!!! note
    The figures were generated with Python 3.12, NumPy 2.5, Matplotlib 3.11, and Plotly 7.2.

The first command prints the size of every example mesh in this post:

```
Circle: 20 vertices, 20 segments
Sphere: 128 vertices, 126 quads
Square: 20 vertices, 20 segments
Cube, bounded: 84 vertices, 82 quads
Cube, unbounded: 84 vertices, 82 quads
Two circles: 23 vertices, 24 segments
```

The second regenerates the SVG figures and the self-contained interactive HTML. The [geometry checks]({static}/code/2026-10-12-dual-contouring/test_dual_contouring.py) cover the corner fit, a translated planar patch, the constrained minimization example, a connected circle loop, and sphere meshes at two resolutions.

This is deliberately a small **uniform-grid** implementation. It refines bracketed crossings by bisection, normalizes gradients, solves QEFs within cell bounds unless asked not to, and emits connectivity from cached crossed edges. It rejects exact grid-corner zeros and surfaces crossing the sampling-box boundary. It assumes at most one crossing per edge and does not resolve ambiguous topology or implement octree simplification.

{% include_code_collapsible 2026-10-12-dual-contouring/dual_contouring.py lang:python :hideall: %}

# What Changes on an Adaptive Octree?

Uniform grids spend the same resolution everywhere. An octree allows eight child cells to be represented by a larger parent where sufficient detail can be retained. In the original paper, adaptivity is a central part of the method, rather than a later add-on.

The QEFs can be combined:

$$
Q_{\text{parent}}(\mathbf x)=\sum_j Q_j(\mathbf x).
$$

A candidate parent vertex is evaluated against that combined error, optionally together with topology checks, before accepting a collapse. A small residual measures agreement with tangent planes; it is not by itself a bound on surface distance or a guarantee that a thin component survives.

At transitions between coarse and fine cells, connectivity must follow the octree's **minimal edges**, rather than treating each leaf independently as a uniform cube. A minimal edge is an edge of a leaf that does not properly contain an edge of a neighboring leaf. Its incident leaf vertices form the corresponding polygon. Where a coarse leaf shares a face with four finer ones, the minimal edges in the middle of that face belong to only three cubes, so their polygons are triangles instead of quads. Ju and colleagues describe the recursive traversal in [Section 3.2 of the original paper](https://www.cs.rice.edu/~jwarren/papers/dualcontour.pdf).

# Crack-Free Does Not Mean Manifold

Three properties should be kept separate:

- **Crack-free connectivity:** neighboring pieces share their boundaries, without accidental gaps at cell or resolution transitions.
- **Manifold topology:** each point has a neighborhood like a disk for a closed surface. In particular, each mesh edge belongs to two faces, and the faces around each vertex form a single fan.
- **Geometric validity:** the realized faces do not fold over or intersect in unwanted ways.

A mesh can have no boundary gaps and still contain a non-manifold edge or a pinched vertex. One vertex per cell is particularly restrictive when several separate surface pieces pass through the same cell. **Figure 10** shows the smallest example: two circles of radius $1.8$, centered at $(-1.5,-1.5)$ and $(1.5,1.5)$, on a grid shifted by half a cell.

<figure style="margin: 1.5rem auto; max-width: 760px">
<img src="{static}/images/2026-10-12-dual-contouring/two_circles.svg" width="760" height="470" class="zoomable" style="display: block; margin: 0 auto" alt="Two separate circles on a grid from -3.5 to 3.5 that both pass through the central cell from -0.5 to 0.5. In that cell, the lower-left and upper-right grid corners are inside different circles and the other two are outside, so all four of its edges are crossed. On the right, the single vertex of that cell joins four segments, and the two circles become one figure-eight contour.">
<figcaption style="text-align: center; font-size: 0.9em; color: #5f5e5a"><strong>Figure 10.</strong> Two separate circles that pass through one cell. Left: Hermite data | Right: the contour</figcaption>
</figure>

In the outlined cell, two opposite grid corners are inside different circles and the other two are outside, so all four of its edges are crossed. Its one vertex has to serve all four crossings, so it joins four segments, and the two circles become a figure eight: 23 vertices and 24 segments instead of two separate loops. A finer grid would separate them, but no choice of vertex position can.

The same happens in three dimensions on a cell face with alternating corner signs. The paper notes that some sign configurations of a cube make the dual contour non-manifold, and that they correspond to the "ambiguous" configurations of cube-based methods (Section 4.1). Our cube shows it, too: rotated by $0.3$, $-0.4$, and $0.5$ radians instead, it produces two mesh edges that are each shared by four quads, and both sit on cell faces whose corner signs alternate.

Schaefer, Ju, and Warren's [*Manifold Dual Contouring*](https://profiles.wustl.edu/en/publications/manifold-dual-contouring/) addresses manifoldness during adaptive simplification through additional topology-aware machinery. That guarantee should not be attributed to the basic one-vertex-per-cell construction.

For practical use, accurate Hermite samples, a stable QEF solve, and correct connectivity are all necessary. Refinement or a topology-aware variant is needed when the cell representation cannot express the local surface. Adjusting vertex positions alone cannot recover components that sampling never detected. Keeping the two steps distinct also tells us where to look when a mesh is wrong:

- **A rounded or cut corner**: inspect the Hermite data and the fit, including whether bounds moved the vertex.
- **Extra connections or missing faces**: inspect the crossed-edge traversal.
- **Merged sheets**: check whether one vertex per cell can represent them at all.

# Conclusion

Dual Contouring splits contouring into two questions: the QEF asks where a vertex best agrees with the local tangent planes, and the signed grid asks which vertices belong to the same face. At a sharp corner, independent tangent constraints meet at a precise point; on a flat patch, they leave freedom that has to be resolved sensibly; and where one vertex per cell is too little, no vertex placement can repair the connectivity. Keeping the two questions apart is what makes both the mathematics and the implementation easy to reason about.

# References

1. Tao Ju, Frank Losasso, Scott Schaefer, and Joe Warren, [*Dual Contouring of Hermite Data*](https://www.cs.rice.edu/~jwarren/papers/dualcontour.pdf), SIGGRAPH 2002, *ACM Transactions on Graphics* **21**(3), pp. 339–346.
2. Scott Schaefer and Joe Warren, [*Dual Contouring: “The Secret Sauce”*](https://www.cs.rice.edu/~jwarren/papers/techreport02408.pdf). Implementation details, QEF representations, and mass-point handling of rank-deficient fits.
3. Scott Schaefer, Tao Ju, and Joe Warren, [*Manifold Dual Contouring*](https://profiles.wustl.edu/en/publications/manifold-dual-contouring/), *IEEE Transactions on Visualization and Computer Graphics* **13**(3), 2007, pp. 610–619.
4. NumPy, [`numpy.linalg.lstsq`](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html), for the least-squares solver used in the examples.

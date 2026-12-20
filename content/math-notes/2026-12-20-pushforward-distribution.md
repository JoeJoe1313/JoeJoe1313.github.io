---
Title: Pushforward Distribution
Date: 2026-12-20 08:00
Category: Statistics
Tags: statistics, probability, python, math-notes
Slug: pushforward-distribution
Status: published
---

**A pushforward distribution is the distribution you get by drawing a random input and passing it through a function.** It is a [pushforward measure]({filename}/math-notes/2026-12-20-pushforward-measure.md) whose starting measure is a probability distribution. Simulation, inverse transform sampling, and normalizing flows are all built on it.

## How is it defined?

Let $X$ be a random variable with values in $\mathbb{R}^d$ and distribution $P_X$, so $P_X(A) = \mathbb{P}(X \in A)$. Let $T: \mathbb{R}^d \to \mathbb{R}^k$ be a measurable function. The distribution of $Y = T(X)$ is the **pushforward of $P_X$ by $T$**:

$$
P_Y(B) = \mathbb{P}(T(X) \in B) = P_X\left(T^{-1}(B)\right) = T_\#P_X(B),
$$

where $T^{-1}(B)$ is the set of inputs that $T$ sends into $B$. The distribution $P_X$ is a pushforward too: it is $X_\#\mathbb{P}$, the probability $\mathbb{P}$ carried to $\mathbb{R}^d$ by the function $X$.

The example in this note is $U \sim \text{Uniform}(0, 1)$ and $T(u) = u^2$. What is the distribution of $Y = U^2$?

## How do I sample from it?

Draw inputs and apply $T$. You don't need a formula for the result:

```python
import numpy as np

rng = np.random.default_rng(0)
u = rng.random(1_000_000)  # draws from Uniform(0, 1)
y = u**2  # draws from the pushforward

edges = [0, 1 / 16, 1 / 4, 9 / 16, 1]
print("mean:", y.mean().round(3))
print("share per bin:", (np.histogram(y, edges)[0] / y.size).round(3))
print("density:", np.histogram(y, edges, density=True)[0].round(3))
```

```text
mean: 0.334
share per bin: [0.25 0.25 0.25 0.25]
density: [4.    1.334 0.798 0.572]
```

The same idea gives expectations, because $\mathbb{E}[g(Y)] = \mathbb{E}[g(T(X))]$. Here the exact mean is $\mathbb{E}[Y] = \int_0^1 u^2 \, du = 1/3$, close to the simulated 0.334.

The four bins have very different widths, yet each one holds a quarter of the draws. The reason is their preimages: $U^2$ lies between $1/16$ and $1/4$ exactly when $U$ lies between $1/4$ and $1/2$. The bins are the images of four equal quarters of $(0, 1)$.

## How do I find its density?

Start from the distribution function. For $0 < y < 1$,

$$
F_Y(y) = \mathbb{P}(U^2 \leq y) = \mathbb{P}(U \leq \sqrt{y}) = \sqrt{y},
\qquad
f_Y(y) = F_Y'(y) = \frac{1}{2\sqrt{y}}.
$$

There is a general formula for this. If $X$ has density $f_X$, and $T$ is one-to-one and continuously differentiable with a derivative that is never zero on the range of $X$, then

$$\label{eq:1}
f_Y(y) = \frac{f_X(x)}{|T'(x)|} \quad \text{with } x = T^{-1}(y). \tag{1}
$$

When $X$ and $Y$ both have $d$ dimensions, the absolute value of the Jacobian determinant, $|\det J_T(x)|$, replaces $|T'(x)|$. In the example, $f_U = 1$ and $T'(u) = 2u = 2\sqrt{y}$, which gives $1/(2\sqrt{y})$ again.

The derivative says how much $T$ stretches. Where $|T'| < 1$, it squeezes inputs together and the density goes up. Where $|T'| > 1$, it spreads them out and the density goes down. Here $T'(u) = 2u$ is 1 at $u = 1/2$, so the density of $Y$ is above 1 to the left of $y = 1/4$ and below 1 to the right, as **Figure 1** shows.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-20-pushforward-distribution/uniform_squared_density.svg" width="760" height="390" class="zoomable" style="display: block; margin: 0 auto" alt="Two density plots at the same scale. Left: the uniform density split into four blocks, a to d, each 1/4 wide and 1 high. Right: after squaring, block a is narrow and 4 high, and blocks b, c, and d are wider and lower, down to 4/7. The curve of the exact density, 1 over 2 times the square root of y, runs through the blocks."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 1.** Squaring keeps the area of each block and changes its width, so its height has to change. The heights on the right are the densities printed by the code.</figcaption>
</figure>

If $T$ isn't one-to-one, add up $\eqref{eq:1}$ over all the inputs that give the same $y$. Take $V \sim \text{Uniform}(-1, 1)$, with density $1/2$. Both $\sqrt{y}$ and $-\sqrt{y}$ square to $y$, so the density of $V^2$ is

$$
\frac{1/2}{2\sqrt{y}} + \frac{1/2}{2\sqrt{y}} = \frac{1}{2\sqrt{y}}.
$$

$U^2$ and $V^2$ have the same distribution, although $U$ and $V$ don't.

## What should I watch out for?

- **Substituting without the Jacobian gives the wrong density.** Putting $u = \sqrt{y}$ into $f_U$ gives $f_U(\sqrt{y}) = 1$, as if $Y$ were uniform. Here the mistake even integrates to 1, so checking the total doesn't catch it. Compare with a histogram of samples instead.
- **The mean doesn't pass through the function.** $\mathbb{E}[T(U)] = 1/3$, but $T(\mathbb{E}[U]) = 1/4$. They agree when $T$ is linear plus a constant, and not in general.
- **The result may have no density.** For $T(u) = \max(u, 1/2)$, half of the probability lands on the single point $1/2$. A function into more dimensions has the same problem: the points $(u, u^2)$ lie on a curve, which has zero area in the plane. You can still sample from both.

## When is it useful?

- **Inverse transform sampling** chooses $T$ to get a distribution you want. For $\lambda > 0$, $T(u) = -\ln(1 - u)/\lambda$ turns a uniform variable into an exponential one with rate $\lambda$, since $\mathbb{P}(T(U) \leq y) = \mathbb{P}(U \leq 1 - e^{-\lambda y}) = 1 - e^{-\lambda y}$.
- **Normalizing flows** learn $T$ from data. They use invertible functions whose Jacobian determinant is cheap to compute, so $\eqref{eq:1}$ gives the density of every sample. See Section 2.1 of [Normalizing Flows for Probabilistic Modeling and Inference](https://arxiv.org/abs/1912.02762).
- **Uncertainty propagation** pushes a distribution over the inputs of a model through the model, to see how uncertain its output is.

If you need samples or averages, draw inputs and apply $T$, which works for any measurable function. Use $\eqref{eq:1}$ when you need the density itself, for example for a likelihood, and check first that $T$ is one-to-one.

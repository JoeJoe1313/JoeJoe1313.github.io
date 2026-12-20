---
Title: Pushforward Measure
Date: 2026-12-20 07:00
Category: Mathematics
Tags: mathematics, measure-theory, probability, math-notes
Slug: pushforward-measure
Status: published
---

**A pushforward measure is what a measure on one space becomes when a function carries it to another space: each set in the target gets the measure of all the points that land in it.** It is also called the *image measure*. When the starting measure is a probability, the result is the [pushforward distribution]({filename}/math-notes/2026-12-20-pushforward-distribution.md) of a random variable.

## How is it defined?

Take a measure space $(X, \Sigma_X, \mu)$, a measurable space $(Y, \Sigma_Y)$, and a function $T: X \to Y$. Here $\Sigma_X$ and $\Sigma_Y$ are the $\sigma$-algebras, the collections of sets that can be measured. The *preimage* of a set $B \subseteq Y$ is the set of points that $T$ sends into it, $T^{-1}(B) = \{x \in X : T(x) \in B\}$. We need $T$ to be *measurable*, which means that $T^{-1}(B) \in \Sigma_X$ for every $B \in \Sigma_Y$. Then the **pushforward of $\mu$ by $T$** is the measure $T_\#\mu$ on $Y$ given by

$$\label{eq:1}
T_\#\mu(B) = \mu\left(T^{-1}(B)\right) \quad \text{for every } B \in \Sigma_Y. \tag{1}
$$

Some authors write $T_*\mu$ or $\mu \circ T^{-1}$. The function $T$ doesn't need an inverse, because a preimage exists for any function.

This is a measure because preimages respect set operations. If $B_1, B_2, \ldots$ are disjoint, their preimages are disjoint too, and the preimage of the union is the union of the preimages. So $T_\#\mu$ is countably additive because $\mu$ is. The total mass doesn't change either: $T^{-1}(Y) = X$, so $T_\#\mu(Y) = \mu(X)$.

## What does it look like on a small example?

Roll a fair die. Here $X = \{1, \ldots, 6\}$, and $\mu$ gives each face the mass $1/6$. Let $T(x) = (x - 3)^2$, the squared distance from 3. Faces 2 and 4 both land on 1, and faces 1 and 5 both land on 4, so their masses add up:

| $y$ | Faces that land on $y$ | $T_\#\mu(\{y\})$ |
| --- | --- | --- |
| 0 | 3 | $1/6$ |
| 1 | 2 and 4 | $2/6$ |
| 4 | 1 and 5 | $2/6$ |
| 9 | 6 | $1/6$ |

To measure a larger set, go back to its preimage. For $B = \{0, 1\}$ it is $T^{-1}(B) = \{2, 3, 4\}$, so $T_\#\mu(B) = 3/6$, as **Figure 1** shows.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-20-pushforward-measure/die_pushforward.svg" width="760" height="410" class="zoomable" style="display: block; margin: 0 auto" alt="Six die faces on the left, each with mass 1/6, and arrows to the values 0, 1, 4, and 9 on the right. Face 3 goes to 0, faces 2 and 4 to 1, faces 1 and 5 to 4, and face 6 to 9. The set B with 0 and 1 is marked on the right, and its preimage, faces 2, 3, and 4, on the left. Both have mass 3/6."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 1.** The mass moves along the arrows, and none is lost. The measure of $B$ is the measure of everything that points into it.</figcaption>
</figure>

## How do I integrate against it?

Pull the function back instead of computing the new measure. The **change of variables formula** says that for a measurable $g: Y \to \mathbb{R}$,

$$\label{eq:2}
\int_Y g \, d(T_\#\mu) = \int_X g \circ T \, d\mu, \tag{2}
$$

whenever $g \geq 0$ or $g \circ T$ is integrable with respect to $\mu$. Measures go forward along $T$, and functions go back.

On the die with $g(y) = y$, the left side uses the table above:

$$
0 \cdot \tfrac{1}{6} + 1 \cdot \tfrac{2}{6} + 4 \cdot \tfrac{2}{6} + 9 \cdot \tfrac{1}{6} = \tfrac{19}{6}.
$$

The right side averages $T$ over the six faces, without using the table:

$$
\tfrac{1}{6}\left(4 + 1 + 0 + 1 + 4 + 9\right) = \tfrac{19}{6}.
$$

The proof follows the way the integral is built. If $g$ is the indicator of a set $B$, then $\eqref{eq:2}$ is the definition $\eqref{eq:1}$. Linearity gives it for simple functions, monotone convergence for nonnegative functions, and splitting into positive and negative parts for the rest. Durrett writes this out for probability measures in [Probability: Theory and Examples](https://sites.math.duke.edu/~rtd/PTE/PTE5_011119.pdf), Theorem 1.6.9, and the same steps work for any measure.

## What should I watch out for?

- **The definition needs the preimage, not the image.** Suppose we tried to give $T(A)$ the mass $\mu(A)$. On the die, $A = \{2\}$ would give the point 1 the mass $1/6$, while $A = \{2, 4\}$ would give the same point $2/6$. Only the preimage counts everything that lands there.
- **A density can disappear.** Take Lebesgue measure on $[0, 1]$, which has density 1, and a constant function $T(x) = c$. The pushforward is a point mass at $c$, which has no density. When a density does survive, it picks up a Jacobian factor, as in the [note on distributions]({filename}/math-notes/2026-12-20-pushforward-distribution.md).
- **An infinite measure can become useless.** Project Lebesgue measure on the plane onto the first coordinate. The preimage of an interval is an infinite strip, so every interval of positive length gets infinite measure. Finite measures don't have this problem, because the total mass is preserved.
- **Different functions can give the same pushforward.** On the die, $x \mapsto 7 - x$ only swaps faces, so it gives back $\mu$, as the identity does. Knowing $\mu$ and $T_\#\mu$ isn't enough to find $T$.

## Where does it appear?

- **Probability.** The distribution of a random variable $X$ is the pushforward of the probability $\mathbb{P}$ by $X$, and a marginal distribution is the pushforward of a joint one by a projection.
- **Optimal transport.** Many functions can push $\alpha$ to $\beta$. Monge's problem asks for the one with the lowest transport cost, under the constraint $T_\#\alpha = \beta$. See Remark 2.7 in [Computational Optimal Transport](https://arxiv.org/abs/1803.00567).
- **Dynamical systems.** A measure is *invariant* under $T$ if $T_\#\mu = \mu$, like the fair die under $x \mapsto 7 - x$.

If you only need integrals, use $\eqref{eq:2}$ and never compute $T_\#\mu$. Work it out when you need the measure itself, such as the probability of a set or a density.

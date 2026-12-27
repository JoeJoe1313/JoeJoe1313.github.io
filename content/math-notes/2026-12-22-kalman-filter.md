---
Title: Kalman Filter
Date: 2026-12-22 17:00
Category: Statistics
Tags: statistics, econometrics, finance, python, math-notes
Slug: kalman-filter
Status: published
---

**A Kalman filter estimates a quantity that changes over time and that you can only measure with noise: it predicts the next value from a model, and then corrects the prediction with each new measurement.** The note on [linear factor models]({filename}/math-notes/2026-12-20-linear-factor-models.md) holds the beta of a stock constant, and warns that betas change. Here, a Kalman filter tracks one that does.

## What is the model?

The quantity you want is the **state** $\mathbf{x}_t$, a vector of length $n$. You never see it. In each period $t = 1, \ldots, T$ you see a **measurement** $\mathbf{y}_t$, a vector of length $m$. Two equations connect them:

$$\label{eq:1}
\mathbf{x}_t = \mathbf{A}\mathbf{x}_{t-1} + \boldsymbol{\eta}_t, \qquad
\mathbf{y}_t = \mathbf{H}_t\mathbf{x}_t + \boldsymbol{\varepsilon}_t. \tag{1}
$$

- The $n \times n$ matrix $\mathbf{A}$ says how the state moves from one period to the next, and $\boldsymbol{\eta}_t$ is the random part of that move.
- The $m \times n$ matrix $\mathbf{H}_t$ says how the state shows up in the measurement, and $\boldsymbol{\varepsilon}_t$ is the measurement noise.

This is a *linear Gaussian state space model*. It makes three assumptions:

1. $\mathbf{A}$, $\mathbf{H}_t$, and the covariance matrices $\mathbf{Q}$ of $\boldsymbol{\eta}_t$ and $\mathbf{R}$ of $\boldsymbol{\varepsilon}_t$ are known.
2. The noises have mean zero, and are independent over time, of each other, and of the starting state $\mathbf{x}_0$.
3. The noises and $\mathbf{x}_0$ are normally distributed.

The third one, together with the linear equations, does the work. It makes the distribution of the state normal at every step, so a mean and a covariance matrix describe it completely.

## How does it work?

Write $\widehat{\mathbf{x}}_{t|s}$ for the estimate of $\mathbf{x}_t$ from the measurements up to period $s$, and $\mathbf{P}_{t|s}$ for the covariance matrix of its error. You choose $\widehat{\mathbf{x}}_{0|0}$ and $\mathbf{P}_{0|0}$ to start. Each period then has two steps.

**Predict.** Move the estimate forward with the model. The uncertainty grows by $\mathbf{Q}$:

$$
\begin{aligned}
\widehat{\mathbf{x}}_{t|t-1} &= \mathbf{A}\widehat{\mathbf{x}}_{t-1|t-1}, \\
\mathbf{P}_{t|t-1} &= \mathbf{A}\mathbf{P}_{t-1|t-1}\mathbf{A}^\top + \mathbf{Q}.
\end{aligned}
$$

**Update.** Compare the measurement with its prediction. The difference is the **innovation** $\mathbf{e}_t$, with covariance matrix $\mathbf{S}_t$:

$$
\mathbf{e}_t = \mathbf{y}_t - \mathbf{H}_t\widehat{\mathbf{x}}_{t|t-1}, \qquad
\mathbf{S}_t = \mathbf{H}_t\mathbf{P}_{t|t-1}\mathbf{H}_t^\top + \mathbf{R}.
$$

Then move the estimate by a part of the innovation. The $n \times m$ matrix $\mathbf{K}_t$, the **Kalman gain**, says how large a part:

$$
\mathbf{K}_t = \mathbf{P}_{t|t-1}\mathbf{H}_t^\top\mathbf{S}_t^{-1}, \qquad
\widehat{\mathbf{x}}_{t|t} = \widehat{\mathbf{x}}_{t|t-1} + \mathbf{K}_t\mathbf{e}_t.
$$

The measurement can only reduce the uncertainty, never increase it. With $\mathbf{I}$ for the $n \times n$ identity matrix,

$$\label{eq:2}
\mathbf{P}_{t|t} = (\mathbf{I} - \mathbf{K}_t\mathbf{H}_t)\mathbf{P}_{t|t-1}. \tag{2}
$$

Under the three assumptions, the state given all measurements so far has exactly the distribution $N(\widehat{\mathbf{x}}_{t|t}, \mathbf{P}_{t|t})$. The idea of the proof is that, before you see $\mathbf{y}_t$, the state and the measurement are jointly normal, and the update is the formula for the conditional distribution of one part of a normal vector given the other. Theorem 4.2 in Särkkä's [Bayesian Filtering and Smoothing](https://users.aalto.fi/~ssarkka/pub/cup_book_online_20131111.pdf) has the full proof. The filter is from [Kalman (1960)](https://doi.org/10.1115/1.3662552).

Other texts write $\mathbf{F}$ or $\boldsymbol{\Phi}$ for $\mathbf{A}$, and $\widehat{\mathbf{x}}_t^-$ for the prediction $\widehat{\mathbf{x}}_{t|t-1}$.

## What does it look like in numbers?

Birch is the invented stock from the note on factor models, with a specific variance of 4. Now let its beta $\beta_t$ follow a random walk:

$$
\beta_t = \beta_{t-1} + \eta_t, \qquad r_t = f_t \beta_t + \varepsilon_t,
$$

where $r_t$ is the return of Birch and $f_t$ the return of the market in month $t$. Both are in percent and in excess of the risk-free rate, and alpha is set to zero to keep a single state. This is $\eqref{eq:1}$ with $n = m = 1$, $A = 1$, $H_t = f_t$, and $R = 4$. The market return is observed, so $H_t$ is known. Take $Q = 0.01$, so beta moves by about 0.1 a month, and start from $\widehat{\beta}_{0|0} = 1$ with variance $P_{0|0} = 0.24$.

In month 1 the market returns 4% and Birch 7%:

- **Predict.** Beta stays at 1, and its variance grows to $0.24 + 0.01 = 0.25$.
- **Innovation.** The predicted return is $4 \cdot 1 = 4$, so $e_1 = 7 - 4 = 3$, with variance $S_1 = 4^2 \cdot 0.25 + 4 = 8$.
- **Gain.** $K_1 = 0.25 \cdot 4 / 8 = 0.125$.
- **Update.** Beta becomes $1 + 0.125 \cdot 3 = 1.375$, and its variance falls to $(1 - 0.125 \cdot 4) \cdot 0.25 = 0.125$.

There is a second way to get this. The return alone suggests a beta of $7/4 = 1.75$, with variance $R / f_1^2 = 4/16 = 0.25$. That is as uncertain as the prediction, so the update lands exactly halfway between 1 and 1.75. In general, it is an average of the two, and the more certain one gets more weight.

The same steps for month 1 and two more invented months:

|  | <span style="word-break: normal">Month 1</span> | <span style="word-break: normal">Month 2</span> | <span style="word-break: normal">Month 3</span> |
| --- | --- | --- | --- |
| <span style="word-break: normal">Market return $f_t$</span> | <span style="word-break: normal">4</span> | <span style="word-break: normal">0</span> | <span style="word-break: normal">−4</span> |
| <span style="word-break: normal">Birch return $r_t$</span> | <span style="word-break: normal">7</span> | <span style="word-break: normal">−1</span> | <span style="word-break: normal">−3</span> |
| <span style="word-break: normal">Predicted variance $P_{t \vert t-1}$</span> | <span style="word-break: normal">0.250</span> | <span style="word-break: normal">0.135</span> | <span style="word-break: normal">0.145</span> |
| <span style="word-break: normal">Innovation $e_t$</span> | <span style="word-break: normal">3.0</span> | <span style="word-break: normal">−1.0</span> | <span style="word-break: normal">2.5</span> |
| <span style="word-break: normal">Its variance $S_t$</span> | <span style="word-break: normal">8.00</span> | <span style="word-break: normal">4.00</span> | <span style="word-break: normal">6.32</span> |
| <span style="word-break: normal">Gain $K_t$</span> | <span style="word-break: normal">0.125</span> | <span style="word-break: normal">0</span> | <span style="word-break: normal">−0.092</span> |
| <span style="word-break: normal">Updated beta $\widehat{\beta}_{t \vert t}$</span> | <span style="word-break: normal">1.375</span> | <span style="word-break: normal">1.375</span> | <span style="word-break: normal">1.146</span> |
| <span style="word-break: normal">Updated variance $P_{t \vert t}$</span> | <span style="word-break: normal">0.125</span> | <span style="word-break: normal">0.135</span> | <span style="word-break: normal">0.092</span> |

In month 2 the market doesn't move, so the return of Birch says nothing about its beta. The gain is 0, and only the uncertainty changes. A missing measurement works the same way: predict, and skip the update. In month 3 Birch falls by less than the predicted 5.5%, and the estimate of beta goes down. **Figure 1** shows both views.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-22-kalman-filter/predict_and_update.svg" width="760" height="370" class="zoomable" style="display: block; margin: 0 auto" alt="Left: three bell curves for the beta of Birch in month 1. The prediction is centered at 1 and the curve from the return alone at 1.75, with the same width. The update is centered between them at 1.375, and is narrower and taller. Right: predicted and updated betas for months 1 to 3 with bars of two standard deviations. The bar shrinks with the update in months 1 and 3, and stays the same in month 2."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 1.** Combining two uncertain values gives one that is more certain than either. The bars on the right reach two standard deviations to each side.</figcaption>
</figure>

The same three months in code:

```python
import numpy as np


def filter_beta(factor, returns, beta, P, Q, R):
    """Track one beta. Return estimates, variances, and log-likelihood."""
    betas, variances, loglik = [], [], 0.0
    for f, r in zip(factor, returns):
        P = P + Q  # predict: same beta, less certain
        e = r - f * beta  # innovation
        S = f * P * f + R  # variance of the innovation
        K = P * f / S  # gain
        beta = beta + K * e  # update
        P = (1 - K * f) * P
        betas.append(beta)
        variances.append(P)
        loglik -= 0.5 * (np.log(2 * np.pi * S) + e**2 / S)
    return np.array(betas), np.array(variances), loglik


betas, variances, _ = filter_beta(
    [4, 0, -4], [7, -1, -3], beta=1, P=0.24, Q=0.01, R=4
)
print("beta:", betas.round(3))
print("variance:", variances.round(3))
```

```text
beta: [1.375 1.375 1.146]
variance: [0.125 0.135 0.092]
```

## Where do Q and R come from?

The filter takes them as given, but you rarely know them. The usual answer is maximum likelihood. Each measurement, given the earlier ones, is normal with mean $\mathbf{H}_t\widehat{\mathbf{x}}_{t|t-1}$ and covariance matrix $\mathbf{S}_t$, so the filter computes the log-likelihood along the way:

$$
\ell(\mathbf{Q}, \mathbf{R}) = -\frac{1}{2} \sum_{t=1}^{T} \left( m \ln 2\pi + \ln \det \mathbf{S}_t + \mathbf{e}_t^\top \mathbf{S}_t^{-1} \mathbf{e}_t \right).
$$

Run the filter for different values and keep those with the highest $\ell$. This continues the code above with 240 simulated months, in which the true $Q$ is 0.01:

```python
rng = np.random.default_rng(0)
T = 240  # months
true = 1 + np.cumsum(rng.normal(0, 0.1, T))  # Q = 0.01
factor = rng.normal(0.5, 4, T)
returns = true * factor + rng.normal(0, 2, T)  # R = 4

print("     Q  log-lik  error  coverage")
for Q in [0.0001, 0.001, 0.01, 0.1, 1]:
    betas, variances, loglik = filter_beta(factor, returns, 1, 0.24, Q, 4)
    miss = betas - true
    error = np.sqrt((miss**2).mean())
    inside = (abs(miss) < 1.96 * np.sqrt(variances)).mean()
    print(f"{Q:6}  {loglik:7.1f}  {error:5.2f}  {inside:8.0%}")
```

```text
     Q  log-lik  error  coverage
0.0001   -565.7   0.39       30%
 0.001   -531.1   0.27       64%
  0.01   -520.8   0.22       95%
   0.1   -540.5   0.28       99%
     1   -610.0   0.49       98%
```

The error is the root mean squared distance to the true beta, and the coverage is the share of months in which the 95% interval contains it. You can compute both only in a simulation, but the log-likelihood also exists for real data. Here it is highest at the true $Q$, which also has the smallest error and the right coverage.

A small $Q$ says that beta hardly moves, so the filter reacts too slowly. A large $Q$ makes it chase the noise.

## What should I watch out for?

- **The filter doesn't notice that its model is wrong.** The measurements don't appear in the formulas for $\mathbf{P}$ and $\mathbf{K}$, so the reported uncertainty stays the same however bad the predictions are. With $Q = 0.0001$ above, the 95% intervals contain the true beta in 30% of the months. Divide each innovation by its standard deviation, the square root of $S_t$: if the model is right, the results have mean 0 and variance 1, and aren't correlated over time.
- **A short history says little about $\mathbf{Q}$.** I repeated the simulation 4,000 times. Among the five values, the likelihood picked the true one in 97% of the runs with 240 months, and in 69% with 60 months.
- **The filter only looks back.** $\widehat{\mathbf{x}}_{t|t}$ uses the measurements up to $t$. To describe the past, use a *smoother*, which uses all of them (Section 8.2 of Särkkä's book). To test a forecast, don't: a smoothed value contains the future, and so do $\mathbf{Q}$ and $\mathbf{R}$ if you estimated them on the whole sample.
- **Without normal noise, the guarantee is weaker.** If the noises only have finite variances and are uncorrelated, the filter still has the smallest mean squared error of all *linear* estimators, but a nonlinear one can be better, for example when there are outliers.
- **Rounding can spoil the covariance matrix.** The short formula for $\mathbf{P}_{t|t}$ in $\eqref{eq:2}$ loses accuracy when $\mathbf{P}_{t|t-1}$ is huge and $\mathbf{R}$ is tiny. The *Joseph form*, $(\mathbf{I} - \mathbf{K}_t\mathbf{H}_t)\mathbf{P}_{t|t-1}(\mathbf{I} - \mathbf{K}_t\mathbf{H}_t)^\top + \mathbf{K}_t\mathbf{R}\mathbf{K}_t^\top$, is equal in exact arithmetic and safer in code.

## When should I use one?

- **Use a Kalman filter** when the state moves, the equations are close to linear, and you want an updated estimate with its uncertainty after every measurement. It keeps only the last estimate and its covariance matrix, so it also suits live data.
- **Use a regression** when the coefficient is constant. With $Q = 0$ and a very large $P_{0|0}$, the filter for beta gives the same estimate as ordinary least squares without an intercept.
- **Use an extended or unscented Kalman filter** when the equations are nonlinear. Both are approximations, so the exact distribution above no longer holds.

For a beta that changes, first try a regression on a rolling window, which is simpler. In the 4,000 simulated histories, the best of six window lengths, 12 months, had an error of 0.25, against 0.23 for the filter with the true $Q$ and $R$. The filter is worth the extra work when you also need the uncertainty, have missing measurements, or track several states at once.

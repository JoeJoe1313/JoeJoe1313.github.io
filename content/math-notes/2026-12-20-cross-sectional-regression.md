---
Title: Cross-Sectional Regression
Date: 2026-12-20 10:00
Category: Econometrics
Tags: econometrics, statistics, finance, python, math-notes
Slug: cross-sectional-regression
Status: published
---

**A cross-sectional regression compares many units at one point in time: each observation is a different stock, firm, or person, and the slope says how the outcome differs between units with different characteristics.** A *time-series regression* does the opposite, and follows one unit over many periods. In finance, the cross-sectional kind is how the factor returns of a [linear factor model]({filename}/math-notes/2026-12-20-linear-factor-models.md) are estimated when the loadings are known.

## How is it different from a time-series regression?

Put the returns in a table with one row per stock and one column per month. A cross-sectional regression uses one column, and a time-series regression uses one row, as in **Figure 1**.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-20-cross-sectional-regression/cross_section_vs_time_series.svg" width="760" height="370" class="zoomable" style="display: block; margin: 0 auto" alt="Left: a table of returns with five stocks as rows and six months as columns. The column of month 4 is marked as a cross-section, and the row of Birch as a time series. Right: the five returns of month 4 plotted against beta, with a fitted line that rises from Ash to Cedar."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 1.** Each point on the right is one stock in month 4. The dashed lines are the residuals.</figcaption>
</figure>

With one factor, the model is $r_{it} = \alpha_i + \beta_i f_t + \varepsilon_{it}$, where $r_{it}$ is the return of stock $i$ in month $t$, $\beta_i$ its loading, and $f_t$ the factor. The two regressions estimate different parts of it:

|  | <span style="word-break: normal">Cross-sectional</span> | <span style="word-break: normal">Time-series</span> |
| --- | --- | --- |
| <span style="word-break: normal">Fixed</span> | <span style="word-break: normal">One month $t$</span> | <span style="word-break: normal">One stock $i$</span> |
| <span style="word-break: normal">Observations</span> | <span style="word-break: normal">$N$ stocks</span> | <span style="word-break: normal">$T$ months</span> |
| <span style="word-break: normal">Regressor</span> | <span style="word-break: normal">$\beta_i$, which differs between stocks</span> | <span style="word-break: normal">$f_t$, which differs between months</span> |
| <span style="word-break: normal">Slope</span> | <span style="word-break: normal">The factor return of that month</span> | <span style="word-break: normal">The loading of that stock</span> |
| <span style="word-break: normal">Question</span> | <span style="word-break: normal">Did stocks with a higher beta earn more this month?</span> | <span style="word-break: normal">How strongly does this stock move with the factor?</span> |

## How do I estimate one?

For one month, the regression is

$$\label{eq:1}
r_i = \gamma_0 + \gamma_1 \beta_i + u_i, \qquad i = 1, \ldots, N, \tag{1}
$$

where $u_i$ is the error. Let $\mathbf{X}$ be the $N \times 2$ matrix with a column of ones and a column of betas, and $\mathbf{r}$ the vector of returns. Ordinary least squares (OLS) gives

$$
\hat{\boldsymbol{\gamma}} = (\mathbf{X}^\top \mathbf{X})^{-1} \mathbf{X}^\top \mathbf{r}.
$$

Here are five invented stocks in one month. Three of them are from the note on factor models:

| <span style="word-break: normal">Stock</span> | <span style="word-break: normal">Beta</span> | <span style="word-break: normal">Return (%)</span> | <span style="word-break: normal">Fitted (%)</span> | <span style="word-break: normal">Residual</span> |
| --- | --- | --- | --- | --- |
| Ash | 0.50 | 0.9 | 0.8 | 0.1 |
| Elm | 0.75 | 0.9 | 1.1 | −0.2 |
| Birch | 1.00 | 1.6 | 1.4 | 0.2 |
| Fir | 1.25 | 1.5 | 1.7 | −0.2 |
| Cedar | 1.50 | 2.1 | 2.0 | 0.1 |

The code below fits the line, and prints a set of weights that the next section explains:

```python
import numpy as np

beta = np.array([0.5, 0.75, 1.0, 1.25, 1.5])  # Ash, Elm, Birch, Fir, Cedar
returns = np.array([0.9, 0.9, 1.6, 1.5, 2.1])  # one month, in percent

X = np.column_stack([np.ones(5), beta])
gamma, *_ = np.linalg.lstsq(X, returns, rcond=None)
print("intercept and slope:", gamma.round(2))

weights = (beta - beta.mean()) / ((beta - beta.mean()) ** 2).sum()
print("weights:", weights.round(2))
print("portfolio return:", (weights @ returns).round(2))
```

```text
intercept and slope: [0.2 1.2]
weights: [-0.8 -0.4  0.   0.4  0.8]
portfolio return: 1.2
```

## What does the slope mean?

The slope $\hat{\gamma}_1 = 1.2$ says that in this month, a stock with a beta higher by 1 returned 1.2 percentage points more on average.

It is also the return of a portfolio. The OLS slope is a weighted sum of the returns,

$$
\hat{\gamma}_1 = \sum_{i=1}^{N} w_i r_i, \qquad w_i = \frac{\beta_i - \bar{\beta}}{\sum_{j=1}^{N} (\beta_j - \bar{\beta})^2},
$$

where $\bar{\beta}$ is the average beta. The code prints these weights. They add up to 0, so buying Fir and Cedar is paid for by selling Ash and Elm, and the portfolio's beta, $\sum_i w_i \beta_i$, is 1. Such a portfolio is called *factor-mimicking*, and its return of 1.2% is the estimated factor return of the month.

## How precise is it?

The classical standard error of this slope is 0.27, which gives a $t$-statistic of 4.4. That measures how well the line fits this one month. It doesn't show that stocks with a high beta earn more in general, because next month the factor return may be negative, and the slope with it.

To learn about the average, [Fama and MacBeth (1973)](https://doi.org/10.1086/260061) run one regression per month and treat the monthly slopes $\hat{\gamma}_{1t}$ as the sample:

$$\label{eq:2}
\hat{\gamma}_1 = \frac{1}{T} \sum_{t=1}^{T} \hat{\gamma}_{1t}, \qquad \operatorname{se}(\hat{\gamma}_1) = \frac{s}{\sqrt{T}}, \tag{2}
$$

where $s$ is the standard deviation of the $T$ monthly slopes. The alternative is to pool all months into one regression. This simulation compares the two, with a true average factor return of 0.5% a month:

```python
import numpy as np

rng = np.random.default_rng(0)
N, T = 200, 600  # stocks, months
beta = rng.uniform(0.5, 1.5, N)
factor = rng.normal(0.5, 4.0, T)  # mean 0.5% a month, volatility 4%
returns = np.outer(factor, beta) + rng.normal(0, 8.0, (T, N))

# One cross-sectional regression per month
X = np.column_stack([np.ones(N), beta])
gamma = np.linalg.lstsq(X, returns.T, rcond=None)[0]  # 2 rows, T columns
slopes = gamma[1]
print("estimate:", slopes.mean().round(2))
print("Fama-MacBeth se:", (slopes.std(ddof=1) / np.sqrt(T)).round(2))
print("months with a negative slope:", (slopes < 0).sum(), "of", T)

# The same data as one pooled regression, with classical standard errors
x = np.tile(beta, T) - beta.mean()
y = returns.ravel() - returns.mean()
slope = x @ y / (x @ x)
resid = y - slope * x
pooled_se = np.sqrt(resid @ resid / (N * T - 2) / (x @ x))
print("pooled:", slope.round(2), "se:", pooled_se.round(2))
```

```text
estimate: 0.31
Fama-MacBeth se: 0.18
months with a negative slope: 279 of 600
pooled: 0.31 se: 0.09
```

The estimates are equal, because the betas are the same every month. The standard errors aren't. The pooled regression treats the 120,000 returns as independent, but all stocks in a month share the same factor return, so there are only 600 independent draws of it. Two pooled standard errors above the estimate is 0.49, which misses the true 0.5. Two Fama–MacBeth standard errors reach well past it.

The slope is negative in 279 of the 600 months, although the true average is positive. One month says very little.

## What should I watch out for?

- **Estimated regressors bias the slope.** Betas usually come from a first regression, so they contain noise. With a single regressor, that noise pulls the slope toward zero. The usual standard errors also ignore it and come out too small, and [Shanken (1992)](https://doi.org/10.1093/rfs/5.1.1) derives a correction.
- **Fama–MacBeth doesn't fix every correlation.** It handles shocks that all stocks share in a month. If a stock's errors persist from month to month, $\eqref{eq:2}$ is too small. [Petersen (2009)](https://doi.org/10.1093/rfs/hhn053) compares the methods for both cases, including standard errors clustered by firm.
- **The slope isn't a causal effect.** It picks up everything that differs between units along with the regressor. If stocks with a high beta are also small, a regression on beta alone mixes the two.
- **The units have unequal noise.** Small stocks usually have more volatile returns, so the errors are heteroskedastic. Use robust standard errors, or weighted least squares with more weight on the less noisy units.

## Which should I use?

- Use a **cross-sectional regression** when the question is about differences between units, and the regressor varies between them.
- Use a **time-series regression** when the question is about one unit, and the regressor varies over time.
- Use **Fama–MacBeth** when you have many units over many periods and want the average of a cross-sectional slope. Add clustering by unit if the errors persist.

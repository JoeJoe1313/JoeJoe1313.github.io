---
Title: Linear Factor Models
Date: 2026-12-20 09:00
Category: Econometrics
Tags: econometrics, statistics, finance, python, math-notes
Slug: linear-factor-models
Status: published
---

**A linear factor model describes many related variables, such as the returns of hundreds of stocks, as linear combinations of a few common factors plus a part that is specific to each variable.** If two stocks tend to move together, the model says that it is because both depend on the same factors. This note uses stock returns, but the same model is used for any large set of variables that move together.

## What is the model?

For stocks $i = 1, \ldots, N$ and periods $t = 1, \ldots, T$, the return of stock $i$ in period $t$ is

$$\label{eq:1}
r_{it} = \alpha_i + \boldsymbol{\beta}_i^\top \mathbf{f}_t + \varepsilon_{it}. \tag{1}
$$

- $\mathbf{f}_t$ holds the $K$ **factors** of period $t$. They are the same for all stocks, and $K$ is much smaller than $N$.
- $\boldsymbol{\beta}_i$ holds the $K$ **loadings** of stock $i$, also called betas or exposures. They say how strongly the stock reacts to each factor.
- $\alpha_i$ is the intercept of stock $i$.
- $\varepsilon_{it}$ is the **specific return**, the part that the factors don't explain.

With all stocks stacked in one vector, this is $\mathbf{r}_t = \boldsymbol{\alpha} + \mathbf{B}\mathbf{f}_t + \boldsymbol{\varepsilon}_t$, where row $i$ of the $N \times K$ matrix $\mathbf{B}$ is $\boldsymbol{\beta}_i^\top$.

The model makes three assumptions about the specific returns:

1. Their mean is zero: $\mathbb{E}[\boldsymbol{\varepsilon}_t] = \mathbf{0}$.
2. They are uncorrelated with the factors: $\operatorname{Cov}(\mathbf{f}_t, \boldsymbol{\varepsilon}_t) = \mathbf{0}$.
3. They are uncorrelated with each other: $\operatorname{Cov}(\boldsymbol{\varepsilon}_t) = \mathbf{D}$ is a diagonal matrix.

The third one is what makes it a factor model and not only a set of regressions, because it leaves the factors as the only reason for two stocks to move together.

## What does it say about risk?

Write $\boldsymbol{\Omega}$ for the covariance matrix of the factors. Under the three assumptions, the covariance matrix of the returns splits into two parts:

$$\label{eq:2}
\boldsymbol{\Sigma} = \mathbf{B}\boldsymbol{\Omega}\mathbf{B}^\top + \mathbf{D}. \tag{2}
$$

The first part is **systematic** risk, from the factors, and the second is **specific** risk.

Take three invented stocks and one factor, the market. Monthly returns are in percent, so variances are in squared percent. The market has a volatility of 4% a month, so $\boldsymbol{\Omega}$ is the single number 16.

| Stock | Beta | Specific variance |
| --- | --- | --- |
| Ash | 0.5 | 9 |
| Birch | 1.0 | 4 |
| Cedar | 1.5 | 16 |

The covariance of Ash and Cedar is $0.5 \cdot 1.5 \cdot 16 = 12$. The variance of Ash is $0.5^2 \cdot 16 + 9 = 13$. **Figure 1** shows the whole matrix.

<figure markdown="1" style="margin: 1.5rem auto; max-width: 760px">
<div><img src="{static}/images/2026-12-20-linear-factor-models/covariance_decomposition.svg" width="760" height="300" class="zoomable" style="display: block; margin: 0 auto" alt="The covariance matrix of Ash, Birch, and Cedar, written as a factor part plus a diagonal specific part. The variances are 4 + 9 = 13, 16 + 4 = 20, and 36 + 16 = 52. The covariances 8, 12, and 24 appear only in the factor part."></div>
<figcaption markdown="span" style="text-align: center; font-size: 0.9em; color: #5f5e5a">**Figure 1.** The specific part only adds to the diagonal. Every covariance between two stocks comes from the factor.</figcaption>
</figure>

The same calculation in code, with an equally weighted portfolio of the three:

```python
import numpy as np

beta = np.array([0.5, 1.0, 1.5])  # Ash, Birch, Cedar
factor_var = 16.0  # a factor with a volatility of 4% a month
specific_var = np.array([9.0, 4.0, 16.0])

systematic = factor_var * np.outer(beta, beta)
sigma = systematic + np.diag(specific_var)
print(sigma)
print("systematic share:", (np.diag(systematic) / np.diag(sigma)).round(2))

w = np.full(3, 1 / 3)  # an equally weighted portfolio
print("portfolio:", (w @ systematic @ w).round(2), "systematic +",
      (w**2 @ specific_var).round(2), "specific")
```

```text
[[13.  8. 12.]
 [ 8. 20. 24.]
 [12. 24. 52.]]
systematic share: [0.31 0.8  0.69]
portfolio: 16.0 systematic + 3.22 specific
```

The market explains 31% of the variance of Ash, 80% of Birch, and 69% of Cedar. In the portfolio, the specific variance falls to 3.22, a third of the average of 9, 4, and 16, while the systematic variance stays at 16 because the average beta is 1. This is diversification: adding stocks averages out the specific risk, but not the risk they share.

The model also has far fewer numbers to estimate. A covariance matrix of 500 stocks has $500 \cdot 501 / 2 = 125{,}250$ different entries. With 5 factors, $\eqref{eq:2}$ needs 2,500 loadings, 15 entries of $\boldsymbol{\Omega}$, and 500 specific variances, which is 3,015.

## Where do the factors come from?

There are three common answers, and they differ in what you observe and what you have to estimate:

| <span style="word-break: normal">Type</span> | <span style="word-break: normal">You observe</span> | <span style="word-break: normal">You estimate</span> | <span style="word-break: normal">Method</span> |
| --- | --- | --- | --- |
| <span style="word-break: normal">Macroeconomic</span> | <span style="word-break: normal">Factors, such as inflation or interest rates</span> | <span style="word-break: normal">Loadings</span> | <span style="word-break: normal">One time-series regression per stock</span> |
| <span style="word-break: normal">Fundamental</span> | <span style="word-break: normal">Loadings, such as industry or dividend yield</span> | <span style="word-break: normal">Factor returns</span> | <span style="word-break: normal">One [cross-sectional regression]({filename}/math-notes/2026-12-20-cross-sectional-regression.md) per period</span> |
| <span style="word-break: normal">Statistical</span> | <span style="word-break: normal">Only the returns</span> | <span style="word-break: normal">Both</span> | <span style="word-break: normal">Factor analysis or principal components</span> |

The classification is from Connor's [The Three Types of Factor Models](https://mural.maynoothuniversity.ie/id/eprint/8436/1/document%2810%29.pdf), and these [MIT lecture notes](https://ocw.mit.edu/courses/18-s096-topics-in-mathematics-with-applications-in-finance-fall-2013/resources/mit18_s096f13_lecnote15/) derive the estimators for each type.

## Is it an asset pricing model?

Not by itself. $\eqref{eq:1}$ describes how returns move together, and it allows any average return, because $\alpha_i$ is free. A pricing model adds a restriction on the averages. If the returns are in excess of the risk-free rate and the factors are excess returns of traded portfolios, the restriction is $\alpha_i = 0$ for every stock, or

$$
\mathbb{E}[r_{it}] = \boldsymbol{\beta}_i^\top \mathbb{E}[\mathbf{f}_t].
$$

The CAPM is this restriction with the market as the only factor. [Ross's arbitrage pricing theory](https://doi.org/10.1016/0022-0531(76)90046-6) starts from a factor model and argues that, without arbitrage, average returns have to be approximately linear in the loadings.

## What should I watch out for?

- **Estimated factors aren't unique.** For any invertible matrix $\mathbf{H}$, the loadings $\mathbf{B}\mathbf{H}^{-1}$ and the factors $\mathbf{H}\mathbf{f}_t$ give exactly the same returns. Don't read an economic meaning into a principal component without separate evidence.
- **A factor that explains risk may earn nothing.** A high $R^2$ says that the factor moves returns, not that holding it pays on average. That is a question about $\mathbb{E}[\mathbf{f}_t]$.
- **Alpha depends on the factors you choose.** It is the average return that these factors leave unexplained, so adding a factor can make it disappear.
- **Specific returns are rarely uncorrelated.** Two banks share shocks that a market factor misses, and a diagonal $\mathbf{D}$ then understates their covariance. Add an industry factor, or use an *approximate* factor model, which [Chamberlain and Rothschild](https://doi.org/10.2307/1912275) define and which allows some correlation.
- **Loadings change over time.** $\eqref{eq:1}$ holds them constant. Estimate them on shorter windows and compare.

## When should I use one?

- **You have many variables and a short history.** The sample covariance matrix can't be inverted when $N \geq T$. The matrix in $\eqref{eq:2}$ always can, as long as every specific variance is positive.
- **You want to know where risk comes from.** The split into systematic and specific risk works for a portfolio as it does for a stock.

For a handful of stocks with a long history, the sample covariance matrix is simpler and assumes less.

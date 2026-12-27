"""Draw the simulated figures of the note on the Kalman filter.

    python tracking_figures.py OUTPUT_FOLDER

Needs NumPy and Matplotlib. The simulation is the one in the note.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

GREEN, INK, GREY, LINE = "#0f6e56", "#2c2c2a", "#5f5e5a", "#e5e4df"
GAP = slice(24, 36)  # months 25 to 36

plt.rcParams.update(
    {
        "svg.hashsalt": "kalman-filter",
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.edgecolor": "#888780",
        "axes.labelcolor": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": LINE,
        "xtick.color": GREY,
        "ytick.color": GREY,
        "text.color": INK,
    }
)


def filter_beta(factor, returns, beta, P, Q, R):
    """Track one beta. A return of nan is a missing measurement."""
    betas, variances = [], []
    for f, r in zip(factor, returns):
        P = P + Q
        if not np.isnan(r):
            K = P * f / (f * P * f + R)
            beta = beta + K * (r - f * beta)
            P = (1 - K * f) * P
        betas.append(beta)
        variances.append(P)
    return np.array(betas), np.array(variances)


def simulate(T=240):
    rng = np.random.default_rng(0)
    true = 1 + np.cumsum(rng.normal(0, 0.1, T))
    factor = rng.normal(0.5, 4, T)
    returns = true * factor + rng.normal(0, 2, T)
    return true, factor, returns


def draw_panel(ax, months, true, betas, variances, width=2):
    reach = 1.96 * np.sqrt(variances)
    ax.fill_between(
        months,
        betas - reach,
        betas + reach,
        color=GREEN,
        alpha=0.18,
        linewidth=0,
        label="95% interval",
    )
    ax.plot(
        months,
        true,
        color=INK,
        linewidth=1.3,
        linestyle=(0, (4, 2)),
        label="True beta",
        zorder=3,
    )
    ax.plot(months, betas, color=GREEN, linewidth=width, label="Estimate")
    ax.set_xlabel("month")
    ax.margins(x=0)


def finish(fig, axes, path):
    axes[0].set_ylabel("beta")
    handles, labels = axes[0].get_legend_handles_labels()
    order = [labels.index(name) for name in ("True beta", "Estimate", "95% interval")]
    fig.legend(
        [handles[i] for i in order],
        [labels[i] for i in order],
        loc="outside lower center",
        ncols=3,
        frameon=False,
    )
    fig.savefig(path, metadata={"Date": None})
    plt.close(fig)


def draw_q(path):
    true, factor, returns = simulate()
    months = np.arange(1, len(true) + 1)
    fig, axes = plt.subplots(
        1, 3, figsize=(760 / 96, 330 / 96), sharey=True, layout="constrained"
    )
    panels = (
        (0.0001, "Q = 0.0001: too slow"),
        (0.01, "Q = 0.01: the true value"),
        (1, "Q = 1: chases the noise"),
    )
    for ax, (Q, title) in zip(axes, panels):
        betas, variances = filter_beta(factor, returns, 1, 0.24, Q, 4)
        draw_panel(ax, months, true, betas, variances, width=1.4)
        ax.set_title(title)
        ax.set_ylim(-1, 4)  # cuts off parts of the interval for Q = 1
        ax.set_xticks([60, 120, 180, 240])
    finish(fig, axes, path)


def draw_gap(path):
    true, factor, returns = simulate()
    shown = slice(0, 60)
    months = np.arange(1, 61)
    fig, axes = plt.subplots(
        1, 2, figsize=(760 / 96, 350 / 96), sharey=True, layout="constrained"
    )
    panels = (
        (np.nan, "Missing: skip the update"),
        (0.0, "Wrong: record a return of 0"),
    )
    for ax, (value, title) in zip(axes, panels):
        observed = returns.copy()
        observed[GAP] = value
        betas, variances = filter_beta(factor, observed, 1, 0.24, 0.01, 4)
        ax.axvspan(24.5, 36.5, color="#f1efe8", zorder=0)
        draw_panel(ax, months, true[shown], betas[shown], variances[shown])
        ax.set_title(title)
        ax.set_xticks([12, 24, 36, 48, 60])
        ax.text(
            30.5,
            0.98,
            "no data",
            color=GREY,
            ha="center",
            va="top",
            transform=ax.get_xaxis_transform(),
        )
    finish(fig, axes, path)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    draw_q(folder / "choosing_q.svg")
    draw_gap(folder / "missing_measurements.svg")

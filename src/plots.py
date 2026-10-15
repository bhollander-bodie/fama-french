"""Reusable regression heatmaps and single-factor plots."""

from pathlib import Path

import numpy as np

import pandas as pd

import matplotlib.pyplot as plt

import matplotlib.dates as mdates

from matplotlib.ticker import PercentFormatter

from matplotlib.colors import Normalize

import seaborn as sns

from .models import METRIC_LABELS

def display_regression_heatmaps(tables, title, output_path, *, figsize=None, top=None):
    """Plot alpha, included factor slopes, and adjusted R-squared; preserve model layouts."""
    metrics = [m for m in tables if m == "alpha" or m.endswith("_beta") or m == "adjusted_r_squared"]
    columns = min(3, len(metrics))
    rows = (len(metrics) + columns - 1) // columns
    if figsize is None:
        figsize = (17, 5) if rows == 1 else (18, 5 * rows)
    if top is None:
        top = 0.94 if rows == 1 else 0.95
    fig, axes = plt.subplots(rows, columns, figsize=figsize, squeeze=False)
    for ax, metric in zip(axes.flat, metrics):
        values = tables[metric] * (100 if metric == "alpha" else 1)
        if metric == "market_beta":
            options = {"cmap": "RdBu_r", "center": 1}
        elif metric == "alpha" or metric.endswith("_beta"):
            options = {"cmap": "RdBu_r", "center": 0}
        else:
            options = {"cmap": "viridis"}
        sns.heatmap(values, annot=True, fmt=".2f", ax=ax, **options)
        ax.set_title("Monthly alpha (percentage points)" if metric == "alpha" else METRIC_LABELS.get(metric, metric))
        ax.set_xlabel("Book-to-market quintile (1=low, 5=high)")
        ax.set_ylabel("Size quintile (1=small, 5=big)")
    for ax in list(axes.flat)[len(metrics):]:
        ax.set_visible(False)
    fig.suptitle(title)
    fig.tight_layout(rect=[0, 0, 1, top])
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=160)
    plt.show()
    return fig

def plot_regression_returns(run, factor_name, output_path, *, portfolios=None, title=None, xlabel=None):
    """Plot selected dependent portfolios against one factor for a single-factor model.

    `portfolios` selects the dependent variables; `factor_name` selects the x-axis.
    The line is the in-sample fitted conditional return, not a forecast.
    A multifactor model has no single fitted line without fixing the other factors.
    """
    if run["metadata"]["factors"] != [factor_name]:
        raise ValueError("This scatter/line plot requires a model with exactly the selected factor.")
    portfolios = list(run["models"]) if portfolios is None else list(portfolios)
    if not portfolios or len(set(portfolios)) != len(portfolios):
        raise ValueError("Select at least one distinct portfolio.")
    unknown = set(portfolios).difference(run["models"])
    if unknown:
        raise ValueError(f"Unknown dependent portfolios: {sorted(unknown)}")
    data = run["data"]
    x = data[factor_name]
    x_line = np.linspace(x.min(), x.max(), 100)
    columns = min(5, len(portfolios))
    rows = (len(portfolios) + columns - 1) // columns
    fig, axes = plt.subplots(rows, columns, figsize=(3.2 * columns, 2.8 * rows),
                             sharex=True, sharey=True, squeeze=False)
    for ax, name in zip(axes.flat, portfolios):
        fit = run["models"][name]
        ax.scatter(x, data[name], s=7, alpha=0.3)
        ax.plot(x_line, fit.params["const"] + fit.params[factor_name] * x_line,
                color="tab:red", linewidth=1.4)
        ax.set_title(name, fontsize=10)
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.grid(alpha=0.2)
    for ax in list(axes.flat)[len(portfolios):]:
        ax.set_visible(False)
    fig.supxlabel(xlabel or f"Monthly {factor_name} return")
    fig.supylabel("Monthly portfolio excess return")
    fig.suptitle(title or f"Single-factor regressions: {factor_name}")
    fig.tight_layout(rect=[0.02, 0.02, 1, 0.97])
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.show()
    return fig

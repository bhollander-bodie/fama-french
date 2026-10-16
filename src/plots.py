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


def plot_average_excess_returns(excess_returns, start_date, end_date, output_path):
    """Plot arithmetic mean monthly excess returns over inclusive calendar months.

    Input columns use MEi BMj labels and returns are decimals. Use a common
    complete-month sample across portfolios; report excluded calendar months.
    Return the decimal mean-return grid for further analysis.
    """
    start = pd.Timestamp(start_date).to_period("M").to_timestamp("M")
    end = pd.Timestamp(end_date).to_period("M").to_timestamp("M")
    if pd.isna(start) or pd.isna(end) or start > end:
        raise ValueError("Supply valid dates with start_date <= end_date.")
    if not isinstance(excess_returns.index, pd.DatetimeIndex) or excess_returns.index.has_duplicates:
        raise ValueError("Expected unique datetime indices.")
    if excess_returns.index.hasnans or not excess_returns.index.is_month_end.all():
        raise ValueError("Expected valid month-end dates.")
    calendar = pd.date_range(start, end, freq="ME")
    requested = excess_returns.reindex(calendar).apply(pd.to_numeric, errors="raise")
    if np.isinf(requested.to_numpy()).any():
        raise ValueError("Infinite excess returns found.")
    sample = requested.dropna(how="any")
    if sample.empty or sample.shape[1] == 0:
        raise ValueError("No complete months available for comparing portfolio averages.")
    excluded = calendar.difference(sample.index)
    print("Months excluded from average-return heatmap:", len(excluded))
    if len(excluded):
        print(excluded.strftime("%Y-%m").tolist())
    coordinates = sample.columns.to_series().str.extract(r"^ME(\d+) BM(\d+)$")
    if coordinates.isna().any().any() or sample.columns.has_duplicates:
        raise ValueError("Expected distinct MEi BMj portfolio labels.")
    means = pd.DataFrame({
        "size_quintile": coordinates[0].astype(int),
        "bm_quintile": coordinates[1].astype(int),
        "mean_return": sample.mean(),
    })
    grid = means.pivot(index="size_quintile", columns="bm_quintile", values="mean_return")
    if grid.isna().any().any():
        raise ValueError("Expected a complete size/book-to-market grid.")
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(grid * 100, annot=True, fmt=".2f", cmap="viridis", ax=ax,
                cbar_kws={"label": "Average monthly excess return (%)"})
    ax.set_title(
        f"{sample.shape[1]} portfolios: average monthly excess returns\n"
        f"{sample.index.min():%b %Y} to {sample.index.max():%b %Y} (n={len(sample)})"
    )
    ax.set_xlabel(f"Book-to-market quintile (1=low, {grid.columns.max()}=high)")
    ax.set_ylabel(f"Size quintile (1=small, {grid.index.max()}=big)")
    fig.tight_layout()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=160, bbox_inches="tight")
    plt.show()
    return grid


def plot_portfolio_statistic(values, title, output_path, *, colorbar_label, scale=1, center=None):
    """Plot a Series indexed by MEi BMj as a size/value heatmap; return its unscaled grid."""
    coordinates = values.index.to_series().str.extract(r"^ME(\d+) BM(\d+)$")
    if coordinates.isna().any().any() or values.index.has_duplicates:
        raise ValueError("Expected distinct MEi BMj portfolio labels.")
    table = pd.DataFrame({"size_quintile": coordinates[0].astype(int),
                          "bm_quintile": coordinates[1].astype(int), "value": values})
    grid = table.pivot(index="size_quintile", columns="bm_quintile", values="value")
    if not np.isfinite(grid.to_numpy()).all():
        raise ValueError("Statistic grid must be complete and finite.")
    fig, ax = plt.subplots(figsize=(8, 6))
    options = {"cmap": "viridis"} if center is None else {"cmap": "RdBu_r", "center": center}
    sns.heatmap(grid * scale, annot=True, fmt=".2f", ax=ax,
                cbar_kws={"label": colorbar_label}, **options)
    ax.set_title(title)
    ax.set_xlabel(f"Book-to-market quintile (1=low, {grid.columns.max()}=high)")
    ax.set_ylabel(f"Size quintile (1=small, {grid.index.max()}=big)")
    fig.tight_layout()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=160, bbox_inches="tight")
    plt.show()
    return grid


def plot_excess_return_series(excess_returns, start_date, end_date, output_path, *, cumulative=False):
    """Plot monthly or compounded excess returns over inclusive calendar months.

    Requires complete monthly data, with ME1..ME5 / BM1..BM5 labels.
    Compounding starts at zero immediately before the selected sample.
    Returns the selected monthly data or the cumulative series (without baseline).
    """
    start = pd.Timestamp(start_date).to_period("M").to_timestamp("M")
    end = pd.Timestamp(end_date).to_period("M").to_timestamp("M")
    if pd.isna(start) or pd.isna(end) or start > end:
        raise ValueError("Supply valid dates with start_date <= end_date.")
    if not isinstance(excess_returns.index, pd.DatetimeIndex) or excess_returns.index.has_duplicates:
        raise ValueError("Expected unique datetime indices.")
    if excess_returns.index.hasnans or not excess_returns.index.is_month_end.all():
        raise ValueError("Expected valid month-end dates.")
    sample = excess_returns.reindex(pd.date_range(start, end, freq="ME")).apply(pd.to_numeric, errors="raise")
    if sample.empty or sample.shape[1] == 0 or not np.isfinite(sample.to_numpy()).all():
        raise ValueError("Selected range must contain complete, finite monthly returns.")
    coordinates = sample.columns.to_series().str.extract(r"^ME([1-5]) BM([1-5])$")
    if coordinates.isna().any().any() or sample.columns.has_duplicates:
        raise ValueError("Expected distinct portfolio labels from ME1 BM1 through ME5 BM5.")
    if cumulative:
        if (sample <= -1).any().any():
            raise ValueError("Excess return at or below -100%: review the compounding convention.")
        result = (1 + sample).cumprod() - 1
        baseline = pd.DataFrame(0.0, index=[start - pd.offsets.MonthEnd(1)], columns=sample.columns)
        plot_values = pd.concat([baseline, result])
    else:
        result = sample
        plot_values = sample
    colors = ["tab:blue", "tab:orange", "tab:green", "tab:red", "tab:purple"]
    styles = ["-", "--", "-.", ":", (0, (5, 1, 1, 1, 1, 1))]
    fig, ax = plt.subplots(figsize=(14, 7 if cumulative else 6))
    for column in sample.columns:
        size, value = coordinates.loc[column].astype(int)
        options = {} if cumulative else {"marker": "o", "markersize": 3}
        ax.plot(plot_values.index, plot_values[column], label=column,
                color=colors[size - 1], linestyle=styles[value - 1], linewidth=1, **options)
    description = "compounded excess-return indices" if cumulative else "monthly excess returns"
    ax.set_title(f"{sample.shape[1]} portfolios: {description} ({start:%b %Y} to {end:%b %Y})")
    ax.set_xlabel("Date" if cumulative else "Month")
    ax.set_ylabel("Cumulative compounded excess return (%)" if cumulative else "Monthly excess return (%)")
    ax.yaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0 if cumulative else None))
    if not cumulative:
        locator = mdates.AutoDateLocator(minticks=5, maxticks=10)
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
        ax.tick_params(axis="x", rotation=45)
    ax.axhline(0, color="black", linewidth=0.7)
    ax.grid(alpha=0.2)
    ax.legend(title="Size / book-to-market", loc="upper left", bbox_to_anchor=(1.02, 1), ncol=2, fontsize=8)
    fig.tight_layout()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=160, bbox_inches="tight")
    plt.show()
    return result


def plot_hac_inference(result, title, output_path, *, ratio_radius=None):
    """Plot per-coefficient HAC/OLS SE ratios and HAC p-values for one model.

    Pass the same ratio_radius to multiple calls to share the SE-ratio scale.
    """
    coefficient_tables = {}
    for coefficient, group in result.groupby("coefficient", sort=False):
        coefficient_tables[coefficient] = {
            metric: group.pivot(index="size_quintile", columns="bm_quintile", values=metric)
            for metric in ["se_ratio", "hac_p"]
        }
    if ratio_radius is None:
        ratio_radius = max(float((result["se_ratio"] - 1).abs().max()), 0.01)
    ratio_norm = Normalize(vmin=1-ratio_radius, vmax=1+ratio_radius)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, len(coefficient_tables),
                             figsize=(5 * len(coefficient_tables), 9), squeeze=False)
    for column, (coefficient, tables) in enumerate(coefficient_tables.items()):
        panel_title = coefficient.replace("_", " ").title()
        sns.heatmap(tables["se_ratio"], annot=True, fmt=".2f", cmap="RdBu_r",
                    norm=ratio_norm, ax=axes[0, column])
        axes[0, column].set_title(f"{panel_title}: HAC / OLS SE")
        pvalues = tables["hac_p"]
        labels = pvalues.map(lambda p: f"{p:.3f}" + ("*" if p < 0.05 else ""))
        sns.heatmap(pvalues, annot=labels, fmt="", cmap="viridis", vmin=0, vmax=1,
                    ax=axes[1, column])
        null = 1 if coefficient == "market_beta" else 0
        axes[1, column].set_title(f"{panel_title}: HAC p-value (H0 = {null})")
    for ax in axes.flat:
        ax.set_xlabel("Book-to-market quintile (1=low, 5=high)")
        ax.set_ylabel("Size quintile (1=small, 5=big)")
    fig.suptitle(title)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(output_path, dpi=160)
    plt.show()


def plot_pvalue_heatmaps(tables, title, output_path, *, threshold=0.05):
    """Plot labeled size/value p-value grids on a shared 0-1 color scale."""
    if not tables or not 0 < threshold < 1:
        raise ValueError("Supply p-value tables and a threshold between zero and one.")
    fig, axes = plt.subplots(1, len(tables), figsize=(6.5 * len(tables), 5), squeeze=False)
    for ax, (label, values) in zip(axes.flat, tables.items()):
        if not np.isfinite(values.to_numpy()).all() or ((values < 0) | (values > 1)).any().any():
            raise ValueError("P-values must be finite and between zero and one.")
        annotations = values.map(lambda p: f"{p:.3g}" + ("*" if p < threshold else ""))
        sns.heatmap(values, annot=annotations, fmt="", cmap="viridis", vmin=0, vmax=1,
                    ax=ax, cbar_kws={"label": "Two-sided p-value"})
        ax.set_title(label)
        ax.set_xlabel("Book-to-market quintile (1=low, 5=high)")
        ax.set_ylabel("Size quintile (1=small, 5=big)")
    fig.suptitle(title + f"\n* individual p < {threshold:g} (unadjusted)")
    fig.tight_layout(rect=[0, 0, 1, 0.9])
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=160)
    plt.show()

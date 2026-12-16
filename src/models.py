"""Reusable regression estimation, result tables, and exports."""

from pathlib import Path

import numpy as np

import pandas as pd

import statsmodels.api as sm

from IPython.display import display

def run_regressions(start_date, end_date, factor_names, *, excess, factors):
    """Fit every loaded excess-return portfolio on the requested factors plus an intercept.

    Receives full-history `excess` and `factors` DataFrames explicitly.
    Dates are inclusive calendar months. Missing rows are removed jointly across
    all portfolios and the selected factors, and reported in the returned sample.
    Returns results, fitted, residuals, models, data, excluded_dates, and metadata
    in a dictionary. Does not export files or change the loaded inputs.
    """
    factor_names = list(factor_names) if not isinstance(factor_names, str) else [factor_names]
    if not factor_names or len(set(factor_names)) != len(factor_names):
        raise ValueError("Supply a nonempty list of distinct factor names.")
    unknown = set(factor_names).difference(factors.columns)
    if unknown:
        raise ValueError(f"Unknown factors: {sorted(unknown)}")
    start = pd.Timestamp(start_date).to_period("M").to_timestamp("M")
    end = pd.Timestamp(end_date).to_period("M").to_timestamp("M")
    if pd.isna(start) or pd.isna(end) or start > end:
        raise ValueError("Supply valid dates with start_date <= end_date.")
    calendar = pd.date_range(start, end, freq="ME", name="Date")
    sample = excess.join(factors[factor_names]).reindex(calendar).apply(pd.to_numeric, errors="raise")
    if np.isinf(sample.to_numpy()).any():
        raise ValueError("Infinite returns found in the requested sample.")
    excluded = sample.index[sample.isna().any(axis=1)]
    data = sample.dropna().copy()
    X = sm.add_constant(data[factor_names], has_constant="add")
    if len(data) <= X.shape[1]:
        raise ValueError("Insufficient complete observations for residual degrees of freedom.")
    if np.linalg.matrix_rank(X.to_numpy()) < X.shape[1]:
        raise ValueError("Factors and intercept are collinear; coefficients are not identified.")

    labels = {"const": "alpha", "Mkt-RF": "market_beta", "SMB": "smb_beta", "HML": "hml_beta"}
    models, rows = {}, []
    for portfolio in excess.columns:
        size_name, value_name = portfolio.split()
        fit = sm.OLS(data[portfolio], X, missing="raise").fit()
        models[portfolio] = fit
        row = {"portfolio": portfolio, "size_quintile": int(size_name.removeprefix("ME")),
               "bm_quintile": int(value_name.removeprefix("BM")), "nobs": int(fit.nobs)}
        for parameter in X.columns:
            label = labels.get(parameter, f"{parameter}_beta")
            null = 1 if parameter == "Mkt-RF" else 0
            # Preserve the original unit-market-beta test; other coefficients test zero.
            if null == 1:
                test = fit.t_test("Mkt-RF = 1")
                statistic, pvalue = np.asarray(test.tvalue).item(), np.asarray(test.pvalue).item()
            else:
                statistic, pvalue = fit.tvalues[parameter], fit.pvalues[parameter]
            row.update({label: fit.params[parameter], f"{label}_se": fit.bse[parameter],
                        f"{label}_t": statistic, f"{label}_p": pvalue})
        if "Mkt-RF" in X.columns:
            row["market_beta_t_zero"] = fit.tvalues["Mkt-RF"]
            row["market_beta_p_zero"] = fit.pvalues["Mkt-RF"]
        row.update(adjusted_r_squared=fit.rsquared_adj,
                   residual_volatility=np.sqrt(fit.mse_resid))
        rows.append(row)
    results = pd.DataFrame(rows).set_index("portfolio")
    # Preserve the original column layout as well as the values.
    coefficient_labels = [labels.get(name, f"{name}_beta") for name in X.columns]
    columns = ["size_quintile", "bm_quintile", "nobs"]
    for suffix in ["", "_se", "_t", "_p"]:
        columns.extend(label + suffix for label in coefficient_labels)
    if "Mkt-RF" in X.columns:
        columns.extend(["market_beta_t_zero", "market_beta_p_zero"])
    results = results[columns + ["adjusted_r_squared", "residual_volatility"]]
    fitted = pd.DataFrame({name: fit.fittedvalues for name, fit in models.items()})
    residuals = pd.DataFrame({name: fit.resid for name, fit in models.items()})
    np.testing.assert_allclose(fitted + residuals, data[excess.columns], rtol=0, atol=1e-12)
    metadata = {"requested_start": start, "requested_end": end,
                "actual_start": data.index.min(), "actual_end": data.index.max(),
                "nobs": len(data), "factors": factor_names,
                "excluded_months": len(excluded), "inference": "Conventional OLS"}
    print(f"Factors {factor_names}: {len(models)} regressions, {len(data)} months; "
          f"excluded dates: {excluded.strftime('%Y-%m').tolist()}")
    return {"results": results, "fitted": fitted, "residuals": residuals,
            "models": models, "data": data, "excluded_dates": excluded, "metadata": metadata}

METRIC_LABELS = {
    'market_beta_t_zero': 'Market beta t-statistic (H0: beta = 0)',
    'market_beta_p_zero': 'Market beta p-value (two-sided H0: beta = 0)',
    'alpha': 'Alpha (monthly decimal return)',
    'market_beta': 'Market beta',
    'smb_beta': 'SMB beta',
    'hml_beta': 'HML beta',
    'alpha_se': 'Alpha standard error (monthly decimal return)',
    'market_beta_se': 'Market beta standard error',
    'smb_beta_se': 'SMB beta standard error',
    'hml_beta_se': 'HML beta standard error',
    'alpha_t': 'Alpha t-statistic (H0: alpha = 0)',
    'market_beta_t': 'Market beta t-statistic (H0: beta = 1)',
    'smb_beta_t': 'SMB beta t-statistic (H0: beta = 0)',
    'hml_beta_t': 'HML beta t-statistic (H0: beta = 0)',
    'alpha_p': 'Alpha p-value (two-sided H0: alpha = 0)',
    'market_beta_p': 'Market beta p-value (two-sided H0: beta = 1)',
    'smb_beta_p': 'SMB beta p-value (two-sided H0: beta = 0)',
    'hml_beta_p': 'HML beta p-value (two-sided H0: beta = 0)',
    'adjusted_r_squared': 'Adjusted R-squared',
    'residual_volatility': 'Residual volatility (monthly decimal return)',
}

def display_regression_tables(run):
    """Display and return every coefficient/inference/fit table in result-column order."""
    results = run["results"]
    tables = {}
    for metric in results.columns:
        if metric in {"size_quintile", "bm_quintile", "nobs"}:
            continue
        table = results.reset_index().pivot(index="size_quintile", columns="bm_quintile", values=metric)
        table = table.reindex(index=sorted(results.size_quintile.unique()),
                              columns=sorted(results.bm_quintile.unique()))
        tables[metric] = table
        print(METRIC_LABELS.get(metric, metric.replace("_", " ")))
        with pd.option_context("display.precision", 6):
            display(table)
    return tables

def export_regression(run, tables, output_dir, prefix, model_label):
    """Export full-precision tables, monthly fits/residuals, excluded dates, and metadata."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    run["results"].to_csv(output_dir / f"{prefix}_results.csv")
    for metric, table in tables.items():
        table.to_csv(output_dir / f"{prefix}_{metric}_5x5.csv")
    for output in ["fitted", "residuals"]:
        run[output].to_csv(output_dir / f"{prefix}_{output}_monthly.csv", index_label="Date")
    pd.Series(run["excluded_dates"], name="Date").to_csv(output_dir / "excluded_dates.csv", index=False)
    meta = run["metadata"]
    coefficient_names = [c for c in run["results"].columns if c == "alpha" or c.endswith("_beta")]
    metadata = {f"{name}_null": 1 if name == "market_beta" else 0 for name in coefficient_names}
    if "market_beta" in coefficient_names:
        metadata["market_beta_zero_null"] = 0
    metadata.update({
        "test_alternative": "two-sided", "model": model_label,
        "inference": "Conventional OLS (nonrobust)",
        "requested_start": meta["requested_start"].strftime("%Y-%m-%d"),
        "requested_end": meta["requested_end"].strftime("%Y-%m-%d"),
        "actual_start": meta["actual_start"], "actual_end": meta["actual_end"],
        "nobs": meta["nobs"], "excluded_months": meta["excluded_months"],
        "return_units": "monthly decimal",
        "residual_volatility": f"sqrt(SSE/(n-{len(meta['factors']) + 1}))",
        "sample_rule": "complete cases for all portfolios and selected model factors; comparison dates verified",
    })
    pd.DataFrame([metadata]).to_csv(output_dir / f"{prefix}_sample_metadata.csv", index=False)
    project_root = Path(__file__).resolve().parents[1]
    display_dir = output_dir.relative_to(project_root) if output_dir.is_relative_to(project_root) else output_dir
    print("Saved results to:", display_dir.as_posix())


def estimate_hac_inference(models, maxlags=6):
    """Return robust model objects and coefficient inference; no displays or exports.

    Preserve the original OLS fits. Use Bartlett weights, covariance small-sample
    correction, and Student-t inference. Market exposure tests 1; others test 0.
    """
    if not models:
        raise ValueError("Supply at least one fitted regression.")
    robust_models, rows = {}, []
    labels = {"const": "alpha", "Mkt-RF": "market_beta", "SMB": "smb_beta", "HML": "hml_beta"}
    for portfolio, fit in models.items():
        dates = fit.model.data.row_labels
        expected = pd.date_range(dates.min(), dates.max(), freq="ME")
        if not dates.equals(expected):
            raise ValueError("HAC requires consecutive chronological monthly observations.")
        if not isinstance(maxlags, int) or not 0 <= maxlags < fit.nobs:
            raise ValueError("maxlags must be an integer between 0 and nobs - 1.")
        size_token, value_token = portfolio.split()
        size, value = int(size_token.removeprefix("ME")), int(value_token.removeprefix("BM"))
        coefficient_specs = [(name, labels.get(name, f"{name}_beta"), 1 if name == "Mkt-RF" else 0)
                             for name in fit.model.exog_names]
        robust = fit.get_robustcov_results(
            cov_type="HAC", maxlags=maxlags, kernel="bartlett",
            use_correction=True, use_t=True,
        )
        robust_models[portfolio] = robust
        np.testing.assert_allclose(robust.params, fit.params, rtol=0, atol=0)
        intervals = robust.conf_int(alpha=0.05)
        for parameter, label, null in coefficient_specs:
            if parameter not in fit.model.exog_names:
                continue
            j = fit.model.exog_names.index(parameter)
            restriction = np.zeros(len(fit.params))
            restriction[j] = 1
            conventional_test = fit.t_test((restriction, null))
            robust_test = robust.t_test((restriction, null))
            rows.append({
                "portfolio": portfolio, "size_quintile": size, "bm_quintile": value,
                "coefficient": label, "null": null, "estimate": robust.params[j],
                "ols_se": fit.bse.iloc[j], "hac_se": robust.bse[j],
                "se_ratio": robust.bse[j] / fit.bse.iloc[j],
                "ols_t": np.asarray(conventional_test.tvalue).item(),
                "hac_t": np.asarray(robust_test.tvalue).item(),
                "ols_p": np.asarray(conventional_test.pvalue).item(),
                "hac_p": np.asarray(robust_test.pvalue).item(),
                "hac_ci_lower": intervals[j, 0], "hac_ci_upper": intervals[j, 1],
                "nobs": int(robust.nobs), "df_resid": robust.df_resid,
                "maxlags": maxlags, "kernel": "bartlett",
                "use_correction": True, "use_t": True,
            })
    return robust_models, pd.DataFrame(rows)


def market_beta_null_tests(models, robust_models=None):
    """Both two-sided market-beta tests, using each fitted covariance and t distribution.

    Return long-form rows keyed by portfolio, covariance and null. Reuse the
    existing HAC fits so bandwidth and finite-sample conventions cannot drift.
    """
    rows = []
    for portfolio, fit in models.items():
        if "Mkt-RF" not in fit.model.exog_names:
            continue
        variants = {"OLS": fit}
        if robust_models is not None:
            variants["HAC"] = robust_models[portfolio]
        j = fit.model.exog_names.index("Mkt-RF")
        for covariance, fitted in variants.items():
            restriction = np.zeros(len(fitted.params))
            restriction[j] = 1
            for null in (0, 1):
                test = fitted.t_test((restriction, null))
                rows.append({"portfolio": portfolio,
                    "size_quintile": int(portfolio.split()[0][2:]),
                    "bm_quintile": int(portfolio.split()[1][2:]),
                    "covariance": covariance, "null": null,
                    "market_beta": np.asarray(fitted.params)[j],
                    "standard_error": np.asarray(fitted.bse)[j],
                    "t_statistic": np.asarray(test.tvalue).item(),
                    "p_value": np.asarray(test.pvalue).item(),
                    "nobs": int(fitted.nobs), "df_resid": fitted.df_resid})
    return pd.DataFrame(rows)

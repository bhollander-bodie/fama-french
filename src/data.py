"""Reusable CSV cleaning and validation functions."""

from pathlib import Path

from io import StringIO

import numpy as np

import pandas as pd

from IPython.display import display

def load_monthly_table(path, section=None):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if section is not None:
        section_row = next(i for i, line in enumerate(lines) if line.strip() == section)
        header_row = section_row + 1
    else:
        # The factor file has a distinctive header but no monthly section title.
        header_row = next(
            i for i, line in enumerate(lines)
            if [part.strip() for part in line.split(",")] == ["", "Mkt-RF", "SMB", "HML", "RF"]
        )
    end_row = next(
        (i for i in range(header_row + 1, len(lines)) if not lines[i].strip()),
        len(lines),
    )
    table_text = "\n".join(lines[header_row:end_row])
    raw_data = pd.read_csv(StringIO(table_text), index_col=0)
    raw_data.columns = raw_data.columns.str.strip()
    if raw_data.empty:
        raise ValueError(f"No monthly observations found in {path}")
    print(f"Loaded {path.name}: {len(raw_data)} months, {len(raw_data.columns)} columns")
    return raw_data

def clean_monthly_returns(raw_data):
    # Work on a separate DataFrame so we can compare it with the imported data.
    parsed_data = raw_data.copy()

    # Replace both missing-value codes with NaN (a numeric missing value).
    # Do this BEFORE converting percentages to decimals.
    parsed_data = parsed_data.replace([-99.99, -999, "-99.99", "-999"], np.nan)

    # Convert the YYYYMM index into month-end dates.
    parsed_data.index = parsed_data.index.to_series().apply(lambda x: pd.to_datetime(str(x), format="%Y%m") + pd.offsets.MonthEnd(0))

    # Convert every portfolio column to numeric; existing NaN values are allowed.
    try:
        parsed_data = parsed_data.apply(pd.to_numeric, errors="raise")
    except (ValueError, TypeError) as error:
        # Coercion is diagnostic only: do not save this candidate as cleaned data.
        numeric_candidate = parsed_data.apply(pd.to_numeric, errors="coerce")
        invalid = parsed_data.notna() & numeric_candidate.isna()

        print("Cannot convert these return values:")
        for column in parsed_data.columns:
            for date, value in parsed_data.loc[invalid[column], column].items():
                print(f"Date: {date} | Portfolio: {column} | Value: {value!r}")

        raise ValueError(
            "Numeric conversion failed. Inspect the reported values and fix "
            "the import or documented missing-value handling before exporting."
        ) from error

    print("Return column types:")
    print(parsed_data.dtypes)

    # Convert returns from percent to decimal by dividing by 100.
    for column in parsed_data.columns:
        parsed_data[column] = parsed_data[column] / 100


    parsed_data.index.name = "Date"
    return parsed_data

def validate_monthly_returns(parsed_data):

    duplicate_months = parsed_data.index.duplicated()
    expected_months = pd.date_range(
        start=parsed_data.index.min(),
        end=parsed_data.index.max(),
        freq="ME",
    )
    missing_months = expected_months.difference(parsed_data.index)
    chronological_order = parsed_data.index.is_monotonic_increasing

    print("Duplicate months:")
    print(parsed_data.index[duplicate_months])

    print("Missing months:")
    print(missing_months)

    print("Chronological order:")
    print(chronological_order)

    # Report date coverage, missing values, and summary statistics.
    print("Start date:")
    print(parsed_data.index.min())
    print("End date:")
    print(parsed_data.index.max())

    print("Number of monthly rows:", len(parsed_data))

    # Detect missing return cells, distinct from entirely absent months.

    missing_value_report = report_missing_values(parsed_data)

    # describe() ignores missing returns and reports non-missing counts.
    # Returns are decimals: 0.01 means 1%. std is sample monthly volatility.
    summary_statistics = parsed_data.describe().T
    print("Monthly return summary statistics (decimal units):")
    display(summary_statistics)

    # Correlations use the overlapping non-missing observations for each pair.
    return_correlations = parsed_data.corr()
    print("Monthly return correlations:")
    display(return_correlations)


    return {"missing_values": missing_value_report, "summary": summary_statistics,
            "correlations": return_correlations, "missing_months": missing_months,
            "duplicate_months": parsed_data.index[duplicate_months],
            "chronological": chronological_order}

def check_column_order(data, expected, name):
    actual = data.columns.tolist()
    if actual != expected:
        missing = [column for column in expected if column not in actual]
        unexpected = [column for column in actual if column not in expected]
        raise ValueError(
            f"{name}: labels or order differ. Missing: {missing}; unexpected: {unexpected}. "
            f"Expected order: {expected}; actual order: {actual}. "
            "Check the selected source table; do not silently relabel columns."
        )
    print(f"{name}: all {len(expected)} column names and their order verified.")

def standardize_portfolio_names(data, source_columns, max_size, max_value):
    token_mapping = {
        "SMALL": "ME1", "BIG": f"ME{max_size}",
        "LoBM": "BM1", "HiBM": f"BM{max_value}",
    }
    name_mapping = {
        column: " ".join(token_mapping.get(token, token) for token in column.split())
        for column in source_columns
    }
    standardized = data.rename(columns=name_mapping).copy()
    expected = [f"ME{size} BM{value}" for size in range(1, max_size + 1)
                for value in range(1, max_value + 1)]
    check_column_order(standardized, expected, "Standardized portfolios")
    mapping_table = pd.DataFrame(name_mapping.items(), columns=["original", "standardized"])
    display(mapping_table)
    return standardized

def report_missing_values(data):
    missing_mask = data.isna()
    report = pd.DataFrame({
        "missing_count": missing_mask.sum(),
        "missing_percent": missing_mask.mean() * 100,
    })
    print("Missing returns by column (percent of observed rows):")
    display(report)
    print("Total missing return cells:", int(missing_mask.sum().sum()))

    affected_rows = data.loc[missing_mask.any(axis=1)]
    if not affected_rows.empty:
        print("Rows containing missing returns (NaN marks the missing cells):")
        display(affected_rows)
    return report

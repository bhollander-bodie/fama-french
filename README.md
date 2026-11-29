# Fama-French Three-Factor Replication

Does adding size and value factors to the market factor explain average returns across diversified US equity portfolios better than the CAPM?

**Status (2026-10-15):** Data preparation, factor validation, historical CAPM/FF3 regressions, HAC robustness checks, and the initial model comparison are implemented. Reusable helpers now live in `src/`; notebooks 01-04 retain the workflow, settings, and interpretation. Published-coefficient comparisons and time-period extensions remain to be completed.

## Research brief

This is an equity-focused replication of Fama and French (1993), *Common risk factors in the returns on stocks and bonds*. The working hypothesis is that FF3 reduces pricing errors and improves explanatory power relative to CAPM for 25 value-weighted portfolios formed from five size quintiles crossed with five book-to-market quintiles. This is a hypothesis to test, not a result to assume.

The original target sample is **July 1963-December 1991**. A separately labeled extension will use later data through the latest common month in the downloaded files. Reconstructing SMB and HML from six published portfolio series is included; rebuilding portfolios from individual CRSP/Compustat records and reproducing the paper's bond/TERM/DEF tests are outside scope.

- **Mkt-RF:** market return minus the one-month risk-free return.
- **SMB:** the average of the three small portfolios minus the average of the three big portfolios.
- **HML:** the average of the two high-book-to-market portfolios minus the average of the two low-book-to-market portfolios.
- **RF:** the monthly risk-free return, used to construct test-portfolio excess returns.

```text
SMB = (Small Value + Small Neutral + Small Growth)/3
    - (Big Value + Big Neutral + Big Growth)/3
HML = (Small Value + Big Value)/2 - (Small Growth + Big Growth)/2

CAPM: Ri - RF = alpha_i + beta_i*(RM - RF) + error_i
FF3:  Ri - RF = alpha_i + beta_i*(RM - RF) + s_i*SMB + h_i*HML + error_i
```

Compare identical observations using alphas, adjusted R-squared, and residual volatility; report conventional OLS inference and HAC robustness checks. Individual significant-alpha counts are not a joint model test. Investigate discrepancies rather than changing methods to force agreement.

## Data provenance

All three files were downloaded **2026-10-06** (the previously recorded October 6 download date). Their headers identify the **202608 CRSP database**. They are current-library downloads, not historical archive vintages selected to reproduce 1993 numbers exactly. Monthly coverage is July 1926-August 2026, 1,202 observations in each file.

| Dataset | Source download | Selected data |
|---|---|---|
| Six size/value portfolios | [6_Portfolios_2x3_CSV.zip](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/6_Portfolios_2x3_CSV.zip) | Monthly value-weighted returns |
| 25 size/value portfolios | [25_Portfolios_5x5_CSV.zip](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/25_Portfolios_5x5_CSV.zip) | Monthly value-weighted returns |
| Three factors and RF | [F-F_Research_Data_Factors_CSV.zip](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip) | Monthly Mkt-RF, SMB, HML, RF |

Consult the [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) for construction details. Original ZIP files are retained at the repository root; extracted source files are preserved in `data/raw/`. The project guide flags the January 2025 FIZ-to-CIZ transition; data revisions and construction changes mean modern files need not match original published estimates. Review redistribution terms before publishing source files or PDFs.

## Setup and execution

Verified local environment: 64-bit Python 3.14.7. `requirements.txt` pins direct dependencies; it is not a complete transitive lockfile.

From the repository folder in Windows PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

Skip environment creation if `.venv` already exists. Select that interpreter and notebook kernel in VS Code. Run `notebooks/01_data_validation.ipynb` from top to bottom with the project root or `notebooks/` as the working directory. It reads the local raw files and regenerates the cleaned CSVs and cumulative-factor figure. Automated downloading is available via `scripts/download_french_data.py`; full notebook execution remains a separate step.

## Completed validation

- Select the monthly value-weighted tables, excluding annual and equal-weighted sections.
- Replace -99.99/-999 missing codes, require numeric returns, convert YYYYMM to month-end dates, and divide percentages by 100.
- Report coverage, duplicate/skipped dates, missing returns, means, monthly volatility, quartiles, and correlations.
- Check original portfolio labels and ordering against the expected 2x3 and 5x5 layouts, then standardize cleaned headers to MEi BMj; display the mappings.
- Plot each dataset's latest 12 months and full-history compounded Mkt-RF, SMB, and HML indices.
- Outer-join onto a complete monthly calendar, preserving missing observations as nulls; verify the exported file reloads correctly.

Current combined output has **1,202 rows and 35 return columns**, with aligned endpoints, no duplicate dates, and no missing dates or return cells. CSVs use six decimal places, preserving the current source precision after percent-to-decimal conversion.

## Standalone input for subsequent notebooks

`data/processed/ff3_combined_monthly.csv` contains month-end `Date` labels and decimal returns:

| Prefix | Columns | Meaning |
|---|---:|---|
| `six__` | 6 | Factor-building portfolio total returns |
| `twenty_five__` | 25 | Test-portfolio total returns |
| `factor__` | 4 | Published Mkt-RF, SMB, HML, RF |

Cleaned portfolio headers use `MEi BMj`. Raw file headers are preserved. Token mappings are:

| Original token | Six portfolios (2x3) | 25 portfolios (5x5) |
|---|---|---|
| SMALL | ME1 | ME1 |
| BIG | ME2 | ME5 |
| LoBM | BM1 | BM1 |
| HiBM | BM3 | BM5 |

For example, `SMALL LoBM` becomes `ME1 BM1`; `BIG HiBM` becomes `ME2 BM3` or `ME5 BM5`. Numbered tokens remain unchanged, as do values and column order. Combined names include the source prefix, such as `six__ME1 BM1` and `twenty_five__ME1 BM1`.

In the six-portfolio table `ME2 BM2` means big/neutral; in the 25-portfolio table it means size quintile 2/book-to-market quintile 2. Preserve prefixes and use names rather than assuming interchangeable column positions. The 5x5 order is size first, then book-to-market within each size quintile.

Load in a fresh notebook (with `project_root` pointing at this repository):

```python
import pandas as pd
combined = pd.read_csv(
    project_root / "data/processed/ff3_combined_monthly.csv",
    index_col="Date", parse_dates=["Date"],
)
```

No in-memory variables from notebook 01 are needed. Subtract RF from test-portfolio returns later; do not subtract it again from Mkt-RF, SMB, or HML.

## Cumulative chart convention

The full-history charts use `product(1 + factor_return) - 1`, including a zero baseline before the first month. These are descriptive compounded factor-return indices. Mkt-RF is not the raw market total return, and its compounded index is not exactly cumulative market wealth minus bill wealth. SMB/HML are zero-net-investment spreads; compounding them imposes a normalization/rebalancing convention and does not by itself define a funded, implementable wealth path. Financing, margin, transaction costs, and shorting costs are not modeled.

![Full-history compounded factor-return indices](figures/cumulative_factor_returns.png)

## Project organization and next work

- `notebooks/01_data_validation.ipynb`: implemented loading, cleaning, checks, plots, and exports.
- `notebooks/02_factor_construction.ipynb`: reconstruct and validate SMB/HML, then create and verify 25-portfolio excess returns.
- `notebooks/03_regressions.ipynb`: historical CAPM/FF3 estimation, tables, plots, exports, and HAC checks.
- `notebooks/03_regressions_old.ipynb`: preserved implementation used for the numerical comparison check.
- `notebooks/04_analysis_interpretation.ipynb`: historical model comparison and a TODO for comparison with published results.
- `notebooks/05_extensions.ipynb`: TODOs for extended samples, subperiod comparisons, and rolling analysis.
- `data/raw/`, `data/processed/`: untouched inputs and generated tables.
- `figures/`, `report/`: charts and the eventual research report.
- `src/data.py`: reusable CSV parsing, cleaning, date/column validation, and label standardization.
- `src/models.py`: reusable regression estimation and regression table/display/export functions.
- `src/plots.py`: parameterized regression heatmaps and single-factor scatter plots.
- `tests/`: automated checks as the project develops; notebook validation and original-regression checks remain active.
- `testnotes.ipynb`, `pythontest.py`: practice files, not replication outputs.

Remaining deliverables include comparisons with published results, further economic interpretation, and subperiod or rolling analysis. Statistical fit alone does not establish an economic risk mechanism. Distinguish significance from economic magnitude, and historical replication from new extensions.

## References

- [Fama and French (1993), Journal of Financial Economics 33(1), 3-56](https://doi.org/10.1016/0304-405X(93)90023-5).
- *Fama-French Three-Factor Replication Project* (September 2026), local planning guide maintained separately from this repository.

## Excess-return input for regressions

Run notebook 02 after notebook 01. It exports `data/processed/25_portfolios_monthly_excess.csv`: month-end Date plus 25 MEi BMj columns, in decimals. These returns already have RF subtracted. Notebook 03 should load this file alongside published factors from the combined CSV, verify matching dates, and not subtract RF again. Missing portfolio returns or missing RF propagate to null excess returns. Original total returns remain in the combined file.


## Shared helpers and execution

Run notebooks 01, 02, 03, and 04 in order, each from a fresh kernel. Their setup cells support launching from the repository root or the `notebooks` directory; no extra package installation is needed. Restart the kernel after editing shared modules so Python reloads their definitions.

The regression function receives data explicitly, with no notebook globals:

```python
from src.models import run_regressions

run = run_regressions(
    "1963-07-31", "1991-12-31", ["Mkt-RF", "SMB", "HML"],
    excess=excess, factors=factors,
)
```

Notebook 03 uses `functools.partial` to bind `excess` and `factors`, retaining the convenient three-argument calls. Results include coefficient statistics, fitted returns, residuals, model objects, and sample information. Future timeframe experiments belong in notebook 05 and can import the same helpers. One-off analysis stays visible in notebook cells: factor reconstruction formulas, RF subtraction, date alignment, HAC workflow, summary calculations, and analysis-specific plots. Functions are extracted when they are reusable or were already meaningful helpers, not merely to shorten a cell.

Output locations are unchanged. Notebook 03 still exports to `results/regression_function_comparison/`; notebook 04 reads those files and exports its summaries to `results/analysis/`. The refactor was checked by executing the pre-refactor and refactored notebooks: all 173 CSV/PNG exports were byte-identical, all 66 displayed tables/figures matched, and regression estimates still matched the preserved original implementation.


## Refresh source data

From the repository root:

```powershell
.\.venv\Scripts\python.exe scripts/download_french_data.py
```

This downloads the current monthly six-portfolio, 25-portfolio, and FF3 archives and runs the existing parsing/cleaning functions plus schema, date, finite-value, vintage, coverage, and factor-reconstruction checks. A successful download creates a dated directory under `data/raw/snapshots/` with a provenance manifest. Failed validation does not change the `latest.json` pointer. Original raw files and all processed/results files remain untouched by the downloader.

In notebook 01, set `RAW_SNAPSHOT` to `"latest"` or the printed snapshot ID, then run notebook 01 and notebook 02 to refresh the processed tables. Pin an explicit snapshot ID for reproducibility. Running those notebooks replaces their standard generated exports; commit your current analysis before intentionally switching vintages. The historical and extension regression dates remain explicit settings. Download time, CRSP vintage, and latest observation month are recorded separately.

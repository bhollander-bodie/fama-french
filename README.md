# Fama-French Three-Factor Replication

Does adding size and value factors to the market factor explain average returns across diversified US equity portfolios better than the CAPM?

**Status (2026-11-29):** The five-notebook study is complete: data validation, historical CAPM/FF3 regressions, HAC checks, comparison with the paper, economic interpretation, and extensions through August 2026, including 639 rolling ten-year windows. A separate PDF research report is deferred; the notebooks contain the full analysis.

## Findings

CAPM remains a simple and intuitive model with powerful but limited explanatory ability. FF3 appears to surpass it in explanatory ability, but retains many limitations.

In the original July 1963–December 1991 sample, alpha magnitudes drop in 19 out of 25 portfolios when switching from CAPM to FF3, with less of a clear systematic pattern across portfolios. Certain portfolios, especially small-growth, present problems, but the improvements in model quality otherwise appear to be broad.

| Historical sample: 25 portfolios | CAPM | FF3 |
|---|---:|---:|
| Mean absolute alpha (percentage points/month) | 0.257 | 0.094 |
| Maximum absolute alpha (percentage points/month) | 0.538 | 0.368 |
| Average adjusted R-squared | 0.794 | 0.934 |
| Average residual volatility (percentage points/month) | 2.567 | 1.400 |
| Significant alphas: conventional OLS, p < 0.05 | 10 | 3 |
| Significant alphas: six-lag HAC, p < 0.05 | 10 | 3 |

These are individual significance counts, not a joint model test. Adjusted R-squared and residual volatility describe fit to monthly movements; alpha describes pricing errors in average returns.

![Historical CAPM and FF3 alpha comparison](figures/capm_ff3_alpha_comparison.png)

The January 1992–August 2026 extension tells a less tidy story. The average returns of both SMB and HML weaken (SMB more so), while Mkt-RF's average return grows. FF3 retains its higher explanatory power over CAPM, but both models' fit to monthly variation deteriorates. Pricing errors tell a mixed story: CAPM's mean absolute alpha falls from 0.257 to 0.173 percentage points per month, while FF3's rises from 0.094 to 0.116. Small-growth remains particularly difficult, with a CAPM alpha of -0.739 percentage points per month.

Over rolling ten-year windows, FF3 has higher average adjusted R-squared and lower average residual volatility in all 639 windows. Its mean absolute alpha is lower in 631 windows and its maximum absolute alpha is lower in 577. Small-growth still appears anomalous over broad swathes of the sample period.

![Rolling ten-year model performance](results/extensions/rolling_120m/figures/model_performance.png)

These findings point toward questions about how risk dynamics or pricing accuracy may have shifted as the stock market has continued to evolve. Risk compensation and mispricing both offer plausible explanations; better statistical fit alone does not choose between them. The notebooks explore these hypotheses rather than claim to have settled them.

### How close is the replication?

The broad loading patterns and model ranking match the paper, but individual estimates and some alpha-significance decisions differ. This is a **close replication with modern data**, not an exact numerical replication. The near-exact SMB/HML reconstruction in notebook 02 checks consistency within today's data vintage; it does not establish that the historical observations equal those used in 1993. Revisions and construction changes are plausible contributors, but dividend timing has not been isolated as the cause.

See [notebook 04](notebooks/04_analysis_interpretation.ipynb) for the complete published-result comparison and historical interpretation, and [notebook 05](notebooks/05_extensions.ipynb) for the subperiod, pooled, and rolling analyses.

## Research brief

This is an equity-focused replication of Fama and French (1993), *Common risk factors in the returns on stocks and bonds*. The study tests whether FF3 reduces pricing errors and improves explanatory power relative to CAPM for 25 value-weighted portfolios formed from five size quintiles crossed with five book-to-market quintiles.

The original target sample is **July 1963-December 1991**. The separately labeled extension covers **January 1992–August 2026**, with a pooled analysis of **July 1963–August 2026**. Reconstructing SMB and HML from six published portfolio series is included; rebuilding portfolios from individual CRSP/Compustat records and reproducing the paper's bond/TERM/DEF tests are outside scope.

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

The reproduction baseline uses snapshot `20261126T192655Z_01819af1`, downloaded November 26, 2026, with the **202609 CRSP vintage** and monthly coverage July 1926–September 2026 (1,203 months). The analytical endpoint remains **August 2026**. `reproduction.json` pins the snapshot and SHA-256 hashes of its archives, CSVs, manifest, and the paper-reference CSV. Original August-vintage files remain available as historical inputs; they are not the selected baseline.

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
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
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

Current combined output has **1,203 rows and 35 return columns**, with aligned endpoints, no duplicate dates, and no missing dates or return cells. CSVs use six decimal places, preserving the current source precision after percent-to-decimal conversion.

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

The [full-history factor chart](figures/cumulative_factor_returns.png) is generated by notebook 01.

## Project organization

- `notebooks/01_data_validation.ipynb`: implemented loading, cleaning, checks, plots, and exports.
- `notebooks/02_factor_construction.ipynb`: reconstruct and validate SMB/HML, then create and verify 25-portfolio excess returns.
- `notebooks/03_regressions.ipynb`: historical CAPM/FF3 estimation, tables, plots, exports, and HAC checks.
- `notebooks/04_analysis_interpretation.ipynb`: historical model comparison, complete paper comparisons, and economic interpretation.
- `notebooks/05_extensions.ipynb`: original/extension comparisons, full-sample regressions, and the completed 120-month rolling study.
- `data/raw/`, `data/processed/`: untouched inputs and generated tables.
- `figures/`, `report/`: charts and a reserved location for the deferred PDF report.
- `src/data.py`: reusable CSV parsing, cleaning, date/column validation, and label standardization.
- `src/models.py`: reusable regression estimation and regression table/display/export functions.
- `src/plots.py`: parameterized regression heatmaps and single-factor scatter plots.
- `tests/`: 13 automated tests, supplemented by notebook data and regression validation.

The notebook study is the current deliverable. A standalone PDF report and presentation can be added later; neither is required to run or read the analysis.

## References

- [Fama and French (1993), Journal of Financial Economics 33(1), 3-56](https://doi.org/10.1016/0304-405X(93)90023-5).
- *Fama-French Three-Factor Replication Project* (September 2026), local planning guide maintained separately from this repository.

## Excess-return input for regressions

Run notebook 02 after notebook 01. It exports `data/processed/25_portfolios_monthly_excess.csv`: month-end Date plus 25 MEi BMj columns, in decimals. These returns already have RF subtracted. Notebook 03 should load this file alongside published factors from the combined CSV, verify matching dates, and not subtract RF again. Missing portfolio returns or missing RF propagate to null excess returns. Original total returns remain in the combined file.


## Shared helpers and execution

Run notebooks 01-05 in order, each from a fresh kernel. Their setup cells support launching from the repository root or the `notebooks` directory; no extra package installation is needed. Restart the kernel after editing shared modules so Python reloads their definitions.

The regression function receives data explicitly, with no notebook globals:

```python
from src.models import run_regressions

run = run_regressions(
    "1963-07-31", "1991-12-31", ["Mkt-RF", "SMB", "HML"],
    excess=excess, factors=factors,
)
```

Notebook 03 uses `functools.partial` to bind `excess` and `factors`, retaining the convenient three-argument calls. Results include coefficient statistics, fitted returns, residuals, model objects, and sample information. Future timeframe experiments belong in notebook 05 and can import the same helpers. One-off analysis stays visible in notebook cells: factor reconstruction formulas, RF subtraction, date alignment, HAC workflow, summary calculations, and analysis-specific plots. Functions are extracted when they are reusable or were already meaningful helpers, not merely to shorten a cell.

Output locations are unchanged. Notebook 03 still exports to `results/regression_function_comparison/`; notebook 04 reads those files and exports its summaries to `results/analysis/`. The refactor was checked by executing the pre-refactor and refactored notebooks: all 173 CSV/PNG exports were byte-identical, all 66 displayed tables/figures matched, and regression estimates matched the original implementation at the time. The temporary notebook-to-notebook verification has since been retired.


## Refresh source data

From the repository root:

```powershell
.\.venv\Scripts\python.exe scripts/download_french_data.py
```

This downloads the current monthly six-portfolio, 25-portfolio, and FF3 archives and runs the existing parsing/cleaning functions plus schema, date, finite-value, vintage, coverage, and factor-reconstruction checks. A successful download creates a dated directory under `data/raw/snapshots/` with a provenance manifest. Failed validation does not change the `latest.json` pointer. Original raw files and all processed/results files remain untouched by the downloader.

In notebook 01, set `RAW_SNAPSHOT` to `"latest"` or the printed snapshot ID, then run notebook 01 and notebook 02 to refresh the processed tables. Pin an explicit snapshot ID for reproducibility. Running those notebooks replaces their standard generated exports; commit your current analysis before intentionally switching vintages. The historical and extension regression dates remain explicit settings. Download time, CRSP vintage, and latest observation month are recorded separately.


## Reproduce the analysis

### Run the project with one command

In VS Code, open **Terminal > New Terminal** and use a **PowerShell** terminal. Run the command from the repository root (the folder containing `README.md`, `scripts/`, and `notebooks/`), not inside a notebook cell.

After installing the dependencies, run:

```powershell
.\.venv\Scripts\python.exe scripts/reproduce.py
```

If the terminal is in another folder, first navigate to your checkout, for example:

```powershell
Set-Location 'C:\path\to\fama-french'
```

The command explicitly uses the project's `.venv` Python interpreter to execute `scripts/reproduce.py`. You do not need to activate the virtual environment or select a VS Code notebook kernel for this command; the script starts its own fresh kernels. It runs the saved files on disk, so save notebook/code edits before starting. Avoid running or editing those same notebooks while the pipeline is writing their outputs.

### One-time setup for a new checkout

On Windows with Python 3.14 installed, open PowerShell in the repository root and run:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

Then use the one-line execution command above. These setup commands create an isolated Python environment and install the locked dependencies; they are not needed on every run. Python 3.14.7 on Windows x64 is the verified environment. The checkout must include the pinned files listed in `reproduction.json`; the execution command reports missing or changed inputs rather than downloading replacements.

### What the execution command does

The command verifies pinned input hashes, checks package compatibility, runs the tests, and executes notebooks 01-05 in separate fresh kernels using the same interpreter. It saves notebook outputs and regenerates CSVs/figures. It does **not** download data. Allow several minutes for the rolling regressions; the default timeout is 1,800 seconds per cell. Override with `--timeout SECONDS` if necessary. Failures stop execution and identify the notebook/cell; earlier generated files may already have been refreshed. Diagnostics and failed-notebook copies go to ignored `.reproduction/`.

To check changes against existing results, capture a baseline **before** making the changes, then reproduce:

```powershell
.\.venv\Scripts\python.exe scripts/reproduce.py --capture-baseline
.\.venv\Scripts\python.exe scripts/reproduce.py --verify-baseline
```

The comparison checks all pre-existing CSVs under `data/processed/` and `results/`, preserving rows, columns, text and nulls, with numeric values rounded to ten decimal places. It does not compare PNG bytes or notebook execution counters. A change in the last retained digit can still trigger a mismatch; inspect differences before accepting a new baseline. New CSV paths are listed separately. The local baseline is ignored by Git; committed result files remain the reviewable reference.

`requirements.txt` lists direct dependencies; `requirements-lock.txt` records the full tested Windows environment. The test suite covers downloader failures and provenance, monthly parsing/cleaning, missing months, column ordering, the notebook factor/RF formulas, known regression coefficients, null hypotheses, HAC calendar checks, collinearity, and 120-month boundary selection. Notebook assertions additionally validate the actual rolling exports and selected windows.

## Repository maintenance decisions

- Keep the pinned raw snapshot and current generated results for auditability. Refreshing data is a separate deliberate operation; update the pinned snapshot, hashes, and baseline together when adopting a new vintage.
- Ignore disposable environments, test temporary files, and execution diagnostics. The redundant download snapshot and obsolete pre-refactor exports have been removed; original archival inputs and the pinned snapshot remain.
- The repository runner replaces the external ad hoc execution scripts used during development; no personal absolute paths are needed to run it.

## Reproduction verification

On November 28, 2026, a fresh Windows/Python 3.14.7 environment installed from `requirements-lock.txt` passed all **13 tests** and executed all five notebooks, including 639 rolling windows. All **405 baseline CSVs** matched under the documented ten-decimal comparison; no new CSV paths appeared. The pipeline took approximately six minutes on this machine, excluding dependency installation.  This verifies the stated environment, not every operating system or future dependency release.

The final rerun on November 29, 2026, using that locked environment and fresh kernels, again passed all **13 tests**, executed all five notebooks and 639 rolling windows, and reproduced all **405 CSVs** with no changed or additional CSV paths. This run includes the completed interpretation and removal of the temporary refactor verification.


On November 30, 2026, publication cleanup removed 109 obsolete files, including 94 legacy CSV exports. The retained CSV signatures were unchanged. A complete rerun passed all **13 tests**, all five notebooks and 639 rolling windows, and reproduced the reduced **311-CSV baseline**, with no changed or new CSV paths. The pinned source snapshot and original archival inputs remain intact. See [reproduction_verification.json](reproduction_verification.json) for the current verification record.

## Analysis endpoint versus data vintage

**Default: September 2026 CRSP data vintage; analysis through August 2026.** The default endpoint is `analysis_end` in `reproduction.json` (`2026-08-31`). Notebook 05 reads this setting for the extension, full sample and every rolling window. The historical replication remains July 1963–December 1991. Raw and cleaned files retain all available observations; data-quality checks may include months beyond the analytical cutoff.

Downloading is separate from adopting a release. `scripts/download_french_data.py` creates a new snapshot and updates the discovery pointer, but does not change the pinned snapshot, endpoint, processed data or estimates.

To deliberately extend the study:

1. Download newer data if needed. Inspect its manifest and validation results.
2. To adopt it, explicitly set notebook 01's `RAW_SNAPSHOT` and `reproduction.json`'s `snapshot_id` to the same fixed ID. Replace the old snapshot entries in `input_sha256` with SHA-256 hashes of the new snapshot files; retain the paper-reference hash. Merely choosing `latest` is not a reproducible baseline.
3. Set `analysis_end` to the desired month-end. You may change it without changing vintage when the pinned files already cover that month. Missing months stop execution; the endpoint is never silently shortened.
4. Run `scripts/reproduce.py`. This regenerates standard output locations; preserve your prior results in Git first. Directory names retain their original labels, so use CSV dates/metadata as the sample authority.
5. Review differences and update baseline-specific prose, counts and verification records before declaring a new reproduction baseline. The November 2026 verification record documents the August-endpoint run only.

Modern releases can revise old observations. Changing only the endpoint and changing the input vintage are distinct experiments; document both.

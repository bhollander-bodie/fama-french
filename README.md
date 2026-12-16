# Fama-French Three-Factor Replication

Does adding size and value factors to the market factor explain average returns across diversified US equity portfolios better than the CAPM?

In the original July 1963–December 1991 sample, adding size and value to the market factor reduced **mean absolute monthly alpha by 63.5%** across 25 equity portfolios. FF3 also beat CAPM on this measure in **631 of 639 rolling ten-year windows** through August 2026.

## Findings

Alpha magnitudes dropped in 19 out of 25 portfolios, and the systematic pattern across portfolios became less pronounced. Small-growth was the striking exception. Adding SMB and HML pushed its monthly alpha further below zero, from −0.265 to −0.368 percentage points.

| Historical sample: 25 portfolios | CAPM | FF3 |
|---|---:|---:|
| Mean absolute alpha (percentage points/month) | 0.257 | 0.094 |
| Maximum absolute alpha (percentage points/month) | 0.538 | 0.368 |
| Average adjusted R-squared | 0.794 | 0.934 |
| Average residual volatility (percentage points/month) | 2.567 | 1.400 |
| Significant alphas: conventional OLS, p < 0.05 | 10 | 3 |
| Significant alphas: six-lag HAC, p < 0.05 | 10 | 3 |

Each count comes from 25 individual tests. Adjusted R-squared and residual volatility describe fit to monthly movements. Alpha measures the pricing error in average returns.

![Historical CAPM and FF3 alpha comparison](report/capm_ff3_alpha_comparison.png)

The January 1992–August 2026 extension tells a less tidy story. The average returns of both SMB and HML weaken (SMB more so), while Mkt-RF's average return grows. FF3 retains its higher explanatory power over CAPM, but both models' fit to monthly variation deteriorates. Pricing errors tell a mixed story: CAPM's mean absolute alpha falls from 0.257 to 0.173 percentage points per month, while FF3's rises from 0.094 to 0.116. Small-growth remains particularly difficult, with a CAPM alpha of -0.739 percentage points per month.

Over rolling ten-year windows, FF3 has higher average adjusted R-squared and lower average residual volatility in all 639 windows. Its mean absolute alpha is lower in 631 windows and its maximum absolute alpha is lower in 577. Small-growth still appears anomalous over broad swathes of the sample period.

![Rolling ten-year model performance](report/model_performance.png)

The [six portfolios used to build SMB and HML](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/six_portfolios.html) and the [25 test portfolios](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/tw_5_ports.html) sort the same stocks by size and book-to-market, so we shouldn't assume FF3 would improve fit as much for portfolios sorted by industry or momentum.

These findings point toward questions about how risk dynamics or pricing accuracy may have shifted as the stock market has continued to evolve. Risk compensation and mispricing both offer plausible explanations; better statistical fit alone does not choose between them. The notebooks explore these hypotheses rather than claim to have settled them.

### How close is the replication?

The broad loading patterns and model ranking match the paper, but individual estimates and some alpha-significance decisions differ. This is a **close replication with modern data**, not an exact numerical replication. The near-exact SMB/HML reconstruction in notebook 02 checks consistency within today's data vintage; it does not establish that the historical observations equal those used in 1993. Revisions and construction changes are plausible contributors, but dividend timing has not been isolated as the cause.

The [summary tables](report/summary/) and charts use the September 2026 CRSP vintage. See [notebook 04](notebooks/04_analysis_interpretation.ipynb) for the complete published-result comparison and historical interpretation, and [notebook 05](notebooks/05_extensions.ipynb) for the subperiod, pooled, and rolling analyses.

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

Both models use the same months and portfolios. The comparison covers alpha, adjusted R-squared, and residual volatility, with conventional OLS and Newey–West standard errors.

## Reproduce the analysis

From the repository root in Windows PowerShell, create the environment once. The tested setup uses 64-bit Python 3.14.7 and the packages in `requirements-lock.txt`.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

Run the entire study with one command.

```powershell
.\.venv\Scripts\python.exe scripts/reproduce.py
```

**On a fresh checkout, the first run needs internet access.** It downloads the three archives directly from Dartmouth, validates them and keeps them in `data/raw/snapshots/`. Subsequent runs reuse the local files. No manual extraction or notebook edits are needed.

The runner checks dependencies, runs the tests and executes notebooks 01–05 in fresh kernels. Allow several minutes for the regressions across 639 rolling windows. Executed notebook copies and the run log go to `.reproduction/notebooks/` and `.reproduction/execution_report.json`. The notebooks and reference figures on GitHub retain the published results.

To work interactively, select the project environment as the VS Code kernel and run notebooks 01–05 in order. Notebook 01 uses the same download and cache logic as the runner. The remaining notebooks read local exports.

## Data provenance

The [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) permits publication of summary statistics, charts and figures and prohibits redistribution of its data. The repository includes code, [selected summaries](report/summary/), charts and a [transcription of published paper tables](FF3_paper_figures_notes.md). Git ignores the source archives, extracted files, processed returns and generated regression exports. Keep these files local.

| Dataset | Source download | Selected data |
|---|---|---|
| Six size/value portfolios | [6_Portfolios_2x3_CSV.zip](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/6_Portfolios_2x3_CSV.zip) | Monthly value-weighted returns |
| 25 size/value portfolios | [25_Portfolios_5x5_CSV.zip](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/25_Portfolios_5x5_CSV.zip) | Monthly value-weighted returns |
| Three factors and RF | [F-F_Research_Data_Factors_CSV.zip](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip) | Monthly Mkt-RF, SMB, HML, RF |

### Selecting the vintage

The published findings use the **September 2026 CRSP vintage**, downloaded November 26, 2026 as `20261126T192655Z_01819af1`. The **analysis ends in August 2026**. The library can revise historical observations, so a current download can yield different estimates even with the same cutoff. The [library documentation](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) describes the January 2025 change from FIZ to CIZ and other revisions.

| Runner option | Input selection |
|---|---|
| `--snapshot auto` (default) | Use the original snapshot if present. Otherwise use the latest validated local download, downloading once if needed. |
| `--snapshot pinned` | Require the original snapshot and manifest locally. Stop if anything is missing or changed. |
| `--snapshot latest` | Use the most recent successful local download, fetching one if the cache is empty. |
| `--snapshot ID` | Use the named local snapshot directory. |

A failed integrity check stops the run. [reproduction.json](reproduction.json) records the reference hashes and study dates. Each new download has its own manifest and SHA-256 checksums. A uniform LF/CRLF change in a CSV or JSON file is accepted only if reversing it restores the expected hash. ZIP files must match byte for byte. The runner records its selection in the execution log and notebook 01 writes `data/processed/source.json`.

To fetch a new release deliberately and run it, use both commands below. The downloader preserves earlier snapshots and updates `latest.json` only after validation.

```powershell
.\.venv\Scripts\python.exe scripts/download_french_data.py
.\.venv\Scripts\python.exe scripts/reproduce.py --snapshot latest
```

A new download leaves the study dates unchanged. To extend the sample, change `analysis_end` in `reproduction.json` to a month-end covered by the selected release. Notebook 05 uses that date for the extension, pooled sample and rolling analysis. The historical replication remains July 1963–December 1991. The written findings and charts in `report/` describe the original run.

## Project organization

| Notebook | Purpose |
|---|---|
| [01 — Data validation](notebooks/01_data_validation.ipynb) | Load the three datasets, validate dates and labels and align monthly returns. |
| [02 — Factor construction](notebooks/02_factor_construction.ipynb) | Reconstruct SMB and HML and subtract RF from each of the 25 portfolio returns. |
| [03 — Regressions](notebooks/03_regressions.ipynb) | Estimate CAPM and FF3 for the historical sample with conventional and HAC inference. |
| [04 — Analysis and interpretation](notebooks/04_analysis_interpretation.ipynb) | Compare the models and published results and interpret the differences. |
| [05 — Extensions](notebooks/05_extensions.ipynb) | Compare subperiods, estimate the pooled sample and examine rolling ten-year windows. |

The `src/` modules handle downloading, input selection, cleaning, regression estimation and plotting. Local runs write cleaned tables to `data/processed/` and estimates and plots to `results/` and `figures/`. A rerun replaces generated outputs and keeps the original downloads.

## Data validation

- Select the monthly value-weighted tables, excluding annual and equal-weighted sections.
- Replace -99.99/-999 missing codes, require numeric returns, convert YYYYMM to month-end dates, and divide percentages by 100.
- Report coverage, duplicate/skipped dates, missing returns, means, monthly volatility, quartiles, and correlations.
- Check original portfolio labels and ordering against the expected 2x3 and 5x5 layouts, then standardize cleaned headers to MEi BMj; display the mappings.
- Plot each dataset's latest 12 months and full-history compounded Mkt-RF, SMB, and HML indices.
- Outer-join onto a complete monthly calendar, preserving missing observations as nulls; verify the exported file reloads correctly.

The September 2026 combined table has **1,203 rows and 35 return columns**, with aligned endpoints, no duplicate dates, and no missing dates or return cells. CSVs use six decimal places, preserving the source precision after percent-to-decimal conversion.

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

Notebook 02 exports `data/processed/25_portfolios_monthly_excess.csv`. Each of the 25 columns already has RF subtracted. Notebook 03 uses these excess returns alongside the published factors and exports estimates to `results/regression_function_comparison/`. Notebook 04 reads those estimates and writes its comparisons to `results/analysis/`.

## Cumulative chart convention

The full-history charts use `product(1 + factor_return) - 1`, including a zero baseline before the first month. These are descriptive compounded factor-return indices. Mkt-RF is not the raw market total return, and its compounded index is not exactly cumulative market wealth minus bill wealth. SMB/HML are zero-net-investment spreads; compounding them imposes a normalization/rebalancing convention and does not by itself define a funded, implementable wealth path. Financing, margin, transaction costs, and shorting costs are not modeled.

The [full-history factor chart](report/cumulative_factor_returns.png) is generated by notebook 01.

## Reproduction verification

On December 16, 2026, [both verification runs](reproduction_verification.json) passed all 24 tests and finished all five notebooks and 639 rolling windows. The September snapshot reproduced all 311 baseline CSVs to ten decimal places. A separate run started with no data, downloaded the October release directly from Dartmouth and generated the same 311 output files. Estimates varied slightly across vintages.

Run the tests offline with `.\.venv\Scripts\python.exe -m pytest -q`. The download tests use synthetic files.

To check a code change, first run the full study and capture a local baseline. After editing, rerun with the same snapshot and verify the outputs.

```powershell
.\.venv\Scripts\python.exe scripts/reproduce.py --capture-baseline
# Make the code change here.
.\.venv\Scripts\python.exe scripts/reproduce.py --verify-baseline
```

The comparison checks every CSV under `data/processed/` and `results/` for missing or additional files, row and column order, text, nulls and numerical values rounded to ten decimal places. It excludes PNG bytes and notebook execution counters. Git ignores the local baseline in `.reproduction/`.

## References

- [Fama and French (1993), *Common risk factors in the returns on stocks and bonds*, Journal of Financial Economics 33(1), 3–56](https://doi.org/10.1016/0304-405X(93)90023-5).
- [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html).

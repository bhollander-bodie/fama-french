# Fama-French Three-Factor Replication

An equity asset-pricing research project in Python based on Fama and French (1993), *Common risk factors in the returns on stocks and bonds*.

**Research question:** Does adding size and value factors to the market factor explain average returns across 25 US size/book-to-market portfolios better than the CAPM?

**Status:** Initial setup. The local environment has passed basic regression, HAC standard-error, and chart-rendering checks. Data ingestion and the replication analysis have not yet been implemented; no empirical results are claimed.

## Scope

- Compare CAPM and Fama-French three-factor time-series regressions for the 25 value-weighted size/book-to-market portfolios.
- Reconstruct SMB and HML from the six published size/book-to-market portfolio return series and compare them with the published factors.
- Analyze the original July 1963-December 1991 sample, then extend through the latest common month available when data are downloaded.
- Document differences caused by data revisions, vintage, rounding, and construction methodology.

This is an equity-focused replication, not a replication of every stock-and-bond test in the paper. Constructing portfolios from individual CRSP/Compustat company records and reproducing TERM/DEF bond tests are outside the initial scope.

## Data and references

- [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html): monthly Fama/French three factors, 25 portfolios formed on size and book-to-market (5 x 5), and six portfolios formed on size and book-to-market (2 x 3).
- [Fama and French (1993)](https://doi.org/10.1016/0304-405X(93)90023-5), Journal of Financial Economics, 33(1), 3-56.
- Project planning reference: *Fama-French Three-Factor Replication Project* (September 2026); maintained separately from this repository.

Preserve original downloads and record each source URL, retrieval date, data vintage, weighting convention, and sample coverage. The guide flags the French library's January 2025 transition from CRSP FIZ to CIZ as a potential source of differences from historical results. Current downloads must not be assumed to reproduce the original publication exactly. Review redistribution terms before publishing source data or PDFs.

## Setup (Windows PowerShell)

The initial environment uses 64-bit Python 3.14.7. Direct package versions are recorded in `requirements.txt`; transitive dependencies are not fully locked.

Run the following from the repository folder for a new checkout:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

If `.venv` already exists, skip its creation. In VS Code, select `.venv\Scripts\python.exe` using **Python: Select Interpreter**, and select the same environment in the notebook's **Select Kernel** menu. Environment activation is not required for the explicit commands above.

The full analysis execution command will be documented once the pipeline exists. The current `pythontest.py` and `testnotes.ipynb` are practice files, not replication outputs.

## Planned methodology

1. Download and retain the untouched monthly return files.
2. Parse dates; identify missing-value codes; convert percentage returns to decimals; align observations across datasets.
3. Validate date coverage, duplicates, weighting conventions, portfolio order, and summary statistics.
4. Subtract the monthly risk-free return from each test portfolio's return. The published market factor is already an excess return; do not subtract RF from it again.
5. Estimate CAPM and FF3 on identical observations, including an intercept. Report conventional OLS inference and HAC standard errors as a robustness check.
6. Compare alphas, adjusted R-squared, residual volatility, and factor exposures. Distinguish individual alpha tests from a joint test; counting significant alphas is not a joint model test.
7. Validate factor reconstruction and compare selected historical results before extending the sample.

For each portfolio i:

```text
CAPM: Ri - RF = alpha_i + beta_i * (RM - RF) + error_i
FF3:  Ri - RF = alpha_i + beta_i * (RM - RF) + s_i * SMB + h_i * HML + error_i
```

Using returns on the six factor-building portfolios:

```text
SMB = (Small Value + Small Neutral + Small Growth) / 3
    - (Big Value + Big Neutral + Big Growth) / 3
HML = (Small Value + Big Value) / 2
    - (Small Growth + Big Growth) / 2
```

## Planned organization and outputs

```text
requirements.txt
README.md
data/raw/          Original downloads and provenance
data/processed/    Cleaned datasets
notebooks/         Validation, factor reconstruction, and regression analysis
src/               Reusable data and model functions
tests/             Data and calculation checks
figures/           Charts and heatmaps
report/            Research report
```

These folders describe the intended structure and have not all been created yet.

Expected outputs include summary statistics, CAPM/FF3 regression tables, alpha and loading heatmaps, factor-reconstruction checks, historical comparisons, and subperiod or rolling analysis.

## Interpretation and limitations

Statistical fit does not prove that SMB and HML represent specific economic risks. Separate statistical significance from economic magnitude, and replication results from post-publication extensions. Report discrepancies and unsuccessful checks openly rather than adjusting the analysis to force agreement with the paper.

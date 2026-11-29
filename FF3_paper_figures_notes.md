# Fama–French (1993): numerical reference

`FF3_paper_figures.csv` contains **1,470 published table entries**, transcribed from the supplied scan of *Common risk factors in the returns on stocks and bonds*, Journal of Financial Economics 33, 3–56. Source PDF: `G:\My Drive\+Career\projects\Fama French\Fama,French- Common risk factors in the returns on stocks and bonds.pdf`.

The text layer was used to locate results; the included table pages were inspected visually. This is a reference transcription, not a new set of estimates. No standard errors, p-values, or extra precision have been reverse-engineered from rounded numbers. Repeated or approximate summaries in the prose are not separate observations in this file.

## Coverage

| Table | Included | Entries |
|---|---|---:|
| 1 | All six grids of annual size/value portfolio characteristics | 150 |
| 2 | Return summaries, autocorrelations, and printed correlations not involving TERM, DEF, or RMO | 164 |
| 4 | CAPM stock and bond slopes, t statistics, adjusted R-squared, residual standard errors | 128 |
| 5 | SMB/HML-only stock and bond regressions | 192 |
| 6 | FF3 stock and bond regressions | 256 |
| 9a | Stock intercepts and t statistics for CAPM, SMB/HML-only, and FF3 | 150 |
| 9b | Corresponding bond intercepts and t statistics | 42 |
| 9c | Joint tests for those three specifications | 9 |
| 10 | January-dummy regressions of Mkt-RF, SMB, HML, and raw excess stock/bond returns | 175 |
| 11 | E/P and D/P portfolio summaries and CAPM/FF3 regressions | 204 |

Excluded: tables 3, 7, and 8; specifications (i) and (v) in tables 9a–9c; TERM/DEF/RMO rows and correlations; and table 10's five-factor residual regressions. RMO is excluded because its construction itself depends on TERM and DEF. Raw LTG and CB return summaries are retained: they do not require constructing those factors, although they require additional bond data.

`input_availability` separates **850 entries supported by the current return inputs** from 150 requiring portfolio characteristics, 266 requiring bond returns, and 204 requiring E/P- or D/P-sorted portfolio returns. Supported inputs do not mean every corresponding analysis has already been implemented. These extra results are reference material, not additions to the project's required scope.

## Conventions for comparisons

- Monthly sample: **July 1963–December 1991, 342 observations**. Table 1 instead averages **29 annual June formation dates, 1963–1991**.
- `ME1 BM1` means smallest size / lowest book-to-market; `ME5 BM5` means largest size / highest book-to-market. All stock return portfolios are value weighted.
- Returns, alphas, standard deviations, and residual standard errors are in **percent per month**. Multiply the project's decimal-return estimates by 100 for comparison. Slopes, t statistics, correlations, and R-squared are dimensionless.
- `printed_value` preserves decimal places and signed zero; load it as a string. `value` is numeric. Leading zeros were normalized for readability.
- All coefficient t statistics test against **zero**, including market beta. The notebook's market-beta-against-one t statistics therefore are not directly comparable.
- Tables 4–6 explicitly adjust R-squared and residual standard errors for degrees of freedom. Tables 10–11 use `r_squared_reported`: their own captions/footnotes do not explicitly settle the adjustment convention.
- Table 9c tests **25 stocks and seven bonds jointly**. Its probabilities are lower-tail probability levels, not upper-tail p-values. The reported bootstrap uses 10,000 simulations.
- `TB` denotes the Treasury-bill return corresponding to RF. RM, TB, LTG, and CB summaries use raw returns; stock/bond dependent returns elsewhere are excess returns. SMB/HML are zero-investment returns.
- Table 1 firm size is recorded in millions of dollars, the scale convention for market equity; its scan's table heading itself does not explicitly print the unit. E/P and D/P are portfolio-level ratios defined in the footnote, not simple averages of individual firms' ratios.
- Use the table and PDF/journal page fields to trace each value. Modern data are a different vintage; deviations from this reference do not by themselves identify their cause.

## Source issues preserved for review

`source_status` marks the following entries; explanatory details are also carried in the CSV:

1. **Table 5, ME1 BM1 and ME1 BM2, HML slopes:** the scan shows 0.95 and 0.57 without legible minus signs, but their t statistics are -9.72 and -6.19. Negative slopes are strongly implied. The visible positive values are preserved, not silently corrected; resolve these signs before using them in an automated comparison.
2. **Table 6, ME3 BM2:** HML slope is printed -0.00 while its t statistic is +0.05. Both are preserved.
3. **Table 11, high-D/P FF3:** alpha is printed -0.01 while its t statistic is +0.16. Both are preserved.

Validation checked row counts, uniqueness of table/model/portfolio/statistic keys, numeric completeness, and consistency of tables 4–6 adjusted R-squared with the reported residual standard errors and table 2 standard deviations, allowing for printed rounding.

Example: load the FF3 market-beta comparison grid:

```python
paper = pd.read_csv("../FF3_paper_figures.csv", dtype={"table": str, "printed_value": str})
selection = paper.query("table == '6' and asset_group == 'size_bm' and statistic == 'market_beta'")
published_betas = selection.pivot(index="size_quintile", columns="bm_quintile", values="value")
```

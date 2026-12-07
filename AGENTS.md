# Working in this repository

Adapted from the [Alberta population and education spending agent guide](https://github.com/casruta/AB-Population-Increase-vs-Education-Spending/blob/8938356af1cbddce9f2d8a8dafb0aeb76d78d3e4/AGENTS.md).

## Data accuracy

- Use official Government of Canada or Government of Alberta datasets. Use Environment and Climate Change Canada's historical daily station exports for this repository's observed weather series.
- Record the station ID and climate ID, source URL, retrieval date, observation window, units, quality flags, and coverage. Retain the original exports with their checksums. Verify published numbers against the exports and record the calculation for derived figures.
- Distinguish measured snowfall (cm), snow on ground (cm), and liquid-equivalent total precipitation (mm). Preserve missing values, measured zeros, and source flags. A trace coded as zero by the source remains flagged in the original export. Publish an accumulation total only when the full stated window has daily observations.
- Keep the Edmonton-area station network and the 2000–2024 baseline for the existing comparisons. Match station, measurement, and calendar dates. Report coverage and identify any partial months or years.

## Scope and verification

- Start with the [2026 refresh plan](docs/2026-refresh-plan.md) for the source, scope, and reproduction workflow.
- Make the smallest change that reaches the affected CSVs, calculations, charts, and README. Reuse the existing data format and analysis script. Use the standard library and installed dependencies for the refresh.
- For changes to the data or calculations, run `python -m unittest discover -v`. Reproduce the published tables from the retained station exports and compare them with the clean CSV and the README evidence.
- For changes to the analysis, run `MPLBACKEND=Agg python "Data Analysis/data_analysis.py" --output-dir /tmp/edmonton-weather-plots` and inspect the affected figures for correct units, dates, and coverage.
- Follow the [government-data analysis harness](docs/data-analysis-harness.md) for presentation choices. Reuse the existing formats for data refreshes. For a new format or material redesign, agree on the audience and format first.
- Diagnose failed checks and make focused corrections supported by the evidence. If a source conflict or coverage gap affects a claim, record it and withhold the affected claim. After fixing a failing check, run the applicable validation again.
- Cite the official sources in the change summary and disclose remaining gaps. Before merging, have a reviewer confirm changed source values or methods against the original ECCC exports.

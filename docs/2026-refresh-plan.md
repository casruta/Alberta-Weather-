# Refresh the 2026 Edmonton weather and snowfall data

The February 17, 2026 snapshot on `main` is the starting point. The first refresh covers January 1 through December 6, 2026, the latest completed Edmonton day at the time of the refresh. Report the latest observation date for each station and metric because ECCC releases and station coverage vary.

Follow [the repository's agent guide](../AGENTS.md), adapted from the Alberta population and education spending project, and its [government-data analysis harness](data-analysis-harness.md). Apply the [Ponytail guide](https://github.com/DietrichGebert/ponytail/blob/ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10/AGENTS.md) by using one on-demand refresh script, the existing data format, and the existing pandas and Matplotlib analysis. Keep the station IDs in the script, retain the raw ECCC exports, and test the cases that can change a published result.

## Branches and pull requests

| PR | Branch | Review |
| --- | --- | --- |
| 1. Plan and repository guidance | `docs/2026-weather-refresh-plan` | Review the adapted `AGENTS.md`, shared analysis harness, station scope, sources, comparison rules, agent assignments, and chart review criteria. |
| 2. Refresh script and tests | `2026-weather-refresh-script` | Review the on-demand command, source validation, and tests for duplicate dates, historical row preservation, and missing, zero, and trace observations. Verify that the script can reproduce outputs from archived inputs. |
| 3. Publish the 2026 refresh | `2026-weather-data-refresh` | Review the clean CSV, original ECCC archive, coverage and comparison tables, README, and regenerated figures. Include chart fixes and their tests with the figures they affect. |

Open PR 1 for review first. During review, PR 2 targets the plan branch and PR 3 targets the script branch so each PR shows only its own changes. Merge in order, bringing the next branch up to date with `main` after its prerequisite merges.

## Agent assignments

| Role | Work and handoff |
| --- | --- |
| Lead | Own the PR sequence and resolve source or methodology discrepancies. For PR 3, run the reviewed script against the agreed ECCC snapshot, regenerate the figures, and reconcile the CSVs, charts, and README before publication. |
| Source verifier | Confirm ECCC station and climate IDs, the latest available day for each metric, and snowfall coverage. Hand off the six original exports with their URLs, retrieval date, and checksums. |
| Implementation agent | Own the refresh command and tests for PR 2. Work from the agreed station list, existing CSV columns, station ID and Edmonton date keys, and source flag conventions. |
| Independent reviewer | Calculate totals, coverage, and baseline comparisons directly from the original exports. Verify that Edmonton Intl A reported 77.8 cm of snowfall from January 1 through December 6 across 340 reporting days and check the gaps at Edmonton Stony Plain UA. Compare the plotted rows with the calculated values and inspect the exported figures for PR 3. |

The source verifier and implementation agent can work in parallel once the station list and data format are agreed. The independent reviewer can check source values as soon as the archive is available and compare outputs after regeneration. Record any disagreement by station, date, metric, and source before publishing the affected result.

## Data workflow

| Step | Work | Verification |
| --- | --- | --- |
| 1. Confirm the sources | Use the [ECCC Historical Climate Data daily CSV exports](https://climate.weather.gc.ca/historical_data/search_historic_data_e.html). Cross-check station identity in the [ECCC GeoMet station inventory](https://api.weather.gc.ca/collections/climate-stations?f=html). Request one export per active station and year. Retain each original download, its URL, a SHA-256 checksum, and the retrieval date. | Verify the station and climate IDs and manually compare sample daily values with the official export. |
| 2. Refresh the clean data | Normalize ECCC's daily values to the existing ten columns. Reload January 1 through the cutoff to pick up backfill and corrections. Key each row by station ID and local date. Preserve the historical rows and retain the original daily quality flags in the source archive. | Reject duplicate dates, wrong station IDs, incomplete downloads, and unreviewed removals. Rerunning against the retained exports produces the same files. |
| 3. Recalculate comparisons | Use the four existing long-running stations and the 2000–2024 baseline for regional comparisons. Match each station and observed calendar day to the same station and calendar day in the baseline. Provide coverage by metric, show snowfall separately from snow depth and precipitation, and report a snow accumulation total only for a window with complete daily snowfall readings. | Check observation counts and latest dates. Verify that missing snowfall stays blank, trace flags remain available, and partial December compares with matching December dates. |
| 4. Update the published analysis | Refresh the 2026 tables and the existing heatmaps. Keep year-to-date figures out of full-year charts. Date the January–February exploratory figures as a historical snapshot and add the current coverage and sources to the README. | Regenerate from the checked-in inputs and check the results against the published README. |

## Chart review

Use the Financial Times' [Chart Doctor Visual Vocabulary](https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary) to match the chart to the question. Apply these rules to the figures in PR 3.

| Question | Display and review rule |
| --- | --- |
| How did daily temperature change? | Use a line for a daily series and leave gaps on unreported days. State the station coverage, dates, and units. |
| How much new snow fell at Edmonton Intl A? | Use daily columns in centimetres. Distinguish missing days from measured zero. If snow on ground is shown, use a separate panel with its own label. |
| How did 2026 differ from the 2000–2024 baseline? | Use zero-centred bars when showing departures. Compare the same stations and calendar dates and label partial periods explicitly, such as December 1–6. Keep annual charts to completed years. |
| Where were monthly precipitation totals higher or lower? | Keep the existing heatmap. Show a monthly total only when every day has a precipitation observation in the four-station daily series, and distinguish incomplete months from measured zero. |

Give the independent reviewer each exported figure and the exact CSV rows behind it. At GitHub README width, confirm that the labels and units are legible, the station and date range are clear, and gaps can be identified without colour alone. Run focused Python tests for the plotted values, matching date windows, and incomplete precipitation months.

## Station scope

The refresh includes the six Edmonton-area stations already present in the 2026 file. The remaining three stations have historical observations only. The airport's snowfall series is useful on its own. Its station ID 50149 opened after 2000, so it is outside the four-station comparison.

| ECCC station | Station ID | Climate ID | Role |
| --- | --- | --- | --- |
| Edmonton Blatchford | 27214 | 3012209 | Long-term comparison |
| Edmonton International CS | 27793 | 3012206 | Long-term comparison |
| Edmonton Stony Plain CS | 27492 | 301A001 | Long-term comparison |
| Edmonton Stony Plain UA | 1870 | 301222F | Long-term comparison. The clean file uses the historical label Edmonton Stony Plain. |
| Edmonton Intl A | 50149 | 3012216 | Tracked station, including daily snowfall |
| Edmonton Villeneuve A | 51758 | 3012229 | Tracked station |

ECCC reports snowfall at Edmonton Stony Plain UA only through July 14 in the reviewed 2026 export. The later dates for that station are missing. Report Edmonton Intl A's later snowfall as an airport observation, and leave the regional snowfall comparison blank where the long-term stations have no matching observations.

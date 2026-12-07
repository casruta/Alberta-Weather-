# Edmonton Weather Analysis

Six Edmonton-area stations report in the 2026 snapshot, which runs from **January 1 through December 6**. The four long-running stations provide the matched 2026 comparisons with the **2000–2024** baseline.

## 2026 update through December 6

- **Edmonton Intl A recorded 77.8 cm of new snowfall** across all 340 days, including 38 trace days. The latest measurable snowfall was 1.6 cm on December 1. The station reported 1 cm of snow on the ground on December 6.
- **December 1–6 was 5.40 °C warmer than the matched baseline.** The mean was −3.61 °C versus −9.01 °C across 17 matched station-days from three stations.
- **December 1–6 snow depth averaged 0.56 cm** versus 9.48 cm on the matched baseline days. The four long-running stations have a gap in fresh snowfall after July 14. The airport's snowfall series has its own station coverage.
- **June total precipitation reached 240.71 mm.** The heatmap sums the regional daily means from all 30 dates. The outlier review checked contributing observations and station coverage.

![Three charts showing Edmonton-area daily mean temperature, airport snowfall, and monthly temperature departures through December 6, 2026](Data%20Analysis/plots/fig9_weather_year_to_date.png)

The top panel averages readings from the long-running stations reporting on each day. The middle panel shows daily new snowfall at Edmonton Intl A. The bottom panel compares temperature using matched stations and calendar dates. See the [station coverage](Clean%20Data/2026_station_coverage.csv) and [matched monthly values](Exploratory%20Data%20Analysis/2026_vs_baseline_summary.csv).

## How 2026 compared with the baseline

![Matched 2026 daily and monthly weather comparisons with the 2000–2024 baseline](Data%20Analysis/plots/fig10_2026_matched_weather.png)

The comparison uses the same station and calendar day in the baseline. The December panel covers December 1–6. Temperatures and temperature differences use °C. Daily total precipitation is measured in millimetres of liquid equivalent.

### Snowfall and snow depth

![2026 airport snowfall and matched snow measurements for the long-running stations](Data%20Analysis/plots/fig11_2026_snowfall_and_depth.png)

The airport snowfall series measures new snow at a single station. Stony Plain UA supplies the matched 2026 snowfall readings in the long-running network. Snow on the ground measures depth in centimetres. The [coverage table](Clean%20Data/2026_station_coverage.csv) lists the latest observations, reporting days, and trace counts.

### Station comparisons

![Monthly temperature and snow depth differences by long-running Edmonton-area station in 2026](Data%20Analysis/plots/fig12_2026_station_comparison.png)

Each station is compared with its own earlier readings on matching dates. The [station-level values and matched day counts](Exploratory%20Data%20Analysis/2026_vs_baseline_by_station.csv) show where a comparison is available.

## Year-to-date and long-term context

| January 1–December 6 | 2026 observed | 2026 matched | 2025 matched | 2000–2024 matched mean |
| --- | ---: | ---: | ---: | ---: |
| Mean temperature | 5.76 °C | 5.84 °C | 6.12 °C | 4.83 °C |
| Days with mean below −20 °C | 5 | 5 | 15 | 9.48 |
| Days with mean above 25 °C | 0 | 0 | 0 | 0.52 |
| Freeze-thaw days | 107 | 99 | 90 | 90.52 |

The observed column uses all 340 reported dates. The matched columns use the same 746 station-days across 325 calendar dates in each comparison year. The historical column averages the matched yearly results. [Year-to-date values and coverage](Data%20Analysis/plots/2026_year_to_date_summary.csv)

## Historical seasonal reference

![Historical seasonal temperature reference from the long-running station network](Data%20Analysis/plots/fig13_baseline_temperature.png)

![Historical snowfall and snow depth reference for the Edmonton-area stations](Data%20Analysis/plots/fig14_baseline_snow.png)

These figures use the 2000–2024 reference period. Within that period, Stony Plain UA reported snowfall in every year. The other three stations have snowfall observations through 2007. The [visualization audit](docs/readme-visualization-audit.md) describes the inputs for each view.

<details>
<summary>Monthly heatmaps through December 6, 2026</summary>

![Edmonton daily mean temperature averaged by month and year](Data%20Analysis/plots/fig1_heatmap_mean_temp.png)

December 2026 averages the days reported through December 6.

![Edmonton monthly total precipitation with crosses for incomplete months](Data%20Analysis/plots/fig2_heatmap_precipitation.png)

Each total sums the available-station daily averages for a month with observations on every day. An × marks an incomplete month.

![Edmonton monthly mean snow depth with crosses for missing months](Data%20Analysis/plots/fig3_heatmap_snow_on_ground.png)

Monthly snow depth averages the daily values available in each month. An × marks a month without observations.

</details>

<details>
<summary>Full-year trends and extreme days through 2025</summary>

![Annual mean temperature and long-term trend for completed years](Data%20Analysis/plots/fig4_annual_temp_trend.png)

The fitted trend uses 2000–2024.

![Days with a regional mean below −20 °C by completed year](Data%20Analysis/plots/fig5_extreme_cold_days.png)

![Days with a regional mean above +25 °C by completed year](Data%20Analysis/plots/fig6_extreme_hot_days.png)

![Observed freeze-thaw days by completed year](Data%20Analysis/plots/fig7_freeze_thaw_cycles.png)

Freeze-thaw days have a daily minimum below 0 °C and a maximum above 0 °C.

![Annual mean temperature differences for 2000–2025 relative to the year 2000](Data%20Analysis/plots/fig8_annual_temp_anomaly.png)

The zero line is the year 2000 annual mean of **3.08 °C**. Each bar compares a completed year with 2000. The 2025 annual mean was **1.54 °C warmer** than the reference year.

</details>

## Outlier review

The review checked unusual readings against the official ECCC exports and recorded the source flags, sample sizes, and available readings from nearby stations. All verified readings were retained. June's high precipitation total remains on the full heatmap scale. [Outlier methods and audit rows](docs/2026-outlier-audit.md)

## Data refresh and reproduction

Run from the repository root with Python 3.10 or later, pandas, Matplotlib, NumPy, and SciPy. The [ECCC source archive](Clean%20Data/2026_eccc_sources.zip) contains the original observations, quality flags, and source checksums. The [Government of Canada station data portal](https://climate.weather.gc.ca/historical_data/search_historic_data_e.html) provides the original daily files.

```bash
python refresh_weather.py --source-archive "Clean Data/2026_eccc_sources.zip" --output-dir validation-output
MPLBACKEND=Agg python "Data Analysis/data_analysis.py"
python check_outliers.py --output docs/2026-outlier-audit.csv
python -m unittest discover -v
```

For a new ECCC snapshot, run `python refresh_weather.py --through YYYY-MM-DD` with the last completed date to include.

See the [figure-by-figure audit](docs/readme-visualization-audit.md) for sources and methods. The [February 2026 exploratory analysis](Exploratory%20Data%20Analysis/EDA_Summary.md) preserves the original figures and the 2025 comparison.

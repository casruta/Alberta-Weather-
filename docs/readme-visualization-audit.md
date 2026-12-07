# README visualization audit through December 6, 2026

The audit covers the 22 images embedded in the previous README and the per-station image referenced by filename. The current views use the checked-in January 1–December 6 ECCC snapshot. The 2000–2024 comparison window uses the four long-running stations and matches available station dates where applicable.

The earlier images are held in the [exploratory record](../Exploratory%20Data%20Analysis/EDA_Summary.md). The active figures are reproduced by `Data Analysis/data_analysis.py`.

## Figure inventory

Earlier exploratory files are in `Exploratory Data Analysis/`. Active files are in `Data Analysis/plots/`.

| Previous README figure | Active 2026 view or reference | Audit decision |
| --- | --- | --- |
| `fig9_weather_year_to_date.png` | `fig9_weather_year_to_date.png` | Verified daily regional temperature, daily airport snowfall, and all monthly mean-temperature departures. |
| `fig2_monthly_temp_normals.png` | `fig13_baseline_temperature.png` | Use the fixed 2000–2024 comparison period for the seasonal reference. |
| `fig4_snowfall.png` | `fig11_2026_snowfall_and_depth.png`, `fig14_baseline_snow.png` | Use station-specific snowfall and report the available coverage. The old cross-station sum has been retired from the current view. |
| `fig5_temp_violin.png` | `fig13_baseline_temperature.png` | Rebuild monthly daily temperature distributions from the historical reference. |
| `fig6_extreme_days.png` | `fig5_extreme_cold_days.png`, `fig6_extreme_hot_days.png` and the year-to-date table | Compare the finished calendar years and report the current cutoff in its own table. |
| `fig7_snow_on_ground.png` | `fig14_baseline_snow.png`, `fig11_2026_snowfall_and_depth.png` | Verify the historical snow-depth reference and show a daily matched 2026 view. |
| `fig8_2025_vs_baseline_mean_temp.png` | `fig10_2026_matched_weather.png` | Use the 2026 mean and matched baseline for each reporting window. |
| `fig9_2025_vs_baseline_max_min.png` | `fig10_2026_matched_weather.png` | Replace 2025 with 2026 in the maximum and minimum temperature comparison. |
| `fig10_2025_vs_baseline_snowfall.png` | `fig11_2026_snowfall_and_depth.png` | Show 2026 regional matched snowfall where the observations exist. |
| `fig11_2025_vs_baseline_snow_on_ground.png` | `fig11_2026_snowfall_and_depth.png` | Compare the current snow depth with the matched historical days. |
| `fig12_annual_temp_context.png` | `fig4_annual_temp_trend.png`, `fig8_annual_temp_anomaly.png` and the year-to-date table | Compare completed years in the annual charts and compare 2026 on the matched year-to-date window. |
| `fig13_2026_daily_mean_temp.png` | `fig10_2026_matched_weather.png` | Extend the daily temperature comparison from February 17 to December 6. |
| `fig14_2026_monthly_all_metrics.png` | `fig10_2026_matched_weather.png`, `fig11_2026_snowfall_and_depth.png` | Extend the matched temperature, precipitation, snowfall, and snow-depth views. |
| `fig15_2026_daily_snow.png` | `fig9_weather_year_to_date.png`, `fig11_2026_snowfall_and_depth.png` | Show the airport's full daily snowfall series and the daily matched regional snow depth. |
| `fig16_2026_per_station.png` | `fig12_2026_station_comparison.png` | Extend the station comparisons and label their matched day counts. |
| `fig1_heatmap_mean_temp.png` | `fig1_heatmap_mean_temp.png` | Verify the mean for every available year and month. December 2026 covers six days. |
| `fig2_heatmap_precipitation.png` | `fig2_heatmap_precipitation.png` | Verify the daily sums for complete months and the markers for incomplete months. Keep June's verified extreme on the full scale. |
| `fig3_heatmap_snow_on_ground.png` | `fig3_heatmap_snow_on_ground.png` | Verify the daily averaging and coverage for each month. |
| `fig4_annual_temp_trend.png` | `fig4_annual_temp_trend.png` | Verify the completed-year averages and the 2000–2024 regression. |
| `fig5_extreme_cold_days.png` | `fig5_extreme_cold_days.png` | Verify the completed-year counts below −20 °C. |
| `fig6_extreme_hot_days.png` | `fig6_extreme_hot_days.png` | Verify the completed-year counts above +25 °C. |
| `fig7_freeze_thaw_cycles.png` | `fig7_freeze_thaw_cycles.png` | Apply a strict zero boundary. Floating-point noise had counted six exact-zero days. The corrected 2000–2024 average is 103.88 days. |
| `fig8_annual_temp_anomaly.png` | `fig8_annual_temp_anomaly.png` | Compare completed years with the 2000 annual mean of 3.08 °C. Subtract the unrounded 2000 mean before rounding figure labels. |

## Sources and calculation checks

- Use the [clean daily CSV](../Clean%20Data/edmonton_weather_clean.csv) for the daily plots, seasonal figures, monthly heatmaps, and completed-year figures. The [source archive](../Clean%20Data/2026_eccc_sources.zip) retains the six original 2026 ECCC exports and their quality flags and checksums.
- The [monthly](../Exploratory%20Data%20Analysis/2026_vs_baseline_summary.csv) and [per-station](../Exploratory%20Data%20Analysis/2026_vs_baseline_by_station.csv) tables give the exact matched monthly numbers, units, report counts, and date windows. Daily matched views use only station-calendar days with both a 2026 observation and an available reference value.
- The [coverage table](../Clean%20Data/2026_station_coverage.csv) records station identities, reporting dates, observation counts, and traces. Late-year four-station snowfall is unavailable. Airport snowfall uses station 50149.
- The [year-to-date summary](../Data%20Analysis/plots/2026_year_to_date_summary.csv) compares the same available station and calendar-day pairs across 2000–2024, 2025, and 2026. Average the matched stations for each date, then compute the mean or apply the daily thresholds. The baseline averages each year's result. The observed 2026 column uses all dates with observations.
- The December 1–6 matched mean temperature is −3.61 °C versus −9.01 °C over 17 station-days. December 2026 remains incomplete in the precipitation heatmap. The [archived analysis](../Exploratory%20Data%20Analysis/EDA_Summary.md) shows the earlier February 1–17 comparison under its original dates. The current February comparison uses the completed month.
- The [outlier review](2026-outlier-audit.md) records station and month screening, checks against the original observations, and the coverage test for the 240.71 mm June precipitation total.

Apply [Chart Doctor's Visual Vocabulary](https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary) when reviewing the plots at README width. Check direct labels and units, marked gaps, partial windows, and full scales for verified extremes. Confirm all figures and numerical text against shared inputs before publishing.

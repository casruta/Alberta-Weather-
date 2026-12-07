# Outlier review through December 6, 2026

The review checked all 1,799 station-days from six Edmonton-area stations against the values and flags in the original ECCC exports. All six fresh downloads also matched the SHA-256 hashes in the archive manifest. The checks found no temperatures out of order or negative accumulation or depth readings in the 2026 snapshot or in the 2000–2024 reference data. [Archived ECCC exports](../Clean%20Data/2026_eccc_sources.zip)

## Screening and disposition

- Group historical readings by station, metric, and calendar month within 2000–2024. Compare temperatures with the 1st and 99th percentiles. For measurable rainfall, snowfall, precipitation, and snow depth, use the 99th percentile of positive readings so zeros stay out of the threshold calculation.
- Use percentiles with at least 100 historical readings in the group. For groups with fewer, check the source for all reported daily values and record the largest current positive value for each affected station, metric, and month. The CSV records the sample size, applicable limit, original ECCC flag, and available adjacent-day and peer-station observations for each daily entry.
- Retain and distinguish unavailable values, measured zero, and trace readings. The 0.1 mm rainfall entry at Edmonton Intl A on February 1 carries ECCC's `L` flag for uncertain occurrence. It remains 0.1 mm with that flag in the audit. The original day-quality marker on 111 Edmonton Stony Plain UA station-days is preserved as supplied. [ECCC technical documentation](https://climate.weather.gc.ca/doc/Technical_Documentation.pdf#page=25)

The audit contains 127 daily readings beyond the percentile limits, 25 maximum readings from sparse reference groups, one uncertain-occurrence flag, and one unusually high monthly precipitation total. Comparing the records with the source supported retaining the reported observations. The review required zero source corrections or exclusions.

## June precipitation

June 2026 recorded **240.71 mm**, calculated by summing 30 daily means across the reporting stations in the four-station series. The highest of 25 complete Junes in the 2000–2024 comparison was **134.56 mm**.

| Station | Reporting days in June | June 1 (mm) | June 21 (mm) |
| --- | ---: | ---: | ---: |
| Edmonton Blatchford | 29 of 30 | 41.0 | 63.8 |
| Edmonton International CS | 29 of 30 | 33.9 | 46.2 |
| Edmonton Stony Plain UA | 18 of 30 | 52.8 | Unavailable |
| Edmonton Stony Plain CS | 30 of 30 | 35.2 | 73.3 |
| Daily mean | 30 of 30 regional days | 40.725 | 61.1 |

Those two days account for **42.3%** of the monthly total. Using the other three stations throughout June gives **240.00 mm**, a difference of **0.71 mm** from the published four-station series. The heatmap retains the full **240.71 mm** value. [Daily observations](../Clean%20Data/edmonton_weather_clean.csv)

## Reproduce the audit

```bash
python check_outliers.py --output docs/2026-outlier-audit.csv
```

[Audit rows and source flags](2026-outlier-audit.csv)

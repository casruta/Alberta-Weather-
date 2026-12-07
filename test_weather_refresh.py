from datetime import date
import unittest

import pandas as pd

from refresh_weather import COLUMNS, FIELDS, SNOWFALL, merge_year, monthly_comparisons
from refresh_weather import station_coverage, station_observations


class WeatherRefreshTest(unittest.TestCase):
    def test_station_export_preserves_blank_zero_and_trace(self):
        row = {"Station Name": "EDMONTON INTL A", "Climate ID": "3012216", "Data Quality": ""}
        row.update({column: "" for columns in FIELDS.values() for column in columns})
        snowfall = [
            dict(row, **{"Date/Time": "2026-01-01", "Total Snow (cm)": "0.0", "Total Snow Flag": "T"}),
            dict(row, **{"Date/Time": "2026-01-02", "Total Snow (cm)": "0.0"}),
            dict(row, **{"Date/Time": "2026-01-03", "Mean Temp (°C)": "-3.5"}),
            dict(row, **{"Date/Time": "2026-01-04", "Total Snow (cm)": "0.4"}),
        ]
        cutoff = date(2026, 1, 3)
        export = pd.DataFrame(snowfall).to_csv(index=False).encode()
        observations, source = station_observations(export, "50149", cutoff)
        self.assertEqual(observations[SNOWFALL].tolist(), ["0", "0", ""])
        coverage = station_coverage({"50149": observations}, {"50149": source}, cutoff)
        snow = coverage.loc[coverage["Metric"].eq(SNOWFALL)].iloc[0]
        self.assertEqual(snow["Days observed"], 2)
        self.assertEqual(snow["Trace days"], 1)
        self.assertEqual(snow["Full-window total"], "")
        duplicate = pd.DataFrame(snowfall + snowfall[:1]).to_csv(index=False).encode()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            station_observations(duplicate, "50149", cutoff)

    def test_refresh_preserves_history_and_refuses_to_drop_station_days(self):
        existing = pd.DataFrame(
            [["1870", "EDMONTON STONY PLAIN", "2025/12/31", *([""] * len(FIELDS))],
             ["1870", "EDMONTON STONY PLAIN", "2026/01/01", *([""] * len(FIELDS))]],
            columns=COLUMNS,
        )
        revised = existing.iloc[1:].copy()
        revised[SNOWFALL] = "2.7"
        result = merge_year(existing, revised, 2026)
        pd.testing.assert_frame_equal(result.iloc[:1], existing.iloc[:1])
        self.assertEqual(result.iloc[1][SNOWFALL], "2.7")
        with self.assertRaisesRegex(ValueError, "remove existing station dates"):
            merge_year(existing, revised.iloc[:0], 2026)
        previously_reported = revised.assign(**{"Mean Temperature (C)": "-3.5"})
        with self.assertRaisesRegex(ValueError, "remove a recorded measurement"):
            merge_year(previously_reported, revised, 2026)

    def test_baseline_matches_dates_and_excludes_airport_snowfall(self):
        days = pd.DataFrame([
            {"Station ID": "1870", "Date": "2000/12/01", SNOWFALL: "2"},
            {"Station ID": "1870", "Date": "2000/12/02", SNOWFALL: "100"},
            {"Station ID": "1870", "Date": "2026/12/01", SNOWFALL: "4"},
            {"Station ID": "1870", "Date": "2026/12/02", SNOWFALL: ""},
            {"Station ID": "50149", "Date": "2026/12/02", SNOWFALL: "8"},
        ]).reindex(columns=COLUMNS, fill_value="")
        regional, _ = monthly_comparisons(days, date(2026, 12, 2))
        snow = regional.loc[regional["Month"].eq("2026-12") & regional["Metric"].eq(SNOWFALL)].iloc[0]
        self.assertEqual((snow["Baseline mean (2000-2024)"], snow["2026 mean"]), (2, 4))
        self.assertEqual(snow["Matched station-days"], 1)
        self.assertEqual(snow["Through"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()

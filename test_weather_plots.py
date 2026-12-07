from pathlib import Path
import runpy
import unittest

import pandas as pd


ANALYSIS = Path(__file__).parent / "Data Analysis/data_analysis.py"


class WeatherPlotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.analysis = runpy.run_path(ANALYSIS)

    def test_dry_month_is_distinct_from_incomplete_month(self):
        dates = pd.date_range("2026-01-01", "2026-03-03")
        daily = pd.DataFrame({"Date": dates, "Total Precipitation (mm)": 0.0})
        daily.loc[daily["Date"].eq("2026-02-03"), "Total Precipitation (mm)"] = None
        totals = self.analysis["monthly_precipitation"](daily)
        self.assertEqual(totals.iloc[0], 0)
        self.assertTrue(totals.iloc[1:].isna().all())
        self.assertTrue(self.analysis["completed_calendar_years"](daily).empty)

    def test_daily_series_keeps_missing_readings_and_uses_airport_snowfall(self):
        dates = pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"])
        raw = pd.DataFrame({
            "Date": dates, "Station ID": [50149, 27214, 50149], "Total Snow (cm)": [0, 9, 2],
        })
        daily = pd.DataFrame({"Date": dates[[0, 2]], "Mean Temperature (C)": [1, -3]})
        series = self.analysis["year_to_date_series"](raw, daily, dates[-1])
        self.assertEqual(series["Total Snow (cm)"].dropna().tolist(), [0, 2])
        self.assertTrue(series.loc[dates[1]].isna().all())
        self.assertEqual(series.index.tolist(), dates.tolist())

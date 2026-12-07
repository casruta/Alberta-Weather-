from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock, patch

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

    def test_airport_total_requires_snowfall_on_every_date_in_the_window(self):
        dates = pd.date_range("2026-01-01", "2026-02-02")
        raw = pd.DataFrame({"Date": dates, "Station ID": 50149, "Total Snow (cm)": 0.0})
        raw.loc[raw["Date"].eq(pd.Timestamp("2026-01-15")), "Total Snow (cm)"] = None
        monthly = self.analysis["readme_airport_monthly_snow"](raw, dates[-1])
        self.assertTrue(pd.isna(monthly.iloc[0]))
        self.assertEqual(monthly.iloc[1], 0)

    def test_ytd_uses_cutoff_and_common_station_days(self):
        cutoff = pd.Timestamp("2026-01-01")
        mean, low, high = "Mean Temperature (C)", "Minimum Temperature (C)", "Maximum Temperature (C)"
        rows = [
            (pd.Timestamp(year, 1, 1), year, 27214, -21 if year < 2026 else -22)
            for year in range(2000, 2027)
        ]
        rows += [(cutoff, 2026, 27793, 40), (pd.Timestamp("2026-01-02"), 2026, 27214, -42)]
        raw = pd.DataFrame(rows, columns=["Date", "Year", "Station ID", mean])
        raw[low], raw[high] = raw[mean] - 1, raw[mean] + 1
        daily = self.analysis["daily_station_average"](raw, [mean, low, high])
        summary = self.analysis["summarize_year_to_date"](raw, daily, cutoff)
        temperature = summary.loc[summary["Metric"].eq("Mean temperature")].iloc[0]
        cold = summary.loc[summary["Metric"].str.contains("below")].iloc[0]
        self.assertEqual(temperature["2026 observed"], 9)
        self.assertEqual(temperature["2026 matched"], -22)
        self.assertEqual(temperature["Matched station-days per year"], 1)
        self.assertEqual(cold["2026 observed"], 0)
        self.assertEqual(cold["2026 matched"], 1)

    def test_freeze_thaw_keeps_exact_zero_outside_the_strict_threshold(self):
        minimum = pd.Series([(0.3 - 0.4 + 0.1) / 3, -1, -1])
        maximum = pd.Series([1, (-0.6 + 1.3 - 0.7) / 3, 1])
        mask = self.analysis["freeze_thaw_mask"](minimum, maximum)
        self.assertEqual(mask.tolist(), [False, False, True])

    def test_annual_temperature_anomaly_uses_the_2000_annual_mean(self):
        daily = pd.DataFrame({
            "Date": pd.to_datetime(["2000-01-01", "2000-01-02", "2001-01-01", "2002-01-01"]),
            "Mean Temperature (C)": [1.0, 5.0, 5.0, 2.0],
        })
        plot = self.analysis["plot_annual_temp_anomaly"]
        save = Mock()
        with patch.dict(plot.__globals__, {"save": save}):
            plot(daily)
        figure, name = save.call_args.args
        try:
            self.assertEqual(name, "fig8_annual_temp_anomaly.png")
            self.assertEqual([bar.get_height() for bar in figure.axes[0].patches], [0, 2, -1])
        finally:
            self.analysis["plt"].close(figure)

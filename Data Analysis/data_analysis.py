"""
Edmonton Weather — Data Analysis
=================================
Generates heatmaps and long-term trend charts from the cleaned daily weather dataset.

Long-running stations used:
  EDMONTON BLATCHFORD        (27214)
  EDMONTON INTERNATIONAL CS  (27793)
  EDMONTON STONY PLAIN CS    (27492)
  EDMONTON STONY PLAIN       (1870)

Outputs:  Data Analysis/plots/
Run from: Weather Edmonton/  (parent of this folder)
"""

import argparse
import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from scipy import stats

# ── Constants ─────────────────────────────────────────────────────────────────

DATA_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "Clean Data", "edmonton_weather_clean.csv",
)
PLOTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plots")

FULL_PERIOD_STATION_IDS = {27214, 27793, 27492, 1870}
AIRPORT_SNOWFALL_STATION_ID = 50149
BASELINE_YEARS = range(2000, 2025)   # 2000–2024 inclusive

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Gray-and-gold palette
DARK_BG    = "#1E1E1E"
PANEL_BG   = "#2A2A2A"
GOLD       = "#C9A84C"
LIGHT_TEXT = "#E0E0E0"
DIM_TEXT   = "#888888"
COLD_BLUE  = "#4A90D9"
WARM_RED   = "#D94A4A"


# ── Data helpers ───────────────────────────────────────────────────────────────

def load_clean_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["Date"])
    df["Year"]  = df["Date"].dt.year
    df["Month"] = df["Date"].dt.month
    return df


def filter_full_period(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["Station ID"].isin(FULL_PERIOD_STATION_IDS)].copy()


def daily_station_average(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Average multiple stations into one representative daily value."""
    return df.groupby("Date")[columns].mean().reset_index()


def monthly_pivot(series: pd.Series, year_col: pd.Series,
                  month_col: pd.Series) -> pd.DataFrame:
    """Build a Year × Month pivot from a flat series plus year/month columns."""
    tmp = pd.DataFrame({"year": year_col, "month": month_col, "val": series})
    grouped = tmp.groupby(["year", "month"])["val"].mean().reset_index()
    pivot = grouped.pivot(index="year", columns="month", values="val")
    return pivot.reindex(columns=range(1, 13)).set_axis(MONTH_LABELS, axis=1)


def monthly_precipitation(daily: pd.DataFrame) -> pd.Series:
    """Return totals only for months with daily precipitation coverage."""
    months = daily.set_index("Date")["Total Precipitation (mm)"].resample("MS")
    totals = months.sum(min_count=1)
    return totals.where(months.count().eq(totals.index.days_in_month))


def freeze_thaw_mask(minimum: pd.Series | pd.DataFrame, maximum: pd.Series | pd.DataFrame):
    """Apply the strict zero boundary after removing noise from averaged readings."""
    return minimum.round(10).lt(0) & maximum.round(10).gt(0)


def completed_calendar_years(daily: pd.DataFrame) -> pd.DataFrame:
    last_date = daily["Date"].max()
    if not last_date.is_year_end:
        return daily[daily["Date"].dt.year.lt(last_date.year)]
    return daily


def year_to_date_series(raw: pd.DataFrame, daily: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    dates = pd.date_range(cutoff.replace(month=1, day=1), cutoff)
    airport = raw.loc[raw["Station ID"].eq(AIRPORT_SNOWFALL_STATION_ID)].set_index("Date")
    return pd.DataFrame({
        "Mean Temperature (C)": daily.set_index("Date")["Mean Temperature (C)"],
        "Total Snow (cm)": airport["Total Snow (cm)"],
    }, index=dates)


# ── Shared styling ─────────────────────────────────────────────────────────────

def style_dark(fig: plt.Figure, axes) -> None:
    fig.patch.set_facecolor(DARK_BG)
    ax_list = axes if hasattr(axes, "__iter__") else [axes]
    for ax in ax_list:
        ax.set_facecolor(PANEL_BG)
        ax.tick_params(colors=LIGHT_TEXT, which="both")
        ax.xaxis.label.set_color(LIGHT_TEXT)
        ax.yaxis.label.set_color(LIGHT_TEXT)
        ax.title.set_color(LIGHT_TEXT)
        for spine in ax.spines.values():
            spine.set_color(DIM_TEXT)


def style_colorbar(cbar, label: str) -> None:
    cbar.set_label(label, color=LIGHT_TEXT)
    cbar.ax.yaxis.set_tick_params(color=LIGHT_TEXT)
    plt.setp(cbar.ax.yaxis.get_ticklabels(), color=LIGHT_TEXT)


def save(fig: plt.Figure, filename: str) -> None:
    path = os.path.join(PLOTS_DIR, filename)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"  saved -> {os.path.relpath(path)}")


def mark_missing_cells(ax: plt.Axes, pivot: pd.DataFrame) -> None:
    rows, months = np.where(pivot.isna())
    ax.scatter(months, rows, color=LIGHT_TEXT, marker="x", s=18, linewidths=1)


# ── Figure 1: Year × Month — Mean Temperature heatmap ─────────────────────────

def plot_heatmap_mean_temp(daily: pd.DataFrame) -> None:
    daily["Year"]  = daily["Date"].dt.year
    daily["Month"] = daily["Date"].dt.month
    pivot = monthly_pivot(
        daily["Mean Temperature (C)"],
        daily["Year"], daily["Month"],
    )
    limit = max(5, np.ceil(pivot.abs().max().max() / 5) * 5)

    fig, ax = plt.subplots(figsize=(15, 9))
    im = ax.imshow(
        pivot.values, aspect="auto", cmap="RdBu_r",
        vmin=-limit, vmax=limit, interpolation="nearest",
    )
    mark_missing_cells(ax, pivot)

    ax.set_xticks(range(12))
    ax.set_xticklabels(MONTH_LABELS, fontsize=11)
    ax.set_yticks(range(len(pivot)))
    ax.set_yticklabels(pivot.index, fontsize=9)
    ax.set_xlabel("Month", fontsize=12, labelpad=8)
    ax.set_ylabel("Year",  fontsize=12, labelpad=8)
    ax.set_title(
        "Edmonton — Mean Temperature by Year & Month  (°C)\n"
        f"Through {daily['Date'].max().date()}  ·  × No observations",
        fontsize=14, pad=14,
    )

    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    style_colorbar(cbar, "Mean Temp (°C)")
    style_dark(fig, ax)
    fig.tight_layout()
    save(fig, "fig1_heatmap_mean_temp.png")


# ── Figure 2: Year × Month — Monthly Total Precipitation heatmap ──────────────

def plot_heatmap_precipitation(daily: pd.DataFrame) -> None:
    totals = monthly_precipitation(daily)
    pivot = monthly_pivot(totals, totals.index.year, totals.index.month)
    limit = max(10, np.ceil(pivot.max().max() / 10) * 10)

    fig, ax = plt.subplots(figsize=(15, 9))
    im = ax.imshow(
        pivot.values, aspect="auto", cmap="YlGnBu",
        vmin=0, vmax=limit, interpolation="nearest",
    )
    mark_missing_cells(ax, pivot)

    ax.set_xticks(range(12))
    ax.set_xticklabels(MONTH_LABELS, fontsize=11)
    ax.set_yticks(range(len(pivot)))
    ax.set_yticklabels(pivot.index, fontsize=9)
    ax.set_xlabel("Month", fontsize=12, labelpad=8)
    ax.set_ylabel("Year",  fontsize=12, labelpad=8)
    ax.set_title(
        "Edmonton — Monthly Total Precipitation by Year  (mm)\n"
        f"Through {daily['Date'].max().date()}  ·  × Incomplete month",
        fontsize=14, pad=14,
    )

    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    style_colorbar(cbar, "Total Precipitation (mm)")
    style_dark(fig, ax)
    fig.tight_layout()
    save(fig, "fig2_heatmap_precipitation.png")


# ── Figure 3: Year × Month — Snow on Ground heatmap ───────────────────────────

def plot_heatmap_snow_on_ground(daily: pd.DataFrame) -> None:
    daily = daily.copy()
    daily["Year"]  = daily["Date"].dt.year
    daily["Month"] = daily["Date"].dt.month
    pivot = monthly_pivot(
        daily["Snow on Ground (cm)"],
        daily["Year"], daily["Month"],
    )
    limit = max(5, np.ceil(pivot.max().max() / 5) * 5)

    fig, ax = plt.subplots(figsize=(15, 9))
    im = ax.imshow(
        pivot.values, aspect="auto", cmap="Blues",
        vmin=0, vmax=limit, interpolation="nearest",
    )
    mark_missing_cells(ax, pivot)

    ax.set_xticks(range(12))
    ax.set_xticklabels(MONTH_LABELS, fontsize=11)
    ax.set_yticks(range(len(pivot)))
    ax.set_yticklabels(pivot.index, fontsize=9)
    ax.set_xlabel("Month", fontsize=12, labelpad=8)
    ax.set_ylabel("Year",  fontsize=12, labelpad=8)
    ax.set_title(
        "Edmonton — Average Snow on Ground by Year & Month  (cm)\n"
        f"Through {daily['Date'].max().date()}  ·  × No observations",
        fontsize=14, pad=14,
    )

    cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    style_colorbar(cbar, "Avg Snow on Ground (cm)")
    style_dark(fig, ax)
    fig.tight_layout()
    save(fig, "fig3_heatmap_snow_on_ground.png")


# ── Figure 4: Annual mean temperature trend (OLS regression) ──────────────────

def plot_annual_temp_trend(daily: pd.DataFrame) -> None:
    daily = daily.copy()
    daily["Year"] = daily["Date"].dt.year

    annual = (
        daily.groupby("Year")["Mean Temperature (C)"]
        .mean()
        .reset_index()
        .rename(columns={"Mean Temperature (C)": "MeanTemp"})
    )

    # OLS on baseline years only; project across full range
    baseline = annual[annual["Year"].isin(BASELINE_YEARS)]
    slope, intercept, r, p, _ = stats.linregress(baseline["Year"], baseline["MeanTemp"])
    x_fit = np.array([annual["Year"].min(), annual["Year"].max()])
    y_fit = intercept + slope * x_fit

    fig, ax = plt.subplots(figsize=(13, 6))

    # Bars coloured by above/below grand mean
    grand_mean = baseline["MeanTemp"].mean()
    colors = [WARM_RED if t >= grand_mean else COLD_BLUE for t in annual["MeanTemp"]]
    ax.bar(annual["Year"], annual["MeanTemp"], color=colors, zorder=2)

    # Regression line
    ax.plot(x_fit, y_fit, color=GOLD, linewidth=2.2, zorder=3,
            label=f"Trend (2000–2024):  {slope:+.3f} °C/yr   r²={r**2:.3f}   p={p:.3f}")

    # Grand-mean reference
    ax.axhline(grand_mean, color=DIM_TEXT, linewidth=1, linestyle="--", zorder=1)

    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Annual Mean Temperature (°C)", fontsize=12)
    ax.set_title(
        "Edmonton — Annual Mean Temperature & Long-Term Trend\n"
        f"{annual['Year'].min()}–{annual['Year'].max()}  ·  Completed calendar years",
        fontsize=14, pad=14,
    )
    legend = ax.legend(fontsize=10)
    legend.get_frame().set_facecolor(PANEL_BG)
    for text in legend.get_texts():
        text.set_color(LIGHT_TEXT)

    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f°"))
    style_dark(fig, ax)
    fig.tight_layout()
    save(fig, "fig4_annual_temp_trend.png")


# ── Figure 5: Extreme cold days per year (mean < −20 °C) ──────────────────────

def plot_extreme_cold_days(daily: pd.DataFrame) -> None:
    daily = daily.copy()
    daily["Year"] = daily["Date"].dt.year

    cold = (
        daily[daily["Mean Temperature (C)"] < -20]
        .groupby("Year")["Date"]
        .nunique()
        .reindex(range(daily["Year"].min(), daily["Year"].max() + 1), fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(13, 6))
    ax.bar(cold.index, cold.values, color=COLD_BLUE, alpha=0.85, zorder=2)
    baseline_mean = cold[list(BASELINE_YEARS)].mean()
    ax.axhline(baseline_mean, color=GOLD, linewidth=1.8, linestyle="--",
               label=f"25-yr avg:  {baseline_mean:.1f} days")

    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Days with Mean Temp < −20 °C", fontsize=12)
    ax.set_title(
        "Edmonton — Extreme Cold Days per Year  (mean temp < −20 °C)\n"
        f"{cold.index.min()}–{cold.index.max()}  ·  Completed calendar years",
        fontsize=14, pad=14,
    )
    legend = ax.legend(fontsize=10)
    legend.get_frame().set_facecolor(PANEL_BG)
    for text in legend.get_texts():
        text.set_color(LIGHT_TEXT)

    style_dark(fig, ax)
    fig.tight_layout()
    save(fig, "fig5_extreme_cold_days.png")


# ── Figure 6: Extreme hot days per year (mean > 25 °C) ────────────────────────

def plot_extreme_hot_days(daily: pd.DataFrame) -> None:
    daily = daily.copy()
    daily["Year"] = daily["Date"].dt.year

    hot = (
        daily[daily["Mean Temperature (C)"] > 25]
        .groupby("Year")["Date"]
        .nunique()
        .reindex(range(daily["Year"].min(), daily["Year"].max() + 1), fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(13, 6))
    ax.bar(hot.index, hot.values, color=WARM_RED, zorder=2)
    baseline_mean = hot[list(BASELINE_YEARS)].mean()
    ax.axhline(baseline_mean, color=GOLD, linewidth=1.8, linestyle="--",
               label=f"25-yr avg:  {baseline_mean:.1f} days")

    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Days with Mean Temp > 25 °C", fontsize=12)
    ax.set_title(
        "Edmonton — Extreme Hot Days per Year  (mean temp > 25 °C)\n"
        f"{hot.index.min()}–{hot.index.max()}  ·  Completed calendar years",
        fontsize=14, pad=14,
    )
    legend = ax.legend(fontsize=10)
    legend.get_frame().set_facecolor(PANEL_BG)
    for text in legend.get_texts():
        text.set_color(LIGHT_TEXT)

    style_dark(fig, ax)
    fig.tight_layout()
    save(fig, "fig6_extreme_hot_days.png")


# ── Figure 7: Freeze-thaw cycles per year ─────────────────────────────────────

def plot_freeze_thaw_cycles(daily: pd.DataFrame) -> None:
    """Count days where min < 0 °C AND max > 0 °C in the same day."""
    daily = daily.copy()
    daily["Year"] = daily["Date"].dt.year

    mask = freeze_thaw_mask(daily["Minimum Temperature (C)"], daily["Maximum Temperature (C)"])
    freeze_thaw = (
        daily[mask]
        .groupby("Year")["Date"]
        .nunique()
        .reindex(range(daily["Year"].min(), daily["Year"].max() + 1), fill_value=0)
    )

    baseline_mean = freeze_thaw[list(BASELINE_YEARS)].mean()

    fig, ax = plt.subplots(figsize=(13, 6))
    ax.bar(freeze_thaw.index, freeze_thaw.values, color=GOLD, alpha=0.8, zorder=2)
    ax.axhline(baseline_mean, color=LIGHT_TEXT, linewidth=1.8, linestyle="--",
               label=f"25-yr avg:  {baseline_mean:.1f} days")

    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Freeze-Thaw Days", fontsize=12)
    ax.set_title(
        "Edmonton — Freeze-Thaw Cycles per Year\n"
        f"Days where min < 0 °C and max > 0 °C  ·  {freeze_thaw.index.min()}–{freeze_thaw.index.max()}",
        fontsize=14, pad=14,
    )
    legend = ax.legend(fontsize=10)
    legend.get_frame().set_facecolor(PANEL_BG)
    for text in legend.get_texts():
        text.set_color(LIGHT_TEXT)

    style_dark(fig, ax)
    fig.tight_layout()
    save(fig, "fig7_freeze_thaw_cycles.png")


# ── Figure 8: Annual temperature anomaly relative to 2000 ───────────────────────

def plot_annual_temp_anomaly(daily: pd.DataFrame) -> None:
    daily = daily.copy()
    daily["Year"] = daily["Date"].dt.year

    annual = daily.groupby("Year")["Mean Temperature (C)"].mean()
    reference_year = 2000
    baseline_mean = annual.loc[reference_year]
    anomaly = annual - baseline_mean

    colors = [WARM_RED if a >= 0 else COLD_BLUE for a in anomaly]

    fig, ax = plt.subplots(figsize=(13, 6))
    ax.bar(anomaly.index, anomaly.values, color=colors, zorder=2)
    ax.axhline(0, color=LIGHT_TEXT, linewidth=1.2, zorder=3)

    # Label the two most extreme years
    ax.margins(y=0.12)
    for year in [anomaly.idxmax(), anomaly.idxmin()]:
        val = anomaly[year]
        ax.annotate(
            f"{year}\n{val:+.2f}°",
            xy=(year, val),
            xytext=(0, 5 if val >= 0 else -5), textcoords="offset points",
            ha="center", va="bottom" if val >= 0 else "top", fontsize=9, color=LIGHT_TEXT,
        )

    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel(f"Difference from {reference_year} (°C)", fontsize=12)
    ax.set_title(
        f"Edmonton — Annual Temperature Anomaly Relative to {reference_year}\n"
        f"{annual.index.min()}–{annual.index.max()}  ·  {reference_year} annual mean {baseline_mean:.2f} °C",
        fontsize=14, pad=14,
    )
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%+.1f°"))
    style_dark(fig, ax)
    fig.tight_layout()
    save(fig, "fig8_annual_temp_anomaly.png")


# ── Figure 9: Latest reporting year ───────────────────────────────────────────

def plot_year_to_date(raw: pd.DataFrame, daily: pd.DataFrame, summary: pd.DataFrame) -> None:
    matched = summary.loc[summary["Metric"].eq("Mean Temperature (C)")].copy()
    matched["Through"] = pd.to_datetime(matched["Through"], format="%Y-%m-%d")
    matched = matched.sort_values("Through")
    cutoff = matched["Through"].max()
    weather = year_to_date_series(raw, daily, cutoff)

    fig = plt.figure(figsize=(12, 9), layout="constrained")
    grid = fig.add_gridspec(3, 1)
    temp = fig.add_subplot(grid[0])
    snow = fig.add_subplot(grid[1], sharex=temp)
    change = fig.add_subplot(grid[2])
    fig.suptitle(f"Edmonton-area weather through {cutoff:%B} {cutoff.day}, {cutoff.year}",
                 fontsize=18, color=LIGHT_TEXT)

    temp.plot(weather.index, weather["Mean Temperature (C)"], color=GOLD, linewidth=1.2)
    temp.axhline(0, color=DIM_TEXT, linewidth=0.8)
    temp.set(title="Daily mean temperature across reporting stations", ylabel="°C")
    temp.tick_params(labelbottom=False)

    snowfall = weather["Total Snow (cm)"]
    recorded = snowfall.dropna()
    snow.bar(recorded.index, recorded, color=COLD_BLUE, width=0.8)
    missing = snowfall.index[snowfall.isna()]
    if len(missing):
        snow.scatter(missing, np.full(len(missing), 0.04), transform=snow.get_xaxis_transform(),
                     color=LIGHT_TEXT, marker="x", s=18, label="Missing reading")
        snow.legend(facecolor=PANEL_BG, labelcolor=LIGHT_TEXT, loc="upper right")
    snow.set(title="Daily new snowfall at Edmonton Intl A", ylabel="cm")
    snow.xaxis.set_major_locator(mdates.MonthLocator())
    snow.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    snow.set_xlim(weather.index[0] - pd.Timedelta(days=2), cutoff + pd.Timedelta(days=2))

    labels = [
        f"{end:%b}" if end.is_month_end else f"{end:%b} 1–{end.day}"
        for end in matched["Through"]
    ]
    delta = matched["Delta"]
    change.bar(labels, delta, color=np.where(delta.ge(0), WARM_RED, COLD_BLUE))
    change.axhline(0, color=LIGHT_TEXT, linewidth=0.8)
    change.set(title="Monthly mean temperature vs. matched 2000–2024 days", ylabel="Difference (°C)")
    change.yaxis.set_major_formatter(mticker.FuncFormatter(lambda value, _: f"{value:+g}" if value else "0"))
    style_dark(fig, [temp, snow, change])
    fig.supxlabel("Source: Environment and Climate Change Canada daily station observations",
                  fontsize=10, color=LIGHT_TEXT)
    save(fig, "fig9_weather_year_to_date.png")


# ── README current-year comparisons ───────────────────────────────────────────

def readme_matched_daily(raw: pd.DataFrame, metric: str, cutoff: pd.Timestamp) -> pd.DataFrame:
    """Average a reading and its baseline over the same reporting stations each day."""
    dates = pd.date_range(cutoff.replace(month=1, day=1), cutoff)
    rows = filter_full_period(raw)[["Date", "Station ID", metric]].dropna(subset=[metric])
    rows["Calendar day"] = rows["Date"].dt.strftime("%m-%d")
    match = ["Station ID", "Calendar day"]
    baseline = rows.loc[rows["Date"].dt.year.isin(BASELINE_YEARS)].groupby(match)[metric].mean()
    current = rows.loc[rows["Date"].isin(dates)].rename(columns={metric: "Observed"})
    matched = current.join(baseline.rename("Baseline"), on=match, how="inner")
    return matched.groupby("Date")[["Observed", "Baseline"]].mean().reindex(dates)


def readme_airport_monthly_snow(raw: pd.DataFrame, cutoff: pd.Timestamp) -> pd.Series:
    """Sum the airport's new snow where every date in the displayed window was reported."""
    dates = pd.date_range(cutoff.replace(month=1, day=1), cutoff)
    airport = raw.loc[raw["Station ID"].eq(AIRPORT_SNOWFALL_STATION_ID)].set_index("Date")
    readings = airport["Total Snow (cm)"].reindex(dates).resample("MS")
    return readings.sum(min_count=1).where(readings.count().eq(readings.size()))


def plot_readme_current(
    raw: pd.DataFrame,
    summary: pd.DataFrame,
    by_station: pd.DataFrame,
    cutoff: pd.Timestamp,
) -> None:
    cutoff = pd.Timestamp(cutoff)
    year = cutoff.year
    year_column = f"{year} mean"
    baseline_column = "Baseline mean (2000-2024)"
    months = pd.date_range(cutoff.replace(month=1, day=1), cutoff, freq="MS")
    positions = np.arange(len(months))
    labels = list(months.strftime("%b"))
    if not cutoff.is_month_end:
        labels[-1] += f" 1–{cutoff.day}"
    window = f"Jan 1 to {cutoff:%b} {cutoff.day}, {year}"

    def monthly(metric):
        table = summary.loc[summary["Metric"].eq(metric)].set_index("Month")
        return table.reindex(months.strftime("%Y-%m"))

    def daily_lines(ax, readings, title, units):
        ax.plot(readings.index, readings["Baseline"], color=COLD_BLUE,
                linestyle="--", linewidth=1.4, label="2000–2024")
        ax.plot(readings.index, readings["Observed"], color=GOLD,
                linewidth=1.25, label=str(year))
        ax.set(title=title, ylabel=units,
               xlim=(readings.index[0] - pd.Timedelta(days=1), readings.index[-1] + pd.Timedelta(days=1)))
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        ax.legend(loc="upper left", frameon=False, labelcolor=LIGHT_TEXT, ncol=2)

    def monthly_lines(ax, readings, title, units, mark_missing=False):
        ax.plot(positions, readings[baseline_column], color=COLD_BLUE,
                linestyle="--", marker="s", markersize=4, label="2000–2024")
        ax.plot(positions, readings[year_column], color=GOLD,
                marker="o", markersize=4, label=str(year))
        if mark_missing:
            missing = positions[readings[year_column].isna()]
            if len(missing):
                ax.scatter(missing, np.full(len(missing), 0.08), transform=ax.get_xaxis_transform(),
                           color=LIGHT_TEXT, marker="x", s=20, label="Unavailable")
        ax.set(title=title, ylabel=units, xlim=(-0.5, len(months) - 0.5))
        ax.set_xticks(positions, labels)
        ax.set_ylim(bottom=0)
        ax.legend(loc="upper left", frameon=False, labelcolor=LIGHT_TEXT, ncol=3)

    # Use the same station-day keys for the 2026 line and its historical reference.
    temperature = readme_matched_daily(raw, "Mean Temperature (C)", cutoff)
    fig, axes = plt.subplots(3, 1, figsize=(11, 9), layout="constrained")
    fig.suptitle(f"Edmonton temperature and precipitation · {window}", fontsize=18, color=LIGHT_TEXT)
    daily_lines(axes[0], temperature, "Daily mean temperature, matched by station and date", "°C")

    for offset, metric, concise, color in [
        (-0.25, "Maximum Temperature (C)", "Daily maximum", WARM_RED),
        (0, "Mean Temperature (C)", "Daily mean", GOLD),
        (0.25, "Minimum Temperature (C)", "Daily minimum", COLD_BLUE),
    ]:
        axes[1].bar(positions + offset, monthly(metric)["Delta"], width=0.23,
                    color=color, label=concise)
    axes[1].axhline(0, color=LIGHT_TEXT, linewidth=0.8, alpha=0.7)
    axes[1].set(title="Monthly temperature departures from 2000–2024", ylabel="Difference (°C)")
    axes[1].set_xticks(positions, labels)
    axes[1].legend(loc="upper left", frameon=False, labelcolor=LIGHT_TEXT, ncol=3)
    monthly_lines(axes[2], monthly("Total Precipitation (mm)"),
                  "Mean daily precipitation by month, matched by station and date", "mm/day")
    style_dark(fig, axes)
    save(fig, f"fig10_{year}_matched_weather.png")

    airport_snow = readme_airport_monthly_snow(raw, cutoff)
    depth = readme_matched_daily(raw, "Snow on Ground (cm)", cutoff)
    fig, axes = plt.subplots(3, 1, figsize=(11, 9), layout="constrained")
    fig.suptitle(f"New snowfall and snow depth · {window}", fontsize=18, color=LIGHT_TEXT)
    axes[0].bar(positions, airport_snow, color=COLD_BLUE, width=0.65)
    zero_positions = positions[airport_snow.eq(0)]
    if len(zero_positions):
        axes[0].scatter(zero_positions, np.full(len(zero_positions), 0.025),
                        transform=axes[0].get_xaxis_transform(), marker="_", color=LIGHT_TEXT,
                        label="Recorded 0 cm")
    unknown_positions = positions[airport_snow.isna()]
    if len(unknown_positions):
        axes[0].scatter(unknown_positions, np.full(len(unknown_positions), 0.025),
                        transform=axes[0].get_xaxis_transform(), marker="x", color=LIGHT_TEXT,
                        label="Incomplete window")
    if len(zero_positions) or len(unknown_positions):
        axes[0].legend(loc="upper right", frameon=False, labelcolor=LIGHT_TEXT)
    axes[0].set(title="Edmonton Intl A new snowfall by month", ylabel="cm")
    axes[0].set_xticks(positions, labels)
    axes[0].set_ylim(bottom=0)

    snow_stations = by_station.loc[
        by_station["Metric"].eq("Total Snow (cm)") & by_station["Matched days"].gt(0), "Station ID"
    ].unique().tolist()
    snow_label = "Stony Plain UA" if snow_stations == [1870] else "Long-running stations"
    monthly_lines(axes[1], monthly("Total Snow (cm)"),
                  f"{snow_label} matched daily snowfall by month", "cm/day", mark_missing=True)
    daily_lines(axes[2], depth, "Daily snow depth, matched by station and date", "cm")
    style_dark(fig, axes)
    save(fig, f"fig11_{year}_snowfall_and_depth.png")

    stations = {
        27214: "Blatchford", 27793: "International CS",
        1870: "Stony Plain UA", 27492: "Stony Plain CS",
    }
    fig, axes = plt.subplots(2, 1, figsize=(11, 5.7), layout="constrained")
    fig.suptitle(f"Station departures from 2000–2024 · {window}", fontsize=18, color=LIGHT_TEXT)
    for ax, metric, title, unit in [
        (axes[0], "Mean Temperature (C)", "Monthly mean temperature", "°C"),
        (axes[1], "Snow on Ground (cm)", "Average snow depth by month", "cm"),
    ]:
        table = by_station.loc[by_station["Metric"].eq(metric)]
        matrix = table.pivot(index="Station ID", columns="Month", values="Delta").reindex(
            index=stations, columns=months.strftime("%Y-%m")
        )
        matched_days = table.groupby("Station ID")["Matched days"].sum()
        values = matrix.to_numpy()
        limit = max(1, matrix.abs().max().max())
        scale = ax.imshow(values, aspect="auto", cmap="RdBu_r", vmin=-limit, vmax=limit)
        marks = np.argwhere(np.isfinite(values))
        for row, col in marks:
            value = values[row, col]
            label = f"{value:+.1f}" if abs(value) >= 0.05 else "0.0"
            rgb = np.array(scale.cmap(scale.norm(value))[:3])
            linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
            luminance = linear @ [0.2126, 0.7152, 0.0722]
            ax.text(col, row, label, ha="center", va="center", fontsize=9,
                    color="white" if luminance < 0.179 else "#000000")
        mark_missing_cells(ax, matrix)
        ax.set(title=title)
        ax.set_xticks(positions, labels)
        ax.set_yticks(range(len(stations)), [
            f"{name} ({matched_days.get(station, 0)} days)" for station, name in stations.items()
        ])
        style_colorbar(fig.colorbar(scale, ax=ax, fraction=0.025, pad=0.015), unit)
    style_dark(fig, axes)
    fig.supxlabel("Station labels give matched days through the cutoff. × means unavailable.",
                  fontsize=10, color=LIGHT_TEXT)
    save(fig, f"fig12_{year}_station_comparison.png")


# ── README climate reference and matched year-to-date totals ──────────────────

def summarize_year_to_date(raw: pd.DataFrame, daily: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    """Compare the same station/calendar-day observations across all comparison years."""
    years = [*BASELINE_YEARS, cutoff.year - 1, cutoff.year]
    keys = ["Station ID", "Calendar day"]
    mean = "Mean Temperature (C)"
    low = "Minimum Temperature (C)"
    high = "Maximum Temperature (C)"
    dates = filter_full_period(raw).assign(**{"Calendar day": lambda frame: frame["Date"].dt.strftime("%m-%d")})
    window = dates.loc[dates["Year"].isin(years) & dates["Calendar day"].le(cutoff.strftime("%m-%d"))]
    wide = window.pivot(index=keys, columns="Year", values=[mean, low, high])
    shared_mean = wide[mean].reindex(columns=years).dropna()
    shared_range = wide.reindex(columns=pd.MultiIndex.from_product([[low, high], years])).dropna()
    # Preserve strict thresholds at zero and whole degrees after averaging tenths of a degree.
    matched_mean = shared_mean.groupby(level="Calendar day").mean().round(10)
    matched_range = shared_range.groupby(level="Calendar day").mean()
    matched_freeze = freeze_thaw_mask(matched_range[low], matched_range[high])

    start = cutoff.replace(month=1, day=1)
    observed = daily.loc[daily["Date"].between(start, cutoff)]
    observed_mean = observed[mean].dropna().round(10)
    observed_range = observed.dropna(subset=[low, high])
    observed_freeze = freeze_thaw_mask(observed_range[low], observed_range[high])
    metrics = [
        ("Mean temperature", "°C", observed_mean.mean(), len(observed_mean),
         matched_mean.mean(), shared_mean),
        ("Days with mean temperature below −20 °C", "days", observed_mean.lt(-20).sum(),
         len(observed_mean), matched_mean.lt(-20).sum(), shared_mean),
        ("Days with mean temperature above 25 °C", "days", observed_mean.gt(25).sum(),
         len(observed_mean), matched_mean.gt(25).sum(), shared_mean),
        ("Freeze-thaw days (minimum < 0 °C and maximum > 0 °C)", "days",
         observed_freeze.sum(), len(observed_range), matched_freeze.sum(), shared_range),
    ]

    records = []
    for metric, units, observed_value, observed_days, paired_values, shared in metrics:
        matched_days = shared.index.get_level_values("Calendar day").nunique()
        records.append({
            "Metric": metric,
            "Unit": units,
            "Through": cutoff.date().isoformat(),
            "Days in window": (cutoff - start).days + 1,
            f"{cutoff.year} observed": observed_value if observed_days else np.nan,
            f"{cutoff.year} reporting days": observed_days,
            f"{cutoff.year} matched": paired_values.loc[cutoff.year] if matched_days else np.nan,
            f"{cutoff.year-1} matched": paired_values.loc[cutoff.year-1] if matched_days else np.nan,
            "2000–2024 matched mean": paired_values.loc[list(BASELINE_YEARS)].mean() if matched_days else np.nan,
            "Matched days per year": matched_days,
            "Matched station-days per year": len(shared),
            "Contributing stations": shared.index.get_level_values("Station ID").nunique(),
        })
    return pd.DataFrame.from_records(records)


def plot_readme_baseline(raw: pd.DataFrame, daily: pd.DataFrame, cutoff: pd.Timestamp) -> None:
    temperatures = ["Minimum Temperature (C)", "Mean Temperature (C)", "Maximum Temperature (C)"]
    months = np.arange(1, 13)
    baseline = daily.loc[daily["Date"].dt.year.isin(BASELINE_YEARS)].groupby(daily["Date"].dt.month)
    normals = baseline[temperatures].mean().reindex(months)
    distribution = [baseline.get_group(month)[temperatures[1]].dropna() for month in months]

    fig, axes = plt.subplots(2, 1, figsize=(10, 6.8), sharex=True, layout="constrained")
    fig.suptitle("Edmonton-area temperature reference, 2000–2024", fontsize=16, color=LIGHT_TEXT)
    for metric, label, color, line in zip(
        temperatures, ["Daily minimum", "Daily mean", "Daily maximum"],
        [COLD_BLUE, GOLD, WARM_RED], ["--", "-", ":"],
    ):
        axes[0].plot(months, normals[metric], label=label, color=color, linewidth=2.5, linestyle=line)
    axes[0].legend(loc="upper left", facecolor=PANEL_BG, labelcolor=LIGHT_TEXT)
    axes[0].set(title="Monthly averages of daily station means", ylabel="Temperature (°C)")

    violins = axes[1].violinplot(distribution, positions=months, showmedians=True, showextrema=False)
    for body in violins["bodies"]:
        body.set_facecolor(COLD_BLUE)
        body.set_alpha(0.85)
    violins["cmedians"].set_color(LIGHT_TEXT)
    axes[1].set(title="Distribution of daily area mean temperatures", ylabel="Temperature (°C)")
    for ax in axes:
        ax.axhline(0, linewidth=0.8, color=DIM_TEXT)
        ax.set_xticks(months, MONTH_LABELS)
        ax.set_xlim(0.5, 12.5)
    style_dark(fig, axes)
    fig.supxlabel("Four long-running stations, averaged by date · ECCC daily observations",
                  fontsize=10, color=LIGHT_TEXT)
    save(fig, "fig13_baseline_temperature.png")

    name_and_style = {
        27214: ("Blatchford", COLD_BLUE, "o"),
        27793: ("International CS", WARM_RED, "s"),
        27492: ("Stony Plain CS", LIGHT_TEXT, "^"),
        1870: ("Stony Plain UA", GOLD, "D"),
    }
    history = filter_full_period(raw)
    history = history.loc[history["Year"].isin(BASELINE_YEARS)]
    snowfall = history.groupby(["Station ID", "Month"])["Total Snow (cm)"].mean()
    depth = baseline["Snow on Ground (cm)"].mean().reindex(months)

    fig, axes = plt.subplots(2, 1, figsize=(10, 6.8), sharex=True, layout="constrained")
    fig.suptitle("Edmonton-area snow reference, 2000–2024", fontsize=16, color=LIGHT_TEXT)
    for station, (name, color, marker) in name_and_style.items():
        station_rates = snowfall.xs(station).reindex(months)
        axes[0].plot(months, station_rates, label=name, color=color, marker=marker)
    axes[0].legend(loc="upper center", facecolor=PANEL_BG, labelcolor=LIGHT_TEXT, ncols=2)
    axes[0].set(title="New snowfall per reporting day, by station", ylabel="Snowfall (cm/day)", ylim=(0, None))
    axes[1].plot(months, depth, color=GOLD, marker="o")
    axes[1].set(title="Average daily snow on the ground across reporting stations",
                ylabel="Snow depth (cm)", ylim=(0, None))
    for ax in axes:
        ax.set_xticks(months, MONTH_LABELS)
        ax.set_xlim(0.5, 12.5)
    style_dark(fig, axes)
    fig.supxlabel("Snowfall reporting periods vary by station · ECCC daily observations",
                  fontsize=10, color=LIGHT_TEXT)
    save(fig, "fig14_baseline_snow.png")

    summary = summarize_year_to_date(raw, daily, cutoff)
    summary.to_csv(os.path.join(PLOTS_DIR, f"{cutoff.year}_year_to_date_summary.csv"),
                   index=False, float_format="%.2f", lineterminator="\n")


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    global PLOTS_DIR
    parser = argparse.ArgumentParser(description="Build the Edmonton weather plots")
    parser.add_argument("--output-dir", default=PLOTS_DIR)
    PLOTS_DIR = parser.parse_args().output_dir
    os.makedirs(PLOTS_DIR, exist_ok=True)

    print("Loading data …")
    raw   = load_clean_data(DATA_PATH)
    full  = filter_full_period(raw)

    # Build one representative daily series (average across the 4 stations)
    daily = daily_station_average(
        full,
        ["Mean Temperature (C)", "Maximum Temperature (C)",
         "Minimum Temperature (C)", "Total Precipitation (mm)",
         "Snow on Ground (cm)"],
    )

    print("Generating figures …")
    plot_heatmap_mean_temp(daily)
    plot_heatmap_precipitation(daily)
    plot_heatmap_snow_on_ground(daily)
    completed = completed_calendar_years(daily)
    plot_annual_temp_trend(completed)
    plot_extreme_cold_days(completed)
    plot_extreme_hot_days(completed)
    plot_freeze_thaw_cycles(completed)
    plot_annual_temp_anomaly(completed)

    year = raw["Year"].max()
    comparison_dir = os.path.join(os.path.dirname(DATA_PATH), "..", "Exploratory Data Analysis")
    summary_path = os.path.join(comparison_dir, f"{year}_vs_baseline_summary.csv")
    if os.path.isfile(summary_path):
        summary = pd.read_csv(summary_path)
        # Earlier snapshots used a different summary format.
        if {"Through", "Metric", "Delta"}.issubset(summary.columns):
            cutoff = pd.to_datetime(summary["Through"], format="%Y-%m-%d").max()
            plot_year_to_date(raw, daily, summary)
            by_station_path = os.path.join(comparison_dir, f"{year}_vs_baseline_by_station.csv")
            if os.path.isfile(by_station_path):
                plot_readme_current(raw, summary, pd.read_csv(by_station_path), cutoff)
            plot_readme_baseline(raw, daily, cutoff)

    print("\nDone. All figures written to:", PLOTS_DIR)


if __name__ == "__main__":
    main()

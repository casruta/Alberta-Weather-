"""Reproduce the review of unusual readings in the checked-in 2026 ECCC snapshot."""

import argparse
from datetime import date
from pathlib import Path
import sys

import pandas as pd

from refresh_weather import (
    ACCUMULATIONS, BASELINE_STATIONS, CLEAN, FIELDS, KEY, ROOT,
    STATIONS, read_source_archive, station_observations,
)


MIN_REFERENCE_DAYS = 100
TEMPERATURES = ("Minimum Temperature (C)", "Mean Temperature (C)", "Maximum Temperature (C)")
PRECIPITATION = "Total Precipitation (mm)"


def verified_observations():
    manifest, exports = read_source_archive(ROOT / CLEAN.with_name("2026_eccc_sources.zip"))
    through = date.fromisoformat(manifest["through"])
    clean = pd.read_csv(ROOT / CLEAN, dtype={"Station ID": str}, parse_dates=["Date"])
    previous = clean.loc[clean["Date"].dt.year.between(2000, 2024)].copy()
    current = clean.loc[clean["Date"].dt.year.eq(through.year)].copy()

    observations, source_rows = [], []
    for station, contents in exports.items():
        observations_at_station, rows = station_observations(contents, station, through)
        observations.append(observations_at_station)
        source_rows.append(rows.assign(**{
            "Station ID": station, "Date": pd.to_datetime(rows["Date/Time"]),
        }))
    raw = pd.concat(source_rows).set_index(KEY).sort_index()
    archived = pd.concat(observations)
    archived["Date"] = pd.to_datetime(archived["Date"], format="%Y/%m/%d")
    pd.testing.assert_frame_equal(
        current.set_index(KEY)[list(FIELDS)].sort_index(),
        archived.set_index(KEY)[list(FIELDS)].sort_index().apply(pd.to_numeric),
        check_dtype=False,
        check_exact=True,
    )

    for rows in (previous, current):
        minimum, mean, maximum = (rows[metric] for metric in TEMPERATURES)
        bad_temperatures = (minimum.gt(maximum) | minimum.gt(mean) | mean.gt(maximum))
        bad_amounts = rows[[*ACCUMULATIONS, "Snow on Ground (cm)"]].lt(0).any(axis=1)
        if (bad_temperatures | bad_amounts).any():
            locations = rows.loc[bad_temperatures | bad_amounts, KEY]
            raise ValueError(f"Inconsistent readings:\n{locations.to_string(index=False)}")

    return previous.assign(Month=previous["Date"].dt.month), current.assign(
        Month=current["Date"].dt.month,
    ), raw


def review_daily(baseline, current, raw):
    station_month = ["Station ID", "Month"]
    reviews = []
    for metric, (source_value, source_flag) in FIELDS.items():
        two_tails = metric in TEMPERATURES
        historical = baseline[metric].notna() if two_tails else baseline[metric].gt(0)
        observed = current[metric].notna() if two_tails else current[metric].gt(0)
        reference = baseline.loc[historical].groupby(station_month)[metric]
        limits = pd.DataFrame({
            "sample": reference.count(), "upper": reference.quantile(0.99),
        })
        limits["lower"] = reference.quantile(0.01) if two_tails else float("nan")
        candidates = current.loc[observed, [*KEY, "Month", metric]].join(limits, on=station_month)
        candidates["sample"] = candidates["sample"].fillna(0).astype(int)
        enough = candidates["sample"].ge(MIN_REFERENCE_DAYS)
        unusual = candidates.loc[enough & (
            candidates[metric].gt(candidates["upper"]) | candidates[metric].lt(candidates["lower"])
        )].assign(rule="Outside reference percentiles")
        sparse = (
            candidates.loc[~enough].sort_values([metric, "Date"], ascending=[False, True])
            .drop_duplicates(station_month)
            .assign(rule="Sparse reference monthly maximum", lower=float("nan"), upper=float("nan"))
        )

        flags = raw[source_flag]
        if pd.to_numeric(raw.loc[flags.eq("T"), source_value]).ne(0).any():
            raise ValueError(f"Nonzero trace requires source review for {metric}")
        if not pd.to_numeric(raw.loc[flags.eq("L"), source_value]).isin([0, 0.1]).all():
            raise ValueError(f"Uncertain precipitation flag has unexpected value for {metric}")
        flagged = raw.loc[~flags.isin(["", "M", "T"])].reset_index()[KEY]
        flagged = flagged.merge(current[[*KEY, "Month", metric]], on=KEY, how="left").join(
            limits, on=station_month,
        ).assign(rule="ECCC source flag", lower=float("nan"), upper=float("nan"))
        flagged["sample"] = flagged["sample"].fillna(0).astype(int)

        for _, row in pd.concat([unusual, sparse, flagged]).sort_values(KEY).iterrows():
            station, day = row[KEY]
            official = raw.loc[(station, day)]
            same_day = raw.xs(day, level="Date")
            peers = pd.to_numeric(same_day.loc[same_day.index != station, source_value]).dropna()
            previous_day, next_day = (
                raw[source_value].get((station, day + pd.Timedelta(days=offset)), "")
                for offset in (-1, 1)
            )
            flag = official[source_flag]
            if flag not in ("", "T", "L"):
                raise ValueError(f"Unreviewed ECCC flag {flag!r} for {station} on {day.date()} ({metric})")
            reviews.append({
                "Period end": day.date().isoformat(),
                "Station ID": station,
                "Station": STATIONS[station][0],
                "Metric": metric,
                "Value": row[metric],
                "Review rule": row["rule"],
                "Reference sample": row["sample"],
                "Lower limit": row["lower"],
                "Upper limit": row["upper"],
                "ECCC export value": official[source_value],
                "ECCC observation flag": flag,
                "ECCC day quality": official["Data Quality"],
                "Previous-day value": previous_day,
                "Next-day value": next_day,
                "Other stations reporting": len(peers),
                "Other stations minimum": peers.min(),
                "Other stations maximum": peers.max(),
                "Coverage": "",
                "Disposition": "Retain with uncertain-occurrence flag" if flag == "L" else "Retain archived reading",
            })
    return reviews


def review_monthly_precipitation(baseline, current):
    def complete_months(rows):
        regional = rows.loc[rows["Station ID"].isin(BASELINE_STATIONS)]
        daily = regional.groupby("Date")[PRECIPITATION].mean().resample("MS")
        totals = daily.sum(min_count=1)
        complete = totals.loc[daily.count().eq(totals.index.days_in_month)]
        return complete, regional

    history, _ = complete_months(baseline)
    monthly, regional = complete_months(current)
    by_month = history.groupby(history.index.month)
    limits = by_month.max()
    counts = by_month.count()
    reviews = []
    for month, value in monthly.items():
        if month.month not in limits or value <= limits.loc[month.month]:
            continue
        end = month + pd.offsets.MonthEnd(0)
        counts_by_station = regional.loc[regional["Date"].between(month, end)].groupby(
            "Station ID",
        )[PRECIPITATION].count().reindex(sorted(BASELINE_STATIONS), fill_value=0)
        coverage = "; ".join(f"{station} {count}/{end.day}" for station, count in counts_by_station.items())
        reviews.append({
            "Period end": end.date().isoformat(),
            "Station ID": "",
            "Station": "Four long-running stations",
            "Metric": "Monthly total precipitation (mm)",
            "Value": value,
            "Review rule": "Above maximum complete baseline month",
            "Reference sample": counts.loc[month.month],
            "Upper limit": limits.loc[month.month],
            "Coverage": f"{end.day}/{end.day} regional days; {coverage}",
            "Disposition": "Retain sum of archived daily regional means",
        })
    return reviews


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write the audit CSV to this path")
    args = parser.parse_args()
    baseline, current, raw = verified_observations()
    audits = review_daily(baseline, current, raw) + review_monthly_precipitation(baseline, current)
    pd.DataFrame(audits).to_csv(args.output or sys.stdout, index=False, float_format="%.3f", lineterminator="\n")


if __name__ == "__main__":
    main()

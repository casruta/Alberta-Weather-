"""Refresh the Edmonton station CSV and the current-year comparison tables."""

import argparse
from calendar import monthrange
from datetime import date, datetime, timedelta
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from zoneinfo import ZoneInfo

import pandas as pd


ROOT = Path(__file__).resolve().parent
CLEAN = Path("Clean Data/edmonton_weather_clean.csv")
EDA = Path("Exploratory Data Analysis")
ECCC = "https://climate.weather.gc.ca/climate_data/bulk_data_e.html"
STATIONS = {
    "27214": ("EDMONTON BLATCHFORD", "3012209"),
    "27793": ("EDMONTON INTERNATIONAL CS", "3012206"),
    "50149": ("EDMONTON INTL A", "3012216"),
    "1870": ("EDMONTON STONY PLAIN UA", "301222F"),
    "27492": ("EDMONTON STONY PLAIN CS", "301A001"),
    "51758": ("EDMONTON VILLENEUVE A", "3012229"),
}
BASELINE_STATIONS = ("27214", "27793", "1870", "27492")
FIELDS = {
    "Maximum Temperature (C)": ("Max Temp (°C)", "Max Temp Flag"),
    "Minimum Temperature (C)": ("Min Temp (°C)", "Min Temp Flag"),
    "Mean Temperature (C)": ("Mean Temp (°C)", "Mean Temp Flag"),
    "Total Rain (mm)": ("Total Rain (mm)", "Total Rain Flag"),
    "Total Snow (cm)": ("Total Snow (cm)", "Total Snow Flag"),
    "Total Precipitation (mm)": ("Total Precip (mm)", "Total Precip Flag"),
    "Snow on Ground (cm)": ("Snow on Grnd (cm)", "Snow on Grnd Flag"),
}
SNOWFALL = "Total Snow (cm)"
ACCUMULATIONS = ("Total Rain (mm)", SNOWFALL, "Total Precipitation (mm)")
KEY = ["Station ID", "Date"]
COLUMNS = ["Station ID", "Station Name", "Date", *FIELDS]


def export_url(station, year):
    query = urlencode({
        "format": "csv", "stationID": station, "Year": year,
        "Month": 1, "Day": 1, "timeframe": 2,
    })
    return f"{ECCC}?{query}"


def read_source_archive(path):
    with ZipFile(path) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        exports = {station: archive.read(f"{station}.csv") for station in STATIONS}
    for station, contents in exports.items():
        if sha256(contents).hexdigest() != manifest["exports"][station]["sha256"]:
            raise ValueError(f"Source checksum mismatch for station {station}")
    return manifest, exports


def write_source_archive(path, manifest, exports):
    manifest_text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    with ZipFile(path, "w") as archive:
        archive.writestr(ZipInfo("manifest.json"), manifest_text, ZIP_DEFLATED)
        for station, contents in exports.items():
            archive.writestr(ZipInfo(f"{station}.csv"), contents, ZIP_DEFLATED)


def station_observations(contents, station, through):
    source = pd.read_csv(BytesIO(contents), dtype=str, keep_default_na=False)
    name, climate_id = STATIONS[station]
    required = {"Station Name", "Climate ID", "Date/Time", "Data Quality"}
    required.update(column for pair in FIELDS.values() for column in pair)
    if not required.issubset(source.columns):
        raise ValueError(f"Station {station} is missing expected ECCC columns")
    if set(source["Climate ID"]) != {climate_id} or set(source["Station Name"]) != {name}:
        raise ValueError(f"Unexpected station identity for {station}")

    dates = pd.to_datetime(source["Date/Time"], format="%Y-%m-%d")
    expected = pd.date_range(date(through.year, 1, 1), through)
    if dates.isna().any() or dates.duplicated().any() or not dates.dt.year.eq(through.year).all():
        raise ValueError(f"Station {station} has missing, duplicate, or wrong-year dates")
    if not expected.isin(dates).all():
        raise ValueError(f"Station {station} is missing dates from its daily export")

    selected = source.loc[dates.le(pd.Timestamp(through))]
    clean = pd.DataFrame({
        "Station ID": station,
        "Station Name": name.removesuffix(" UA") if station == "1870" else name,
        "Date": dates.loc[selected.index].dt.strftime("%Y/%m/%d"),
    })
    for metric, (value, flag) in FIELDS.items():
        readings = selected[value]
        numeric = pd.to_numeric(readings)
        if (selected[flag].eq("M") & readings.ne("")).any() or numeric.abs().eq(float("inf")).any():
            raise ValueError(f"Station {station} has an invalid {metric} reading")
        if metric in (*ACCUMULATIONS, "Snow on Ground (cm)") and numeric.lt(0).any():
            raise ValueError(f"Station {station} has a negative {metric} reading")
        clean[metric] = readings.str.replace(r"\.0$", "", regex=True)

    observed = clean.loc[clean[list(FIELDS)].ne("").any(axis="columns")].copy()
    return observed, selected


def merge_year(existing, refreshed, year):
    if list(existing.columns) != COLUMNS or existing.duplicated(KEY).any():
        raise ValueError("Unexpected columns or duplicate station dates in the clean CSV")
    year_rows = existing.loc[existing["Date"].str.startswith(f"{year}/")]
    previous = year_rows.set_index(KEY)[list(FIELDS)]
    latest = refreshed.set_index(KEY)[list(FIELDS)]
    if latest.index.has_duplicates or not previous.index.isin(latest.index).all():
        raise ValueError("The refresh has duplicate dates or would remove existing station dates")

    missing = previous.ne("") & latest.loc[previous.index].eq("")
    if missing.any(axis=None):
        station, day = missing.index[missing.any(axis=1)][0]
        metric = missing.columns[missing.loc[(station, day)]][0]
        raise ValueError(
            f"The refresh would remove a recorded measurement of {metric} for station {station} on {day}"
        )
    history = existing.drop(index=year_rows.index)
    order = {station: position for position, station in enumerate(existing["Station ID"].unique())}
    clean = pd.concat([history, refreshed], ignore_index=True)
    return (
        clean.assign(station_order=clean["Station ID"].map(order))
        .sort_values(["station_order", "Date"])
        .drop(columns="station_order")
    )


def station_coverage(observations, sources, through):
    expected = through.timetuple().tm_yday
    rows = []
    for station, observed in observations.items():
        source = sources[station]
        name = STATIONS[station][0]
        for metric, (_, flag) in FIELDS.items():
            readings = observed.loc[observed[metric].ne(""), ["Date", metric]].sort_values("Date")
            latest_date, latest_value = readings.iloc[-1] if len(readings) else ("", "")
            values = pd.to_numeric(readings[metric])
            total = f"{values.sum():.1f}" if len(values) == expected and metric in ACCUMULATIONS else ""
            positive = readings.loc[values.gt(0)] if metric == SNOWFALL else readings.iloc[:0]
            positive_date, positive_value = positive.iloc[-1] if len(positive) else ("", "")
            rows.append({
                "Station ID": station, "Station Name": name, "Metric": metric,
                "From": f"{through.year}-01-01", "Through": through.isoformat(),
                "Days observed": len(readings), "Days expected": expected,
                "Latest observation": latest_date.replace("/", "-"), "Latest value": latest_value,
                "Trace days": int(source[flag].eq("T").sum()),
                "Full-window total": total,
                "Latest positive snowfall date": positive_date.replace("/", "-"),
                "Latest positive snowfall (cm)": positive_value,
            })
    return pd.DataFrame(rows)


def monthly_comparisons(clean, through):
    series = clean.loc[clean["Station ID"].isin(BASELINE_STATIONS)]
    values = series.melt(id_vars=KEY, value_vars=list(FIELDS), var_name="Metric", value_name="Value")
    values["Value"] = pd.to_numeric(values["Value"])
    values = values.dropna(subset=["Value"]).assign(
        Year=lambda frame: frame["Date"].str[:4].astype(int),
        Month=lambda frame: frame["Date"].str[5:7].astype(int),
        Day=lambda frame: frame["Date"].str[8:10].astype(int),
    )
    match = ["Station ID", "Month", "Day", "Metric"]
    baseline = values.loc[values["Year"].between(2000, 2024)].groupby(match)["Value"].agg(
        Baseline="mean", Baseline_observations="count",
    )
    current = values.loc[values["Year"].eq(through.year) & values["Date"].le(through.strftime("%Y/%m/%d"))]
    matched = current.join(baseline, on=match, how="inner", validate="one_to_one")
    results = []
    for group, grid in [
        (["Month", "Metric"], [range(1, through.month + 1), FIELDS]),
        (["Month", "Station ID", "Metric"], [range(1, through.month + 1), BASELINE_STATIONS, FIELDS]),
    ]:
        table = matched.groupby(group).agg(
            **{
                "Baseline mean (2000-2024)": ("Baseline", "mean"),
                f"{through.year} mean": ("Value", "mean"),
                "Matched days": ("Day", "nunique"),
                "Matched station-days": ("Value", "size"),
                "Contributing stations": ("Station ID", "nunique"),
                "Baseline observations": ("Baseline_observations", "sum"),
            }
        ).reindex(pd.MultiIndex.from_product(grid, names=group)).reset_index()
        counts = ["Matched days", "Matched station-days", "Contributing stations", "Baseline observations"]
        table[counts] = table[counts].fillna(0).astype(int)
        table["Delta"] = table[f"{through.year} mean"] - table["Baseline mean (2000-2024)"]
        table.insert(1, "Through", [
            min(date(through.year, month, monthrange(through.year, month)[1]), through).isoformat()
            for month in table["Month"]
        ])
        table["Month"] = table["Through"].str[:7]
        if "Station ID" in table:
            table.insert(3, "Station", table["Station ID"].map(lambda station: STATIONS[station][0]))
        results.append(table)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through", type=date.fromisoformat, help="Last Edmonton observation date (YYYY-MM-DD)")
    parser.add_argument("--source-archive", type=Path, help="Reproduce a refresh from its original ECCC exports")
    parser.add_argument("--output-dir", type=Path, default=ROOT, help="Write the refresh to another directory")
    args = parser.parse_args()
    today = datetime.now(ZoneInfo("America/Edmonton")).date()
    manifest, exports = read_source_archive(args.source_archive) if args.source_archive else ({}, {})
    through = args.through or (date.fromisoformat(manifest["through"]) if manifest else today - timedelta(days=1))
    if through < date(2026, 1, 1) or through >= today:
        parser.error("--through must be a completed Edmonton day in 2026 or later")
    if manifest and through.isoformat() != manifest["through"]:
        parser.error("--through must match the retained source archive")

    observations, sources = {}, {}
    evidence = {
        "publisher": "Environment and Climate Change Canada",
        "retrieved_on": manifest.get("retrieved_on", today.isoformat()),
        "through": through.isoformat(),
        "exports": {},
    }
    for station, (name, climate_id) in STATIONS.items():
        url = export_url(station, through.year)
        if station not in exports:
            with urlopen(url, timeout=45) as download:
                exports[station] = download.read()
        observations[station], sources[station] = station_observations(exports[station], station, through)
        latest = observations[station]["Date"].max() if len(observations[station]) else None
        evidence["exports"][station] = {
            "station": name, "climate_id": climate_id, "url": url,
            "sha256": sha256(exports[station]).hexdigest(),
            "latest_observation": latest.replace("/", "-") if latest else None,
        }

    existing = pd.read_csv(ROOT / CLEAN, dtype=str, keep_default_na=False)
    refreshed = pd.concat(observations.values(), ignore_index=True)
    if refreshed.empty:
        parser.error("ECCC returned no observations for the requested window")
    clean = merge_year(existing, refreshed, through.year)
    coverage = station_coverage(observations, sources, through)
    regional, by_station = monthly_comparisons(clean, through)
    year = through.year
    tables = {
        CLEAN: clean,
        CLEAN.with_name(f"{year}_station_coverage.csv"): coverage,
        EDA / f"{year}_vs_baseline_summary.csv": regional,
        EDA / f"{year}_vs_baseline_by_station.csv": by_station,
    }
    archive_path = CLEAN.with_name(f"{year}_eccc_sources.zip")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output_dir) as temporary:
        stage = Path(temporary)
        for path, table in tables.items():
            (stage / path).parent.mkdir(parents=True, exist_ok=True)
            table.to_csv(stage / path, index=False, lineterminator="\r\n", float_format="%.2f")
        write_source_archive(stage / archive_path, evidence, exports)
        for path in [*tables, archive_path]:
            target = args.output_dir / path
            target.parent.mkdir(parents=True, exist_ok=True)
            (stage / path).replace(target)
    print(f"{len(refreshed):,} station-days through {through} checked against six ECCC daily exports.")


if __name__ == "__main__":
    main()

"""Pure pandas transformations for the bike-counter ETL.

No AWS code lives here, so every function can be unit tested locally.
"""
from __future__ import annotations

import re

import pandas as pd

# A day needs at least this many hourly readings to count as complete.
# Fewer usually means the sensor was offline, and a partial sum would
# look like a real drop in ridership.
MIN_HOURS_PER_DAY = 20

_US_FORMAT = "%m/%d/%Y %I:%M:%S %p"


def clean_column_name(name: str) -> str:
    """'Fremont Bridge Sidewalks, south of N 34th St Total' -> 'fremont_bridge_..._total'."""
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


def clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [clean_column_name(c) for c in out.columns]
    return out


def find_date_column(df: pd.DataFrame) -> str:
    for col in df.columns:
        if "date" in col or "time" in col:
            return col
    raise ValueError(f"No date column found in {list(df.columns)}")


def parse_dates(series: pd.Series) -> pd.Series:
    """Parse the city's export, which has used both US and ISO formats over time."""
    us = pd.to_datetime(series, format=_US_FORMAT, errors="coerce")
    iso = pd.to_datetime(series, format="ISO8601", errors="coerce")
    return us if us.notna().sum() >= iso.notna().sum() else iso


def add_total(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure a single `total` column exists.

    Uses the export's own total column when present, otherwise sums the
    directional counts.
    """
    out = df.copy()
    total_cols = [c for c in out.columns if c.endswith("total")]
    if total_cols:
        out["total"] = out[total_cols[0]]
        if total_cols[0] != "total":
            out = out.drop(columns=total_cols[0])
    else:
        numeric = out.select_dtypes("number").columns
        out["total"] = out[numeric].sum(axis=1, min_count=1)
    return out


def to_daily(hourly: pd.DataFrame, date_col: str = "date") -> pd.DataFrame:
    """Aggregate hourly counts to daily totals and drop incomplete days."""
    indexed = hourly.set_index(date_col).sort_index()
    numeric = indexed.select_dtypes("number").columns
    daily = indexed[numeric].resample("D").sum(min_count=1)
    hours = indexed["total"].resample("D").count()
    daily["hours_reported"] = hours
    daily = daily[daily["hours_reported"] >= MIN_HOURS_PER_DAY]
    daily = daily.reset_index().rename(columns={date_col: "date"})
    daily["year"] = daily["date"].dt.year
    return daily


def run(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Full transform: raw hourly export -> clean daily table + run stats."""
    df = clean_columns(raw)
    date_col = find_date_column(df)
    df[date_col] = parse_dates(df[date_col])

    rows_in = len(df)
    df = df.dropna(subset=[date_col])
    bad_dates = rows_in - len(df)

    before_dupes = len(df)
    df = df.drop_duplicates(subset=[date_col], keep="last")
    duplicates = before_dupes - len(df)

    df = add_total(df)
    daily = to_daily(df, date_col)

    stats = {
        "rows_in": rows_in,
        "bad_dates_dropped": bad_dates,
        "duplicates_dropped": duplicates,
        "days_out": len(daily),
        "first_day": str(daily["date"].min().date()) if len(daily) else None,
        "last_day": str(daily["date"].max().date()) if len(daily) else None,
    }
    return daily, stats

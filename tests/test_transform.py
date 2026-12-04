import pandas as pd
import pytest

import transform

TOTAL = "Fremont Bridge Sidewalks, south of N 34th St Total"
EAST = "Fremont Bridge Sidewalks, south of N 34th St Cyclist East Sidewalk"
WEST = "Fremont Bridge Sidewalks, south of N 34th St Cyclist West Sidewalk"


def make_raw(days: int = 2, hours: int = 24) -> pd.DataFrame:
    stamps = pd.date_range("2024-03-01", periods=days * 24, freq="h")
    stamps = [s for s in stamps if s.hour < hours]
    east = [10] * len(stamps)
    west = [5] * len(stamps)
    return pd.DataFrame(
        {
            "Date": [s.strftime("%m/%d/%Y %I:%M:%S %p") for s in stamps],
            TOTAL: [e + w for e, w in zip(east, west)],
            EAST: east,
            WEST: west,
        }
    )


def test_clean_column_name():
    assert transform.clean_column_name(TOTAL) == "fremont_bridge_sidewalks_south_of_n_34th_st_total"


def test_parse_dates_handles_us_and_iso():
    us = transform.parse_dates(pd.Series(["03/01/2024 01:00:00 PM"]))
    iso = transform.parse_dates(pd.Series(["2024-03-01T13:00:00.000"]))
    assert us.iloc[0] == iso.iloc[0] == pd.Timestamp("2024-03-01 13:00")


def test_run_aggregates_hourly_to_daily():
    daily, stats = transform.run(make_raw(days=2))
    assert len(daily) == 2
    assert (daily["total"] == 24 * 15).all()
    assert stats["rows_in"] == 48
    assert set(["date", "total", "year", "hours_reported"]).issubset(daily.columns)


def test_run_drops_bad_dates_and_duplicates():
    raw = make_raw(days=1)
    raw = pd.concat([raw, raw.iloc[[0]], pd.DataFrame({"Date": ["not a date"]})])
    daily, stats = transform.run(raw)
    assert stats["bad_dates_dropped"] == 1
    assert stats["duplicates_dropped"] == 1
    assert daily["total"].iloc[0] == 24 * 15


def test_incomplete_days_are_dropped():
    # Only 10 hourly readings -> likely sensor outage, so the day is excluded.
    daily, _ = transform.run(make_raw(days=1, hours=10))
    assert daily.empty


def test_total_is_computed_when_missing():
    raw = make_raw(days=1).drop(columns=[TOTAL])
    daily, _ = transform.run(raw)
    assert daily["total"].iloc[0] == 24 * 15


def test_missing_date_column_raises():
    with pytest.raises(ValueError):
        transform.run(pd.DataFrame({"count": [1, 2]}))

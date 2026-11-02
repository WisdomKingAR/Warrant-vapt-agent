"""Tests for the shared clock helper, docs/12 step 2.1."""

import re

from app.shared.clock import utc_now_string

ISO_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def test_utc_now_string_is_iso_8601_in_utc_with_a_z_suffix():
    assert ISO_UTC.match(utc_now_string())


def test_utc_now_string_carries_the_current_year():
    # Today is 2 Nov 2026. A UTC correct clock cannot give the previous year.
    assert utc_now_string().startswith("2026-")


def test_utc_now_string_round_trips_through_strptime():
    import datetime

    value = utc_now_string()
    parsed = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    assert parsed.strftime("%Y-%m-%dT%H:%M:%SZ") == value

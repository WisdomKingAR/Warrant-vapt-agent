"""Tests for the shared id helper, docs/12 step 2.1."""

from app.shared.ids import make_id


def test_make_id_zero_pads_to_four_digits():
    assert make_id("F", 1) == "F-0001"
    assert make_id("E", 27) == "E-0027"


def test_make_id_keeps_leading_digits_for_large_numbers():
    assert make_id("I", 12345) == "I-12345"


def test_make_id_is_deterministic():
    assert make_id("F", 9) == make_id("F", 9)

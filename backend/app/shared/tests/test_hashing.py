"""Tests for the shared hashing helper, docs/12 step 2.1."""

from app.shared.hashing import sha256_hex, sha256_hex_prefix


def test_sha256_hex_of_known_input_is_the_known_digest():
    # sha256 of the empty string, a published value
    assert sha256_hex("") == (
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )


def test_sha256_hex_matches_the_utf8_bytes_of_text():
    assert sha256_hex("abc") == sha256_hex(b"abc")


def test_sha256_hex_is_lowercase_hex_64_chars():
    value = sha256_hex("anything at all")
    assert len(value) == 64
    assert value == value.lower()
    assert all(c in "0123456789abcdef" for c in value)


def test_sha256_hex_prefix_is_the_leading_chars_of_the_full_digest():
    full = sha256_hex("payload")
    assert sha256_hex_prefix("payload", 12) == full[:12]
    assert len(sha256_hex_prefix("payload")) == 12

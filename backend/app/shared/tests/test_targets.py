"""Target parsing tests."""

import pytest

from app.shared.targets import has_service_part, parse_target, web_url


def test_plain_host_and_ip():
    assert parse_target("Localhost") == ("localhost", None, None)
    assert parse_target("192.0.2.10") == ("192.0.2.10", None, None)


def test_host_port_and_url():
    assert parse_target("localhost:3001") == ("localhost", 3001, None)
    assert parse_target("http://127.0.0.1:3001/path?x=1") == ("127.0.0.1", 3001, "http")
    assert parse_target("https://Example.test") == ("example.test", None, "https")


def test_ipv6_literal_and_bracketed_port():
    assert parse_target("::1") == ("::1", None, None)
    assert parse_target("[::1]:3000") == ("::1", 3000, None)


def test_cidr_is_returned_as_host_text():
    assert parse_target("10.0.0.0/24").host == "10.0.0.0/24"


@pytest.mark.parametrize("bad", ["", "   ", "ftp://host", "http://host:99999", "http://"])
def test_bad_targets_raise_value_error(bad):
    with pytest.raises(ValueError):
        parse_target(bad)


def test_web_url_defaults():
    assert web_url("localhost:3001") == "http://localhost:3001"
    assert web_url("example.test:443") == "https://example.test:443"
    assert web_url("192.0.2.10") == "http://192.0.2.10"
    assert web_url("http://localhost:3001/rest") == "http://localhost:3001"


def test_has_service_part():
    assert has_service_part("http://localhost:3001")
    assert has_service_part("localhost:3001")
    assert not has_service_part("localhost")
    assert not has_service_part("10.0.0.0/24")

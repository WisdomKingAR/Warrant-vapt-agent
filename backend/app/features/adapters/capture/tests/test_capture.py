"""Rules over recorded requests. No container runs in these tests."""

from app.features.adapters.capture.recorder import (TrafficCapture, conversations, hosts_for,
                                                 our_requests)
from app.features.adapters.capture.rules import analyze

URL = "http://localhost:3001"


def row(uri="/", auth="", cookie="", body="", method="GET", stream="0"):
    return "\t".join([stream, "localhost:3001", method, uri, auth, cookie, body])


def titles(found):
    return [f["title"] for f in found["findings"]]


def test_a_quiet_request_raises_nothing():
    found = analyze([row("/index.html", cookie="language=en")], URL, "R-1", "f")
    assert found["findings"] == []
    assert "GET /index.html" in found["text"]


def test_each_kind_of_secret_is_named():
    found = analyze([
        row(auth="Basic c3VwZXI6c2VjcmV0"),
        row("/api?access_token=abc123secret"),
        row(cookie="session_id=topsecret99; theme=dark"),
        row("/login", method="POST", body="email=a@b.c&password=hunter2secret"),
    ], URL, "R-1", "f")
    assert titles(found) == [
        "Password sent without encryption",
        "Login header sent without encryption",
        "Session cookie sent without encryption",
        "Secret carried in the web address",
    ]


def test_no_secret_value_is_ever_written_down():
    body = '{"user":"a","password":"hunter2secret"}'.encode().hex()
    found = analyze([
        row(auth="Bearer eyJsecretjwt"),
        row("/api?token=abc123secret&page=2", cookie="sid=topsecret99"),
        row("/login", method="POST", body=body),
    ], URL, "R-1", "f")
    everything = found["text"] + str(found["findings"])
    for secret in ("eyJsecretjwt", "abc123secret", "topsecret99", "hunter2secret"):
        assert secret not in everything
    assert "page=2" in found["text"]
    assert "Password sent without encryption" in titles(found)


def test_evidence_is_quoted_from_the_saved_text():
    found = analyze([row(auth="Basic c3VwZXI=")], URL, "R-1", "traffic.txt")
    quote = found["findings"][0]["evidence"][0]["excerpt"]
    assert quote and quote in found["text"]


def test_localhost_is_also_matched_by_its_number():
    assert hosts_for(URL) == ["localhost:3001", "127.0.0.1:3001"]


def test_nothing_is_recorded_for_https_or_without_docker():
    for target in ("https://localhost:3443", URL, "127.0.0.1", ""):
        with TrafficCapture(target, "R-1", "A-1") as capture:
            pass
        assert capture.add_to({"status": "done", "findings": []})["findings"] == []


def test_a_host_without_its_port_counts_only_on_that_port():
    # Nikto leaves the port out of the Host header on plain HTTP.
    wanted = our_requests(URL)
    assert 'http.host == "localhost:3001"' in wanted
    assert '(http.host == "localhost" and tcp.dstport == 3001)' in wanted


def test_the_kept_file_is_chosen_by_address_so_the_filter_stays_short():
    rows = ["192.168.65.254\t\t3001"] * 5000 + ["\t::1\t3001"]
    assert conversations(rows) == ("(ip.addr == 192.168.65.254 and tcp.port == 3001) or "
                                   "(ipv6.addr == ::1 and tcp.port == 3001)")


def test_attack_text_cannot_break_a_line_of_the_saved_file():
    # An injected field name with a line break once made the evidence check fail.
    body = "a%0D%0Apassword=1&b%00=2"
    found = analyze([row("/login", method="POST", body=body)], URL, "R-1", "f")
    assert found["text"].count("\n") == 1
    assert "\r" not in found["text"] and "\x00" not in found["text"]


def test_attack_steps_are_recorded_but_not_judged():
    # During an attack the passwords and tokens are the scanner's own inventions.
    assert TrafficCapture(URL, "R-1", "A-1", judge=False).judge is False
    assert TrafficCapture(URL, "R-1", "A-1").judge is True

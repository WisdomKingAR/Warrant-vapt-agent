"""Addresses a server does not really have must not become findings."""

import httpx
import pytest

from app.features.adapters.nikto import softfail


@pytest.fixture
def site(monkeypatch):
    """A fake server: answers by path, else the same reply for anything unknown."""
    pages: dict = {}
    real = httpx.Client

    def build(unknown):
        def answer(request):
            path = request.url.raw_path.decode()
            status, kind, body = pages.get(path) or unknown(path)
            return httpx.Response(status, headers={"content-type": kind}, text=body)

        monkeypatch.setattr(softfail.httpx, "Client",
                            lambda **_: real(transport=httpx.MockTransport(answer)))
        return softfail.catchall_check("http://localhost:4000")

    build.pages = pages
    return build


def test_a_json_404_that_repeats_the_address_is_not_a_finding(site):
    is_false = site(lambda path: (404, "application/json", f'{{"error":"no {path}"}}'))
    assert is_false("/rpc.php?q=x") is True


def test_an_html_404_is_kept_because_a_script_in_it_could_run(site):
    is_false = site(lambda path: (404, "text/html", f"<p>no {path}</p>"))
    assert is_false("/search?q=x") is False


def test_a_real_page_is_kept_and_the_catch_all_page_is_not(site):
    site.pages["/real.txt"] = (200, "text/plain", "here")
    is_false = site(lambda path: (200, "text/html", "<p>home</p>"))
    assert is_false("/real.txt") is False
    assert is_false("/made/up") is True


def test_every_path_of_a_large_report_is_checked(site):
    is_false = site(lambda path: (404, "application/json", "{}"))
    assert all(is_false(f"/p{number}") for number in range(600))

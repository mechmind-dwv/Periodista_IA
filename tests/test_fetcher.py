import pytest

from helpers import FakeClock, FakeTransport
from periodista_ia.fetcher import CONTACT_ENV, Fetcher, FetchError, Response, build_user_agent

OK = Response(200, b"ok")


def _fetcher(routes=None, **kw):
    transport = FakeTransport(routes)
    kw.setdefault("min_interval", 0)
    kw.setdefault("respect_robots", False)
    fetcher = Fetcher(allowed_hosts=["example.org"], transport=transport, **kw)
    return fetcher, transport


def test_only_https_is_allowed():
    fetcher, transport = _fetcher()
    with pytest.raises(FetchError, match="https"):
        fetcher.get("http://example.org/x", accept="text/plain")
    assert transport.calls == []


@pytest.mark.parametrize(
    "url",
    ["https://evil.example/x", "https://example.org.evil.example/x", "https://sub.example.org/x"],
)
def test_host_must_be_on_allowlist(url):
    fetcher, transport = _fetcher()
    with pytest.raises(FetchError, match="allowlist"):
        fetcher.get(url, accept="text/plain")
    assert transport.calls == []


def test_request_sends_accept_and_user_agent():
    fetcher, transport = _fetcher({"https://example.org/x": OK})
    assert fetcher.get("https://example.org/x", accept="application/json") == OK
    _, headers = transport.calls[0]
    assert headers["Accept"] == "application/json"
    assert headers["User-Agent"] == fetcher.user_agent


def test_non_200_status_is_returned_untouched_for_the_caller_to_judge():
    fetcher, _ = _fetcher({"https://example.org/x": Response(302, b"")})
    assert fetcher.get("https://example.org/x", accept="text/plain").status == 302


def test_default_user_agent_has_no_email_and_identifies_project(monkeypatch):
    monkeypatch.delenv(CONTACT_ENV, raising=False)
    agent = build_user_agent()
    assert "PeriodistaIA/" in agent
    assert "github.com/mechmind-dwv/Periodista_IA" in agent
    assert "@" not in agent


def test_contact_comes_from_environment(monkeypatch):
    monkeypatch.setenv(CONTACT_ENV, "redaccion@example.org")
    assert "contact: redaccion@example.org" in build_user_agent()


def test_invalid_configuration():
    with pytest.raises(ValueError):
        Fetcher(allowed_hosts=[])
    with pytest.raises(ValueError):
        Fetcher(allowed_hosts=["example.org"], user_agent="   ")


def test_transport_errors_are_wrapped():
    fetcher, _ = _fetcher({"https://example.org/x": OSError("boom")})
    with pytest.raises(FetchError, match="boom"):
        fetcher.get("https://example.org/x", accept="text/plain")


def test_minimum_interval_between_requests():
    clock = FakeClock()
    fetcher, _ = _fetcher(
        {"https://example.org/a": OK, "https://example.org/b": OK},
        min_interval=2.0,
        sleep=clock.sleep,
        clock=clock.clock,
    )
    fetcher.get("https://example.org/a", accept="text/plain")
    fetcher.get("https://example.org/b", accept="text/plain")
    assert clock.sleeps == [2.0]


def test_no_wait_if_enough_time_has_passed():
    clock = FakeClock()
    fetcher, _ = _fetcher(
        {"https://example.org/a": OK}, min_interval=2.0, sleep=clock.sleep, clock=clock.clock
    )
    fetcher.get("https://example.org/a", accept="text/plain")
    clock.now += 10
    fetcher.get("https://example.org/a", accept="text/plain")
    assert clock.sleeps == []


ROBOTS = "https://example.org/robots.txt"


def test_robots_disallow_blocks_the_request():
    robots = Response(200, b"User-agent: *\nDisallow: /private/\n")
    fetcher, transport = _fetcher(
        {ROBOTS: robots, "https://example.org/private/x": OK, "https://example.org/pub": OK},
        respect_robots=True,
    )
    with pytest.raises(FetchError, match="robots"):
        fetcher.get("https://example.org/private/x", accept="text/plain")
    assert "https://example.org/private/x" not in transport.urls
    assert fetcher.get("https://example.org/pub", accept="text/plain") == OK


def test_missing_robots_txt_allows_everything():
    fetcher, _ = _fetcher({ROBOTS: Response(404, b""), "https://example.org/x": OK},
                          respect_robots=True)
    assert fetcher.get("https://example.org/x", accept="text/plain") == OK


@pytest.mark.parametrize("failure", [Response(500, b""), Response(503, b""), OSError("down")])
def test_unreadable_robots_fails_closed(failure):
    fetcher, transport = _fetcher({ROBOTS: failure, "https://example.org/x": OK},
                                  respect_robots=True)
    with pytest.raises(FetchError):
        fetcher.get("https://example.org/x", accept="text/plain")
    assert "https://example.org/x" not in transport.urls


def test_robots_is_fetched_once_per_host():
    fetcher, transport = _fetcher(
        {ROBOTS: Response(404, b""), "https://example.org/a": OK, "https://example.org/b": OK},
        respect_robots=True,
    )
    fetcher.get("https://example.org/a", accept="text/plain")
    fetcher.get("https://example.org/b", accept="text/plain")
    assert transport.urls.count(ROBOTS) == 1

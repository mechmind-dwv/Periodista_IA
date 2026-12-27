"""Polite, restricted HTTP fetching for collectors.

Guarantees (all covered by tests):
- HTTPS only, and only hosts on an explicit allowlist (redirects are never
  followed: they are reported as errors, so a redirect cannot leave the allowlist);
- robots.txt is honoured, failing closed when it cannot be read reliably;
- a minimum interval between requests;
- a clear User-Agent that identifies the project; an optional contact is read
  from the PERIODISTA_IA_CONTACT environment variable, never hardcoded;
- a cap on response size.
The network transport is injectable so tests never touch the internet.
"""

from __future__ import annotations

import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from . import __version__

PROJECT_URL = "https://github.com/mechmind-dwv/Periodista_IA"
CONTACT_ENV = "PERIODISTA_IA_CONTACT"
DEFAULT_MAX_BYTES = 50 * 1024 * 1024


def build_user_agent(contact: str | None = None) -> str:
    """Project identification plus an optional contact (argument or environment)."""
    contact = contact if contact is not None else os.environ.get(CONTACT_ENV, "")
    agent = f"PeriodistaIA/{__version__} (+{PROJECT_URL}"
    if contact.strip():
        agent += f"; contact: {contact.strip()}"
    return agent + ")"


class FetchError(Exception):
    """A request was refused, failed, or returned something we will not accept."""


@dataclass(frozen=True)
class Response:
    status: int
    body: bytes


Transport = Callable[[str, Mapping[str, str], float, int], Response]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def urllib_transport(
    url: str, headers: Mapping[str, str], timeout: float, max_bytes: int
) -> Response:
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(url, headers=dict(headers), method="GET")
    try:
        with opener.open(request, timeout=timeout) as resp:
            status = resp.status
            body = resp.read(max_bytes + 1)
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = exc.read(max_bytes + 1)
    if len(body) > max_bytes:
        raise FetchError("response exceeds the maximum allowed size")
    return Response(status, body)


class Fetcher:
    def __init__(
        self,
        *,
        allowed_hosts: Iterable[str],
        user_agent: str | None = None,
        transport: Transport = urllib_transport,
        min_interval: float = 1.0,
        respect_robots: bool = True,
        timeout: float = 30.0,
        max_bytes: int = DEFAULT_MAX_BYTES,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._allowed = {h.lower() for h in allowed_hosts}
        if not self._allowed:
            raise ValueError("allowed_hosts must not be empty")
        self._ua = user_agent if user_agent is not None else build_user_agent()
        if not self._ua.strip():
            raise ValueError("user_agent must not be blank")
        self._transport = transport
        self._min_interval = min_interval
        self._respect_robots = respect_robots
        self._timeout = timeout
        self._max_bytes = max_bytes
        self._sleep = sleep
        self._clock = clock
        self._last: float | None = None
        self._robots: dict[str, RobotFileParser] = {}

    @property
    def user_agent(self) -> str:
        return self._ua

    def get(self, url: str, *, accept: str) -> Response:
        host = self._validate(url)
        if self._respect_robots and not self._robots_for(host).can_fetch(self._ua, url):
            raise FetchError(f"robots.txt disallows fetching {url}")
        return self._request(url, accept)

    def _validate(self, url: str) -> str:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        if parts.scheme != "https":
            raise FetchError(f"only https URLs are allowed: {url}")
        if host not in self._allowed:
            raise FetchError(f"host not on the allowlist: {host or url}")
        return host

    def _throttle(self) -> None:
        if self._last is not None:
            wait = self._min_interval - (self._clock() - self._last)
            if wait > 0:
                self._sleep(wait)
        self._last = self._clock()

    def _request(self, url: str, accept: str) -> Response:
        self._throttle()
        headers = {"Accept": accept, "User-Agent": self._ua}
        try:
            return self._transport(url, headers, self._timeout, self._max_bytes)
        except FetchError:
            raise
        except (OSError, ValueError) as exc:
            raise FetchError(f"request failed for {url}: {exc}") from exc

    def _robots_for(self, host: str) -> RobotFileParser:
        cached = self._robots.get(host)
        if cached is not None:
            return cached
        resp = self._request(f"https://{host}/robots.txt", "text/plain")
        parser = RobotFileParser()
        if resp.status == 200:
            parser.parse(resp.body.decode("utf-8", errors="replace").splitlines())
        elif 400 <= resp.status < 500:
            parser.parse([])  # no robots.txt: everything allowed (RFC 9309)
        else:
            # Server error or unexpected status: cannot know the rules, so do not fetch.
            raise FetchError(f"could not read robots.txt for {host} (status {resp.status})")
        self._robots[host] = parser
        return parser

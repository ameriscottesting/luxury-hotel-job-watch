"""Shared helpers: polite HTTP session, job record, title matching."""
from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field, asdict
from urllib.parse import urlparse

import requests

log = logging.getLogger("jobs")

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)


@dataclass
class Job:
    source: str
    id: str
    title: str
    url: str
    location: str = ""
    brand: str = ""
    posted: str = ""
    role: str = ""  # filled in by the matcher
    extra: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.source}::{self.id}"

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("extra", None)
        return d


class PoliteSession:
    """requests.Session with a per-host delay and simple retries."""

    def __init__(self, default_delay: float = 1.5):
        self.s = requests.Session()
        self.s.headers.update({
            "User-Agent": USER_AGENT,
            "Accept-Language": "en-US,en;q=0.9",
        })
        self.default_delay = default_delay
        self.host_delay: dict[str, float] = {}
        self._last: dict[str, float] = {}

    def set_delay(self, host: str, seconds: float) -> None:
        self.host_delay[host] = seconds

    def _wait(self, url: str) -> None:
        host = urlparse(url).netloc
        delay = self.host_delay.get(host, self.default_delay)
        last = self._last.get(host)
        if last is not None:
            gap = time.monotonic() - last
            if gap < delay:
                time.sleep(delay - gap)
        self._last[host] = time.monotonic()

    def request(self, method: str, url: str, retries: int = 2, **kw) -> requests.Response:
        kw.setdefault("timeout", 45)
        err = None
        for attempt in range(retries + 1):
            self._wait(url)
            try:
                r = self.s.request(method, url, **kw)
                if r.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                    time.sleep(10 * (attempt + 1))
                    continue
                # Some sites omit the charset; requests then assumes Latin-1.
                if "charset" not in r.headers.get("Content-Type", "").lower():
                    r.encoding = "utf-8"
                return r
            except requests.RequestException as e:  # network blip
                err = e
                time.sleep(5 * (attempt + 1))
        raise err  # type: ignore[misc]

    def get(self, url: str, **kw) -> requests.Response:
        return self.request("GET", url, **kw)

    def post(self, url: str, **kw) -> requests.Response:
        return self.request("POST", url, **kw)


class RoleMatcher:
    def __init__(self, roles: list[dict], exclude: list[str]):
        self.roles = [(r["name"], [re.compile(p, re.I) for p in r["include"]]) for r in roles]
        self.exclude = [re.compile(p, re.I) for p in exclude]

    def match(self, title: str) -> str | None:
        t = " ".join(title.replace("–", "-").split())
        if any(x.search(t) for x in self.exclude):
            return None
        for name, pats in self.roles:
            if any(p.search(t) for p in pats):
                return name
        return None

    def loose(self, text: str) -> bool:
        """Cheap pre-filter on slugs/URLs before fetching a detail page."""
        t = text.replace("-", " ").replace("_", " ")
        return any(p.search(t) for _, pats in self.roles for p in pats)

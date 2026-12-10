"""Polite HTTP fetching: robots.txt, per-host delay, retries with backoff."""

from __future__ import annotations

import time
import urllib.robotparser
from dataclasses import dataclass
from typing import Callable, Optional
from urllib.parse import urlsplit

import httpx

RETRY_STATUSES = {429, 500, 502, 503, 504}


@dataclass
class FetchResult:
    url: str
    ok: bool
    status: Optional[int] = None
    final_url: Optional[str] = None
    text: Optional[str] = None
    content_type: Optional[str] = None
    error: Optional[str] = None
    disallowed: bool = False


class PoliteFetcher:
    def __init__(
        self,
        user_agent: str,
        timeout: float = 20,
        delay: float = 3,
        max_retries: int = 2,
        respect_robots: bool = True,
        client: Optional[httpx.Client] = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.user_agent = user_agent
        self.delay = delay
        self.max_retries = max_retries
        self.respect_robots = respect_robots
        self._sleep = sleep
        self._clock = clock
        self._last_hit: dict[str, float] = {}
        self._robots: dict[str, Optional[urllib.robotparser.RobotFileParser]] = {}
        # Hosts whose robots.txt request could not even connect. The page itself
        # will not answer either, so skip it instead of waiting out more timeouts.
        self._unreachable: dict[str, str] = {}
        self.client = client or httpx.Client(
            timeout=httpx.Timeout(timeout, connect=min(10.0, timeout)),
            follow_redirects=True,
            headers={
                "User-Agent": user_agent,
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5",
                "Accept-Language": "ar,en;q=0.8,fr;q=0.5",
            },
        )

    def _wait_for_host(self, host: str) -> None:
        last = self._last_hit.get(host)
        if last is not None:
            gap = self._clock() - last
            if gap < self.delay:
                self._sleep(self.delay - gap)
        self._last_hit[host] = self._clock()

    def _allowed(self, url: str) -> bool:
        if not self.respect_robots:
            return True
        parts = urlsplit(url)
        base = f"{parts.scheme}://{parts.netloc}"
        if base not in self._robots:
            parser: Optional[urllib.robotparser.RobotFileParser] = None
            try:
                self._wait_for_host(parts.netloc)
                r = self.client.get(f"{base}/robots.txt")
                if r.status_code == 200:
                    parser = urllib.robotparser.RobotFileParser()
                    parser.parse(r.text.splitlines())
            except (httpx.ConnectError, httpx.ConnectTimeout) as e:
                self._unreachable[parts.netloc] = f"{type(e).__name__}: {e}"
            except httpx.HTTPError:
                parser = None  # robots.txt failed some other way: treat as allowed
            self._robots[base] = parser
        parser = self._robots[base]
        return True if parser is None else parser.can_fetch(self.user_agent, url)

    def get(self, url: str) -> FetchResult:
        if not self._allowed(url):
            return FetchResult(url=url, ok=False, error="robots.txt disallows this page", disallowed=True)
        host = urlsplit(url).netloc
        if host in self._unreachable:
            return FetchResult(url=url, ok=False, error=self._unreachable[host])
        last_error: Optional[str] = None
        for attempt in range(self.max_retries + 1):
            self._wait_for_host(host)
            try:
                r = self.client.get(url)
            except httpx.TimeoutException as e:
                # A page that timed out once will almost always time out again.
                return FetchResult(url=url, ok=False, error=f"{type(e).__name__}: {e}")
            except httpx.HTTPError as e:
                last_error = f"{type(e).__name__}: {e}"
            else:
                if r.status_code in RETRY_STATUSES and attempt < self.max_retries:
                    last_error = f"HTTP {r.status_code}"
                else:
                    return FetchResult(
                        url=url,
                        ok=200 <= r.status_code < 300,
                        status=r.status_code,
                        final_url=str(r.url),
                        text=r.text,
                        content_type=r.headers.get("content-type"),
                        error=None if r.is_success else f"HTTP {r.status_code}",
                    )
            if attempt < self.max_retries:
                self._sleep(2 ** attempt * 2)
        return FetchResult(url=url, ok=False, error=last_error)

    def close(self) -> None:
        self.client.close()

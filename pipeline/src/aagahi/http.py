"""Small HTTP helper: one session, timeouts, retries with backoff, and a polite rate limit.

Every external call goes through `get_json` so failures are logged the same way and never hang a run.
"""

from __future__ import annotations

import logging
import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger(__name__)

TIMEOUT = (10, 60)  # connect, read (seconds)
USER_AGENT = "aagahi/0.1 (+https://github.com/akmayank94/aagahi)"


class SourceError(RuntimeError):
    """A data source failed after retries. The run continues without it and says so in status.json."""


def make_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=4,
        backoff_factor=2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
        respect_retry_after_header=True,
    )
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.headers["User-Agent"] = USER_AGENT
    return s


class RateLimiter:
    """Minimum spacing between calls (OpenAQ free tier: 60 requests/minute)."""

    def __init__(self, per_minute: int):
        self.gap = 60.0 / per_minute
        self._last = 0.0

    def wait(self) -> None:
        delay = self._last + self.gap - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        self._last = time.monotonic()


def get_json(session: requests.Session, url: str, *, params=None, headers=None, limiter=None):
    if limiter:
        limiter.wait()
    try:
        r = session.get(url, params=params, headers=headers, timeout=TIMEOUT)
    except requests.RequestException as e:
        raise SourceError(f"{url}: {type(e).__name__}: {e}") from e
    if r.status_code != 200:
        raise SourceError(f"{url}: HTTP {r.status_code}: {r.text[:300]}")
    return r.json()

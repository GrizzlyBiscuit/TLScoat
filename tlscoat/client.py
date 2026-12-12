"""Core client: warm session + TLS impersonation + polite rate limits."""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from urllib.parse import urlparse

try:
    from curl_cffi import requests as cffi_requests
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "TLScoat needs curl_cffi: pip install curl_cffi"
    ) from exc

BROWSER_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,"
              "image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}


@dataclass
class FetchResult:
    url: str
    final_url: str
    status: int
    html: str
    headers: dict = field(default_factory=dict)
    json_ld: list = field(default_factory=list)
    embedded_json: list = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300


def _extract_json_ld(html: str) -> list:
    out = []
    for m in re.finditer(
        r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>',
        html, re.S | re.I,
    ):
        try:
            out.append(json.loads(m.group(1).strip()))
        except (ValueError, TypeError):
            continue
    return out


def _extract_embedded_json(html: str) -> list:
    """JSON blobs sites embed for their own frontend (Next.js etc.)."""
    out = []
    for m in re.finditer(
        r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S
    ):
        try:
            out.append(json.loads(m.group(1).strip()))
        except (ValueError, TypeError):
            continue
    return out


class TLScoat:
    """A fetching client that wears a browser's TLS handshake.

    >>> coat = TLScoat()
    >>> page = coat.fetch("https://example.com/product/123")
    >>> page.ok, page.status
    """

    def __init__(
        self,
        impersonate: str = "chrome",
        min_interval: float = 1.0,
        timeout: float = 30.0,
        warm_up: bool = True,
    ):
        self.impersonate = impersonate
        self.min_interval = min_interval
        self.timeout = timeout
        self.warm_up = warm_up
        self._sessions: dict[str, object] = {}
        self._warmed: set[str] = set()
        self._last_hit: dict[str, float] = {}

    def _session(self, domain: str):
        if domain not in self._sessions:
            self._sessions[domain] = cffi_requests.Session(
                impersonate=self.impersonate
            )
        return self._sessions[domain]

    def _throttle(self, domain: str) -> None:
        wait = self.min_interval - (time.time() - self._last_hit.get(domain, 0))
        if wait > 0:
            time.sleep(wait)
        self._last_hit[domain] = time.time()

    def _warm(self, domain: str, scheme: str) -> None:
        """Visit the homepage first so cookies/session look human.

        This is load-bearing: a cold deep-link with no cookies is a
        bot signal even with a perfect TLS fingerprint.
        """
        if not self.warm_up or domain in self._warmed:
            return
        self._warmed.add(domain)
        self._throttle(domain)
        try:
            self._session(domain).get(
                f"{scheme}://{domain}/",
                headers=BROWSER_HEADERS,
                timeout=self.timeout,
            )
        except Exception:
            pass  # warm-up is best-effort; the real fetch decides

    def fetch(self, url: str, referer: str | None = None) -> FetchResult:
        parsed = urlparse(url)
        domain = parsed.netloc
        self._warm(domain, parsed.scheme or "https")
        self._throttle(domain)
        headers = dict(BROWSER_HEADERS)
        if referer:
            headers["Referer"] = referer
            headers["Sec-Fetch-Site"] = "same-origin"
        resp = self._session(domain).get(
            url, headers=headers, timeout=self.timeout
        )
        html = resp.text or ""
        return FetchResult(
            url=url,
            final_url=str(resp.url),
            status=resp.status_code,
            html=html,
            headers=dict(resp.headers),
            json_ld=_extract_json_ld(html),
            embedded_json=_extract_embedded_json(html),
        )

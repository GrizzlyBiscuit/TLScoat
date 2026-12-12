"""TLScoat — wear a browser's TLS handshake, walk past the bot wall.

Many bot walls do not check what your client claims to be (User-Agent).
They fingerprint the TLS handshake itself (JA3/JA4) and check whether
the session looks warmed up. A plain curl/urllib client fails that check
no matter what headers it sends. TLScoat impersonates a real Chrome
handshake (via curl_cffi), warms the session with a homepage visit,
keeps per-domain cookies, and rate-limits politely — so the server
sees a browser, because at the TLS layer it is one.
"""
from .client import TLScoat, FetchResult

__all__ = ["TLScoat", "FetchResult"]
__version__ = "0.1.0"

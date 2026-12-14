# 🧥 TLScoat

**Wear a browser's TLS handshake. Walk past the bot wall.**

## The finding

A lot of bot walls don't care what your client *claims* to be. Send a
perfect Chrome User-Agent from curl or Python and you still get a 403 or
a captcha shell — because the wall fingerprints the **TLS handshake
itself** (JA3/JA4) and checks whether the session looks warmed up.

We isolated this by elimination on a major retailer's product pages:

| Client | Result |
| --- | --- |
| Plain curl + browser User-Agent | Bot wall |
| Datacenter fetch, any headers | Captcha shell |
| Chrome TLS impersonation, cold session | Wall |
| Chrome TLS impersonation + warm session (homepage first, same cookies) + residential egress | **Full product page, no wall** |

The wall was never an IP block. It was a fingerprint check plus a
cold-session check. Pass both and the server treats you as a browser —
because at the TLS layer, you are one.

## What TLScoat does

1. **Impersonates Chrome's TLS handshake** via
   [curl_cffi](https://github.com/lexiforest/curl_cffi).
2. **Warms the session** — visits the homepage first, keeps per-domain
   cookies, so the deep link doesn't arrive cold.
3. **Rate-limits politely** — ~1 request/second/domain by default.
4. **Returns structured data** — status, final URL, HTML, plus parsed
   JSON-LD and embedded JSON (Next.js `__NEXT_DATA__` etc.), which is
   where most sites keep the data you actually want.

## Use it as a library

```python
from tlscoat import TLScoat

coat = TLScoat()
page = coat.fetch("https://example.com/product/123")
print(page.ok, page.status)
print(page.json_ld)   # structured data the page embeds for itself
```

## Use it as a local service

```bash
python -m tlscoat.service --port 45793
curl -X POST localhost:45793/fetch -d '{"url": "https://example.com/product/123"}'
```

The service binds to `127.0.0.1` only, on purpose: **the fetch must
exit from your own connection.** Residential egress is load-bearing —
the same trick from a datacenter IP fails the IP-reputation check
instead. Don't expose the port.

## Honest limits

- Beats **fingerprint walls**, not behavioral ones. Sites demanding JS
  execution, proof-of-work challenges, or a logged-in account still
  need a real browser or credentials.
- Some sites wall everyone non-browser regardless (we've seen 403s that
  survive a warm impersonated session). TLScoat reports the status
  honestly; it never invents content.
- Be polite. The rate limit exists so you don't hammer anyone. Keep it.

## Install

```bash
pip install curl_cffi
# then use this repo directly, or:
pip install .
```

## License

MIT

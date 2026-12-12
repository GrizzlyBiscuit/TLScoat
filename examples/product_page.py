"""Fetch a product page and print its structured data.

Usage: python examples/product_page.py <url>
"""
import json
import sys

from tlscoat import TLScoat


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(1)
    page = TLScoat().fetch(sys.argv[1])
    print(f"status={page.status} ok={page.ok} final={page.final_url}")
    print(f"html={len(page.html)} bytes")
    if page.json_ld:
        print("JSON-LD:")
        print(json.dumps(page.json_ld, indent=2)[:2000])


if __name__ == "__main__":
    main()

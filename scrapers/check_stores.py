"""Diagnostic script to check robots.txt and public JSON-LD reachability on v1 SA stores."""

from __future__ import annotations

import httpx

from scrapers.adapters import ADAPTER_REGISTRY
from scrapers.core.compliance import DEFAULT_USER_AGENT, RobotsGuard


def main() -> int:
    guard = RobotsGuard(min_delay_seconds=0.5, timeout_seconds=10.0)
    print(f"{'STORE':12} | {'ROBOTS':6} | {'HTTP':4} | {'JSON-LD':7} | NOTES")
    print("-" * 78)
    for store_id, cls in ADAPTER_REGISTRY.items():
        adapter = cls(guard=guard, timeout=12.0)
        url = adapter.seed_urls[0]
        allowed = guard.can_fetch(url)
        status = "-"
        jsonld_count = 0
        note = ""
        if allowed:
            try:
                resp = httpx.get(
                    url,
                    headers={
                        "User-Agent": DEFAULT_USER_AGENT,
                        "Accept-Language": "en-ZA,en;q=0.9",
                    },
                    timeout=12.0,
                    follow_redirects=True,
                )
                status = str(resp.status_code)
                if resp.status_code == 200:
                    snaps = adapter.parse_json_ld_products(resp.text, url, "diag-run")
                    jsonld_count = len(snaps)
                    has_ld = "ld+json" in resp.text
                    note = f"bytes={len(resp.text)} has_ld_json={has_ld}"
                else:
                    note = f"HTTP {resp.status_code}"
            except Exception as exc:
                note = f"{type(exc).__name__}: {exc}"
        else:
            note = "disallowed by robots.txt"
        print(f"{store_id:12} | {str(allowed):6} | {status:4} | {jsonld_count:7} | {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

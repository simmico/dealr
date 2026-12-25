"""Weekly CLI entrypoint for collecting append-only ZAR price snapshots."""

from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, quote_plus

from scrapers.adapters import ADAPTER_REGISTRY
from scrapers.core.storage import read_snapshots_jsonl, write_snapshots_jsonl

SAST = timezone(timedelta(hours=2))
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("dealr.scraper")


def current_sast_run_id() -> str:
    now = datetime.now(SAST)
    iso_year, iso_week, _ = now.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Dealr weekly South African grocery snapshot collector.")
    parser.add_argument(
        "--stores",
        default="all",
        help="Comma-separated store IDs or 'all'.",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Output JSONL file path (defaults to data/snapshots/<run_id>.jsonl).",
    )
    parser.add_argument(
        "--fixture",
        default=None,
        help="Optional fixture JSONL path to validate and copy for dry-runs.",
    )
    parser.add_argument(
        "--browser",
        action="store_true",
        help="Use Playwright headless Chromium for robots.txt-allowed JS-rendered stores.",
    )
    parser.add_argument(
        "--essentials",
        default=None,
        help="Optional path to contracts/daily_essentials.json to scrape only predefined staples.",
    )
    args = parser.parse_args()

    run_id = current_sast_run_id()
    out_path = Path(args.out) if args.out else Path("data/snapshots") / f"{run_id}.jsonl"

    if args.fixture:
        snaps = read_snapshots_jsonl(Path(args.fixture))
        written = write_snapshots_jsonl(snaps, out_path)
        logger.info("Dry-run fixture validated and wrote %d snapshots to %s", written, out_path)
        return 0

    selected = list(ADAPTER_REGISTRY.keys()) if args.stores == "all" else [s.strip() for s in args.stores.split(",") if s.strip()]
    total = 0

    essentials_list = (
        json.loads(Path(args.essentials).read_text(encoding="utf-8"))
        if args.essentials and Path(args.essentials).exists()
        else None
    )

    search_templates = {
        "woolworths": "https://www.woolworths.co.za/cat?Ntt={q}",
        "picknpay": "https://www.pnp.co.za/search/{q_path}",
        "dischem": "https://www.dischem.co.za/catalogsearch/result/?q={q}",
    }

    def _run_all(browser_fetcher=None) -> int:
        count = 0
        for store_id in selected:
            adapter_cls = ADAPTER_REGISTRY.get(store_id)
            if not adapter_cls:
                logger.warning("Unknown store_id '%s', skipping.", store_id)
                continue
            adapter = adapter_cls()
            snaps = []
            seen_keys: set[tuple[str, str]] = set()

            def _add_snaps(items) -> None:
                for item in items:
                    key = (item.source_url, item.raw_title.lower())
                    if key not in seen_keys:
                        seen_keys.add(key)
                        snaps.append(item)

            if essentials_list and store_id in search_templates:
                # Always collect compliant browse/category seed URLs first (e.g. Woolworths /browse/food-south-africa/...)
                _add_snaps(adapter.collect(run_id=run_id, browser_fetcher=browser_fetcher))

                tmpl = search_templates[store_id]
                for item in essentials_list:
                    sources = item.get("sources")
                    if sources and store_id not in sources:
                        continue
                    for q in item.get("queries", []):
                        url = tmpl.format(q=quote_plus(q), q_path=quote(q))
                        html = (
                            browser_fetcher.fetch_rendered_html(url, wait_selector=adapter.wait_selector)
                            if (browser_fetcher is not None and adapter.requires_browser)
                            else adapter.fetch_html(url)
                        )
                        if not html:
                            continue
                        found = adapter.parse_json_ld_products(html, url, run_id, category_raw=item.get("category", "Groceries"))
                        if not found:
                            found = adapter.parse_dom_products(html, url, run_id, category_raw=item.get("category", "Groceries"))
                        _add_snaps(found[:6])
            else:
                _add_snaps(adapter.collect(run_id=run_id, browser_fetcher=browser_fetcher))
            written = write_snapshots_jsonl(snaps, out_path)
            count += written
            logger.info("[%s] Collected %d snapshots", store_id, written)
        return count

    if args.browser:
        from scrapers.core.browser import BrowserFetcher

        with BrowserFetcher() as fetcher:
            total = _run_all(browser_fetcher=fetcher)
    else:
        total = _run_all(browser_fetcher=None)

    logger.info("Run %s complete: %d total snapshots written to %s", run_id, total, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

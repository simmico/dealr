"""Dedicated seasonal spotlight scraper driven by contracts/active_spotlight.json."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from urllib.parse import quote, quote_plus

from contracts.python.models import ActiveSpotlight, PriceSnapshot
from scrapers.adapters import ADAPTER_REGISTRY
from scrapers.core.storage import read_snapshots_jsonl, write_snapshots_jsonl
from scrapers.run_weekly import current_sast_run_id

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("dealr.spotlight")

SEARCH_URL_TEMPLATES: dict[str, str] = {
    "woolworths": "https://www.woolworths.co.za/cat?Ntt={q}",
    "checkers": "https://www.checkers.co.za/search/all?q={q}",
    "picknpay": "https://www.pnp.co.za/search/{q_path}",
    "makro": "https://www.makro.co.za/search/?text={q}",
    "amazon_za": "https://www.amazon.co.za/s?k={q}",
    "walmart_sa": "https://www.walmart.co.za/search?q={q}",
    "stationeryonline": "https://www.stationeryonline.co.za/products?search={q}",
}


def load_active_spotlight(path: Path = Path("contracts/active_spotlight.json")) -> ActiveSpotlight:
    return ActiveSpotlight.model_validate(json.loads(path.read_text(encoding="utf-8")))


OFF_TOPIC_TITLE_TOKENS: tuple[str, ...] = (
    "pencil skirt",
    "skirt",
    "dress",
    "trouser",
    "jeans",
    "blouse",
    "jacket",
    "primer",
    "setting spray",
    "cuticle",
    "face-lift",
    "microcurrent",
    "facial hydration",
    "paint stick",
    "lint roller",
    "mascara",
    "eyeliner",
    "lipstick",
    "cookbook",
    "cook book",
    "recipes by",
    "air fryer",
    "good times album",
    "firelighter",
    "mega lighter",
    "fruity ruler",
    "fruit ruler",
    "fruit rulers",
    "dried fruit",
)


def is_off_topic_snapshot(snap: PriceSnapshot) -> bool:
    """Filter out unrelated retailer search-engine fallbacks (e.g. clothing or cosmetics)."""
    title_lower = snap.raw_title.lower()
    return any(token in title_lower for token in OFF_TOPIC_TITLE_TOKENS)


def filter_snapshots_for_spotlight(
    snapshots: list[PriceSnapshot],
    spotlight: ActiveSpotlight,
) -> list[PriceSnapshot]:
    """Match snapshots against the admin-configured spotlight queries."""
    query_tokens = [set(q.lower().split()) for q in spotlight.queries if q.strip()]
    matched: list[PriceSnapshot] = []
    for snap in snapshots:
        if is_off_topic_snapshot(snap):
            continue
        title_tokens = set(snap.raw_title.lower().replace("-", " ").split())
        if any(len(qt & title_tokens) >= min(2, len(qt)) for qt in query_tokens):
            matched.append(snap)
    return matched


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run dedicated seasonal spotlight scraper from contracts/active_spotlight.json."
    )
    parser.add_argument("--config", default="contracts/active_spotlight.json")
    parser.add_argument("--stores", default="woolworths,waltons,stationeryonline,crazystore,westpack")
    parser.add_argument("--browser", action="store_true", help="Use Playwright Chromium for JS-rendered search pages.")
    parser.add_argument("--fixture", default=None, help="Optional snapshot JSONL for offline dry-run.")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    spotlight = load_active_spotlight(Path(args.config))
    run_id = f"spotlight-{spotlight.slug}-{current_sast_run_id()}"
    out_path = Path(args.out) if args.out else Path("data/snapshots") / f"spotlight_{spotlight.slug}.jsonl"

    if args.fixture:
        all_snaps = read_snapshots_jsonl(Path(args.fixture))
        selected_snaps = filter_snapshots_for_spotlight(all_snaps, spotlight)
        written = write_snapshots_jsonl(selected_snaps, out_path)
        logger.info("Spotlight '%s' fixture matched %d snapshots -> %s", spotlight.title, written, out_path)
        return 0

    selected = list(ADAPTER_REGISTRY.keys()) if args.stores == "all" else [s.strip() for s in args.stores.split(",") if s.strip()]

    def _run(browser_fetcher=None) -> int:
        total = 0
        for store_id in selected:
            adapter_cls = ADAPTER_REGISTRY.get(store_id)
            if not adapter_cls:
                logger.warning("Unknown store_id '%s', skipping.", store_id)
                continue
            adapter = adapter_cls()
            template = SEARCH_URL_TEMPLATES.get(store_id)
            spotlight_seeds = getattr(adapter, "spotlight_seed_urls", []) or ([] if template else adapter.seed_urls)
            if not template and not spotlight_seeds:
                continue

            collected: list[PriceSnapshot] = []
            seen_keys: set[tuple[str, str]] = set()

            def _add_snaps(items: list[PriceSnapshot]) -> None:
                for s in items:
                    if is_off_topic_snapshot(s):
                        continue
                    key = (s.source_url, s.raw_title.lower())
                    if key not in seen_keys:
                        seen_keys.add(key)
                        collected.append(s)

            if spotlight_seeds:
                _add_snaps(
                    adapter.collect(
                        run_id=run_id,
                        browser_fetcher=browser_fetcher,
                        seed_urls=spotlight_seeds,
                        category_raw=spotlight.title,
                    )
                )

            if template:
                for q in spotlight.queries:
                    url = template.format(q=quote_plus(q), q_path=quote(q))
                    if browser_fetcher is not None and adapter.requires_browser:
                        html = browser_fetcher.fetch_rendered_html(url, wait_selector=adapter.wait_selector)
                    else:
                        html = adapter.fetch_html(url)
                    if not html:
                        continue
                    found = adapter.parse_json_ld_products(html, url, run_id, category_raw=spotlight.title)
                    if not found:
                        found = adapter.parse_dom_products(html, url, run_id, category_raw=spotlight.title)
                    _add_snaps(found[:8])

            written = write_snapshots_jsonl(collected, out_path)
            total += written
            logger.info("[%s] Spotlight '%s' collected %d snapshots", store_id, spotlight.title, written)
        return total

    if args.browser:
        from scrapers.core.browser import BrowserFetcher

        with BrowserFetcher() as fetcher:
            total = _run(browser_fetcher=fetcher)
    else:
        total = _run(browser_fetcher=None)

    logger.info("Spotlight run complete: %d snapshots -> %s", total, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

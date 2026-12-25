"""Compliant brochure PDF fetcher & parser into validated PriceSnapshot JSONL."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import logging
import re
from pathlib import Path
from typing import Optional

import httpx
from pypdf import PdfReader
from pypdf.errors import PdfReadError, PdfStreamError

from contracts.python.models import PriceSnapshot, StoreId
from scrapers.core.base import now_sast_iso
from scrapers.core.compliance import (
    DEFAULT_USER_AGENT,
    RobotsGuard,
    detect_anti_bot,
    should_skip_http_status,
)
from scrapers.core.parsing import clean_product_url, parse_pack_size, parse_zar_price
from scrapers.core.storage import write_snapshots_jsonl
from scrapers.fetch_walmart_leaflet import (
    SKIP_HEADINGS,
    WALMART_LEAFLET_URL,
    decode_leaflet_price,
    parse_valid_until,
    parse_walmart_leaflet_pdf,
)
from scrapers.run_weekly import current_sast_run_id

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("dealr.brochures")

STANDARD_ZAR_RE = re.compile(
    r"R\s*([0-9]{1,3}(?:[\s,][0-9]{3})*[.,][0-9]{2}|[0-9]+[.,][0-9]{2})\b",
    re.IGNORECASE,
)
SUPERSCRIPT_ZAR_RE = re.compile(r"R\s*(\d{3,5})\b", re.IGNORECASE)
PACK_HINT_RE = re.compile(
    r"\b(?:\d+\s*[xX×]\s*\d+(?:[.,]\d+)?\s*(?:kg|g|ml|l|lt|ltr)|"
    r"\d+(?:[.,]\d+)?\s*(?:kg|g|ml|l|lt|ltr|pack|pk|pcs?|pieces?|rolls?|['’]s|sheets?|pages?|pg|quire|pocket|cm))\b",
    re.IGNORECASE,
)

DEFAULT_BROCHURE_SOURCES: list[tuple[StoreId, str]] = [
    ("walmart_sa", WALMART_LEAFLET_URL),
]


def _extract_brochure_price(line: str) -> tuple[Optional[float], Optional[re.Match[str]]]:
    std = STANDARD_ZAR_RE.search(line)
    if std:
        val = parse_zar_price(std.group(0))
        if val is not None and 3.0 <= val <= 1500.0:
            return val, std

    sup = SUPERSCRIPT_ZAR_RE.search(line)
    if sup:
        val = decode_leaflet_price(sup.group(1))
        if val is not None and 3.0 <= val <= 1500.0:
            return val, sup

    return None, None


def parse_generic_brochure_pdf(
    pdf_bytes: bytes,
    store_id: StoreId,
    run_id: str,
    source_url: str,
    category_raw: str = "Groceries",
) -> list[PriceSnapshot]:
    """Generic compliant PDF brochure parser emitting validated PriceSnapshot records."""
    if not pdf_bytes or not pdf_bytes.lstrip()[:5].startswith(b"%PDF-"):
        logger.warning("[%s] Invalid PDF payload (missing %%PDF- header) from %s, skipping.", store_id, source_url)
        return []
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        full_text = "\n".join((p.extract_text() or "") for p in reader.pages)
    except (PdfStreamError, PdfReadError) as exc:
        logger.warning("[%s] Unreadable PDF stream from %s (%s), skipping.", store_id, source_url, exc)
        return []
    valid_until = parse_valid_until(full_text)
    fetched_at = now_sast_iso()
    cleaned_url = clean_product_url(source_url)

    snapshots: list[PriceSnapshot] = []
    seen_titles: set[str] = set()

    for page_idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        raw_lines = [line.strip() for line in text.splitlines() if line.strip()]
        lines = [
            ln for ln in raw_lines
            if not any(skip in ln.lower() for skip in SKIP_HEADINGS)
        ]

        buffer: list[str] = []
        for line in lines:
            price_val, price_match = _extract_brochure_price(line)
            if price_val is None or price_match is None:
                buffer.append(line)
                continue

            prefix = line[: price_match.start()].strip()
            if prefix:
                buffer.append(prefix)
            chunk_text = " ".join(buffer).strip()
            buffer = []

            tail = line[price_match.end() :].strip()
            if tail:
                buffer.append(tail)

            if len(chunk_text) < 4:
                continue

            pack_match = PACK_HINT_RE.search(chunk_text)
            if not pack_match:
                continue

            pack_raw = pack_match.group(0).replace("’", "'").strip()
            clean_title = " ".join(chunk_text.split()).strip(" -();")
            if len(clean_title) < 6 or len(clean_title) > 120:
                continue

            dedupe_key = clean_title.lower()
            if dedupe_key in seen_titles:
                continue
            seen_titles.add(dedupe_key)

            qty, measure, _ = parse_pack_size(pack_raw or clean_title)
            if qty <= 0 or not measure:
                continue

            digest = hashlib.sha1(
                f"{run_id}:{store_id}:{page_idx}:{dedupe_key}".encode("utf-8")
            ).hexdigest()[:10]
            snapshots.append(
                PriceSnapshot(
                    snapshot_id=f"{store_id}-pdf-{digest}",
                    run_id=run_id,
                    store_id=store_id,
                    source_url=cleaned_url,
                    sku_or_gtin=None,
                    raw_title=clean_title,
                    brand=None,
                    category_raw=category_raw,
                    pack_size_raw=pack_raw,
                    currency="ZAR",
                    regular_price=price_val,
                    promo_price=price_val,
                    promo_label="Official Brochure Special",
                    promo_valid_until=valid_until,
                    loyalty_program=None,
                    in_stock=True,
                    image_url=None,
                    fetched_at=fetched_at,
                )
            )
    return snapshots


def parse_brochure_pdf(
    pdf_bytes: bytes,
    store_id: StoreId,
    run_id: str,
    source_url: str,
    category_raw: str = "Groceries",
) -> list[PriceSnapshot]:
    """Dispatch PDF bytes to store-specific or generic brochure parser."""
    if store_id == "walmart_sa" and "leaflet.pdf" in source_url.lower():
        return parse_walmart_leaflet_pdf(pdf_bytes, run_id=run_id, source_url=source_url)
    return parse_generic_brochure_pdf(
        pdf_bytes,
        store_id=store_id,
        run_id=run_id,
        source_url=source_url,
        category_raw=category_raw,
    )


def fetch_and_parse_brochure(
    store_id: StoreId,
    url: str,
    run_id: str,
    guard: Optional[RobotsGuard] = None,
    category_raw: str = "Groceries",
    timeout: float = 30.0,
) -> list[PriceSnapshot]:
    """Fetch a brochure PDF strictly obeying robots.txt, redirects, HTTP errors, and anti-bot gates."""
    active_guard = guard or RobotsGuard()
    if not active_guard.can_fetch(url):
        logger.info("[%s] Brochure skipped by robots.txt: %s", store_id, url)
        return []

    active_guard.wait_for_slot(url)
    try:
        response = httpx.get(
            url,
            headers={"User-Agent": DEFAULT_USER_AGENT},
            follow_redirects=True,
            timeout=timeout,
        )
    except httpx.HTTPError as exc:
        logger.warning("[%s] Brochure fetch error on %s: %s", store_id, url, exc)
        return []

    if should_skip_http_status(response.status_code):
        logger.warning("[%s] Brochure HTTP %s on %s, skipping.", store_id, response.status_code, url)
        return []

    final_url = str(response.url) if response.url else url
    if not active_guard.can_fetch_final(final_url):
        logger.warning(
            "[%s] Brochure redirect disallowed by robots.txt: %s -> %s",
            store_id,
            url,
            final_url,
        )
        return []

    content_type = (response.headers.get("content-type") or "").lower()
    if ("pdf" not in content_type and not response.content.lstrip()[:5].startswith(b"%PDF-")) or not response.content.lstrip()[:5].startswith(b"%PDF-"):
        marker = detect_anti_bot(response.text[:8000], response.headers)
        logger.warning(
            "[%s] Brochure response is not a valid PDF (%s, anti_bot=%s) on %s, skipping.",
            store_id,
            content_type or "unknown",
            marker,
            final_url,
        )
        return []

    return parse_brochure_pdf(
        response.content,
        store_id=store_id,
        run_id=run_id,
        source_url=final_url,
        category_raw=category_raw,
    )


def load_compliant_brochure_sources(
    discovery_json: Optional[Path] = None,
    stores_filter: Optional[set[str]] = None,
) -> list[tuple[StoreId, str]]:
    """Resolve compliant product brochure PDFs from defaults and optional discovery summary."""
    sources: list[tuple[StoreId, str]] = []
    seen: set[tuple[str, str]] = set()

    for store_id, url in DEFAULT_BROCHURE_SOURCES:
        if stores_filter and store_id not in stores_filter:
            continue
        if (store_id, url) not in seen:
            seen.add((store_id, url))
            sources.append((store_id, url))

    if discovery_json and discovery_json.exists():
        payload = json.loads(discovery_json.read_text(encoding="utf-8"))
        for retailer in payload.get("retailers", []):
            if retailer.get("decision") != "included":
                continue
            store_id = retailer.get("store_id")
            if not store_id or (stores_filter and store_id not in stores_filter):
                continue
            for pdf_info in retailer.get("discovered_pdfs", []):
                url = pdf_info.get("url")
                if not url or int(pdf_info.get("zar_prices_detected") or 0) <= 0:
                    continue
                if (store_id, url) not in seen:
                    seen.add((store_id, url))
                    sources.append((store_id, url))

    return sources


def main() -> int:
    parser = argparse.ArgumentParser(description="Compliantly fetch and parse retailer brochure PDFs.")
    parser.add_argument("--stores", default="all", help="Comma-separated store IDs or 'all'.")
    parser.add_argument(
        "--discovery-json",
        default="data/discovery/source_discovery_summary.json",
        help="Optional M1 discovery JSON to discover additional compliant product PDFs.",
    )
    parser.add_argument("--pdf", default=None, help="Optional local PDF path for offline parsing.")
    parser.add_argument("--store", default="walmart_sa", help="Store ID when --pdf is provided.")
    parser.add_argument("--url", default=WALMART_LEAFLET_URL, help="Canonical source URL when --pdf is provided.")
    parser.add_argument("--out", default="data/snapshots/brochures.jsonl")
    args = parser.parse_args()

    run_id = current_sast_run_id()
    out_path = Path(args.out)
    if out_path.exists():
        out_path.unlink()

    if args.pdf:
        snaps = parse_brochure_pdf(
            Path(args.pdf).read_bytes(),
            store_id=args.store,
            run_id=run_id,
            source_url=args.url,
        )
        written = write_snapshots_jsonl(snaps, out_path)
        logger.info("[%s] Parsed %d brochure snapshots from %s -> %s", args.store, written, args.pdf, out_path)
        return 0

    stores_filter = (
        None
        if args.stores == "all"
        else {s.strip() for s in args.stores.split(",") if s.strip()}
    )
    discovery_path = Path(args.discovery_json) if args.discovery_json else None
    sources = load_compliant_brochure_sources(discovery_json=discovery_path, stores_filter=stores_filter)

    guard = RobotsGuard()
    all_snaps: list[PriceSnapshot] = []
    for store_id, pdf_url in sources:
        snaps = fetch_and_parse_brochure(store_id=store_id, url=pdf_url, run_id=run_id, guard=guard)
        logger.info("[%s] Brochure %s -> %d snapshots", store_id, pdf_url, len(snaps))
        all_snaps.extend(snaps)

    written = write_snapshots_jsonl(all_snaps, out_path)
    logger.info("Brochures complete: %d total snapshots written to %s", written, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Automated Walmart SA weekly leaflet.pdf parser into validated PriceSnapshot JSONL."""

from __future__ import annotations

import argparse
import hashlib
import io
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx
from pypdf import PdfReader

from contracts.python.models import PriceSnapshot
from scrapers.core.base import now_sast_iso
from scrapers.core.storage import write_snapshots_jsonl
from scrapers.run_weekly import current_sast_run_id

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("dealr.walmart_leaflet")

WALMART_LEAFLET_URL = (
    "https://www.massmart.co.za/content/dam/massmart/documents/"
    "walmart-sa-stores/walmart-catalogue/leaflet.pdf"
)

PACK_RE = re.compile(
    r"\b(?:\d+\s*[xX×]\s*\d+(?:[.,]\d+)?\s*(?:kg|g|ml|l|lt|ltr)|"
    r"\d+(?:[.,]\d+)?\s*(?:kg|g|ml|l|lt|ltr|pack|pk|rolls?|['’]s|s\b))",
    re.IGNORECASE,
)
PRICE_RE = re.compile(r"R\s*(\d+(?:\.\d{2})?)\s*(?:each|per\s+kg|per\s+6-pack|per\s+deal)?", re.IGNORECASE)
VALID_UNTIL_RE = re.compile(
    r"(?:Validity|Prices valid)\s*:?\s*\d{1,2}\s+[A-Za-z]+\s+\d{4}\s*[-–]\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})",
    re.IGNORECASE,
)

SKIP_HEADINGS = (
    "terms and conditions",
    "save money",
    "prices valid",
    "validity:",
    "steelhill_wsnlca",
    "drink responsibly",
    "get it delivered",
    "walmart now delivers",
    "hot kitchen",
    "kitchen electronics",
    "get free delivery",
    "get it now",
    "walmart africa",
    "disclaimer",
)


def parse_valid_until(full_text: str) -> Optional[str]:
    """Extract end date from 'Validity: 22 December 2026 - 25 January 2027'."""
    match = VALID_UNTIL_RE.search(full_text)
    if not match:
        return None
    raw_date = " ".join(match.group(1).split())
    for fmt in ("%d %B %Y", "%d %b %Y"):
        try:
            return datetime.strptime(raw_date, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def decode_leaflet_price(raw_num: str) -> Optional[float]:
    """Decode Walmart PDF prices where cents are superscripted without a decimal point."""
    if "." in raw_num:
        val = float(raw_num)
        return val if 1.0 <= val <= 999.99 else None
    digits = int(raw_num)
    if len(raw_num) in (4, 5):
        # e.g. R2995 -> 29.95, R16995 -> 169.95, R1495 -> 14.95
        val = digits / 100.0
        return round(val, 2) if 5.0 <= val <= 600.0 else None
    if len(raw_num) in (2, 3):
        val = float(digits)
        return round(val, 2) if 5.0 <= val <= 600.0 else None
    return None


def parse_walmart_leaflet_pdf(
    pdf_bytes: bytes,
    run_id: str,
    source_url: str = WALMART_LEAFLET_URL,
) -> list[PriceSnapshot]:
    """Parse grocery and household specials from Walmart SA's weekly leaflet PDF."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    full_text = "\n".join((p.extract_text() or "") for p in reader.pages)
    valid_until = parse_valid_until(full_text)
    fetched_at = now_sast_iso()

    # Pages 1-5 cover groceries, beverages, snacks, household & personal care;
    # later pages are TVs, appliances, and legal terms.
    grocery_pages = reader.pages[: min(5, len(reader.pages))]
    snapshots: list[PriceSnapshot] = []
    seen_titles: set[str] = set()

    for page_idx, page in enumerate(grocery_pages, start=1):
        text = page.extract_text() or ""
        raw_lines = [line.strip() for line in text.splitlines() if line.strip()]
        lines = [
            ln for ln in raw_lines
            if not any(skip in ln.lower() for skip in SKIP_HEADINGS)
        ]

        # Walk lines and collect item chunks ending at a price line (e.g. "R2995 each")
        buffer: list[str] = []
        for line in lines:
            price_matches = list(PRICE_RE.finditer(line))
            if not price_matches:
                buffer.append(line)
                continue

            # Split inline segments when multiple products appear on one extracted line
            prefix = line[: price_matches[0].start()].strip()
            if prefix:
                buffer.append(prefix)

            price_val = decode_leaflet_price(price_matches[0].group(1))
            chunk_text = " ".join(buffer).strip()
            buffer = []

            # Keep trailing text after "each" for the next item
            tail = line[price_matches[0].end() :].strip()
            if tail:
                buffer.append(tail)

            if price_val is None or len(chunk_text) < 4:
                continue

            pack_match = PACK_RE.search(chunk_text)
            if not pack_match:
                continue

            pack_raw = pack_match.group(0).replace("’", "'").strip()
            # Infer uppercase brand token at the end of the chunk (Walmart PDF style: "... 2 L CLOVER")
            after_pack = chunk_text[pack_match.end() :].strip(" -()")
            brand: Optional[str] = None
            if after_pack and len(after_pack) <= 28 and after_pack.upper() == after_pack:
                brand = re.sub(r"(['’])S\b", r"\1s", after_pack.replace("’", "'").title())

            before_pack = chunk_text[: pack_match.start()].strip(" -();")
            before_pack = re.sub(r"^(?:each|pack|per\s+6-pack|per\s+kg|per\s+deal)\b\s*", "", before_pack, flags=re.IGNORECASE)
            before_pack = before_pack.replace(";", "").strip(" -()")
            clean_title = f"{brand} {before_pack} {pack_raw}".strip() if brand else f"{before_pack} {pack_raw}".strip()
            clean_title = " ".join(clean_title.split())
            if len(clean_title) < 6 or len(clean_title) > 110:
                continue

            dedupe_key = clean_title.lower()
            if dedupe_key in seen_titles:
                continue
            seen_titles.add(dedupe_key)

            digest = hashlib.sha1(f"{run_id}:walmart_sa:{page_idx}:{dedupe_key}".encode("utf-8")).hexdigest()[:10]
            snapshots.append(
                PriceSnapshot(
                    snapshot_id=f"walmart_sa-{digest}",
                    run_id=run_id,
                    store_id="walmart_sa",
                    source_url=source_url,
                    sku_or_gtin=None,
                    raw_title=clean_title,
                    brand=brand,
                    category_raw="Groceries",
                    pack_size_raw=pack_raw,
                    currency="ZAR",
                    regular_price=price_val,
                    promo_price=price_val,
                    promo_label="Weekly Leaflet Special",
                    promo_valid_until=valid_until,
                    loyalty_program=None,
                    in_stock=True,
                    image_url=None,
                    fetched_at=fetched_at,
                )
            )

    return snapshots


def fetch_and_parse_walmart_leaflet(
    run_id: str,
    url: str = WALMART_LEAFLET_URL,
) -> list[PriceSnapshot]:
    """Download Walmart SA's official weekly leaflet.pdf and parse PriceSnapshot records."""
    resp = httpx.get(url, follow_redirects=True, timeout=30.0)
    resp.raise_for_status()
    return parse_walmart_leaflet_pdf(resp.content, run_id=run_id, source_url=url)


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch and parse Walmart SA weekly leaflet.pdf.")
    parser.add_argument("--url", default=WALMART_LEAFLET_URL)
    parser.add_argument("--pdf", default=None, help="Optional local PDF path instead of downloading.")
    parser.add_argument("--out", default="data/snapshots/walmart_leaflet.jsonl")
    args = parser.parse_args()

    run_id = current_sast_run_id()
    if args.pdf:
        snaps = parse_walmart_leaflet_pdf(Path(args.pdf).read_bytes(), run_id=run_id, source_url=args.url)
    else:
        snaps = fetch_and_parse_walmart_leaflet(run_id=run_id, url=args.url)

    out_path = Path(args.out)
    if out_path.exists():
        out_path.unlink()
    written = write_snapshots_jsonl(snaps, out_path)
    logger.info("[walmart_sa] Parsed %d leaflet snapshots -> %s", written, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

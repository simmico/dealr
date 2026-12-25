"""Parse weekly supermarket and pharmacy PDF leaflets from Google Drive into PriceSnapshots.

Supports graphic-heavy flyers via the Gemini API (`google-genai` Interactions API,
default model `gemini-helium`) using `GEMINI_API_KEY` from environment/Colab Secrets,
with a clean `pypdf` text extraction fallback when no API key is set.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Optional

from pypdf import PdfReader

from contracts.python.models import (
    STORE_DISPLAY_NAMES,
    LoyaltyProgram,
    PriceSnapshot,
    StoreId,
)
from scrapers.core.base import now_sast_iso
from scrapers.core.parsing import parse_multibuy_deal, parse_zar_price
from scrapers.core.storage import write_snapshots_jsonl
from scrapers.run_weekly import current_sast_run_id

logger = logging.getLogger(__name__)

AUTO_FETCHED_STORES: tuple[str, ...] = (
    "Woolworths",
    "SPAR",
    "Walmart SA (leaflet PDF)",
    "Dis-Chem (Personal Care)",
    "Waltons (Back to School)",
    "West Pack Lifestyle (Back to School)",
    "The Crazy Store (Back to School)",
    "Stationery Online (Back to School)",
)

MANUAL_LEAFLET_STORES: tuple[StoreId, ...] = (
    "checkers",
    "picknpay",
    "makro",
    "spar",
    "clicks",
    "dischem",
)

STORE_SPECIALS_URLS: dict[str, str] = {
    "checkers": "https://www.checkers.co.za/specials",
    "picknpay": "https://www.pnp.co.za/specials",
    "makro": "https://www.makro.co.za/specials",
    "spar": "https://www.spar.co.za/national-specials",
    "clicks": "https://clicks.co.za/promotions",
    "dischem": "https://www.dischem.co.za/promotions",
}

DEFAULT_LOYALTY_BY_STORE: dict[str, LoyaltyProgram] = {
    "checkers": "Xtra Savings",
    "picknpay": "Smart Shopper",
    "makro": "mCard",
    "clicks": "ClubCard",
    "dischem": "Benefit",
}

_FILENAME_TOKENS: tuple[tuple[str, StoreId], ...] = (
    ("dis-chem", "dischem"),
    ("dischem", "dischem"),
    ("picknpay", "picknpay"),
    ("pick-n-pay", "picknpay"),
    ("pick_n_pay", "picknpay"),
    ("pnp", "picknpay"),
    ("checkers", "checkers"),
    ("sixty60", "checkers"),
    ("makro", "makro"),
    ("spar", "spar"),
    ("clicks", "clicks"),
)

_LOYALTY_ALIASES: dict[str, LoyaltyProgram] = {
    "wrewards": "WRewards",
    "xtra savings": "Xtra Savings",
    "xtrasavings": "Xtra Savings",
    "smart shopper": "Smart Shopper",
    "smartshopper": "Smart Shopper",
    "mcard": "mCard",
    "m card": "mCard",
    "clubcard": "ClubCard",
    "club card": "ClubCard",
    "benefit": "Benefit",
    "dis-chem benefit": "Benefit",
    "dischem benefit": "Benefit",
}

_DEAL_LIST_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "deals": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "raw_title": {"type": "string"},
                    "brand": {"type": "string"},
                    "pack_size_raw": {"type": "string"},
                    "regular_price": {"type": ["number", "null"]},
                    "promo_price": {"type": ["number", "null"]},
                    "promo_label": {"type": ["string", "null"]},
                    "promo_valid_until": {"type": ["string", "null"]},
                    "loyalty_program": {"type": ["string", "null"]},
                    "multibuy_qty": {"type": ["integer", "null"]},
                    "multibuy_total_zar": {"type": ["number", "null"]},
                },
                "required": ["raw_title"],
            },
        }
    },
    "required": ["deals"],
}

_GEMINI_EXTRACTION_PROMPT = """Extract every grocery, household, beverage, lunchbox, or personal-care product deal shown in this South African retail leaflet PDF.

Return JSON matching the schema with a `deals` array. For each product deal:
- `raw_title`: exact product title including flavour/type and pack size if printed (e.g. "Simba Creamy Cheese Chips 120g", "Pantene Pro-V Shampoo 400ml").
- `brand`: brand name (e.g. "Simba", "Clover", "Coca-Cola", "Colgate", "Pantene", "Dove").
- `pack_size_raw`: pack size (e.g. "2L", "6 x 1L", "400g", "120g", "18 pack", "400ml").
- `regular_price`: normal/single ZAR price as a number (no "R" prefix).
- `promo_price`: discounted single-unit ZAR price as a number if different from `regular_price`, else null.
- `promo_label`: exact promo badge text such as "3 for R46", "2 for R50", "3 for 2", "Xtra Savings deal", "ClubCard special", or null.
- `promo_valid_until`: validity end date as "YYYY-MM-DD" if printed on the leaflet, else null.
- `loyalty_program`: one of "Xtra Savings", "Smart Shopper", "mCard", "ClubCard", "Benefit", or null.
- `multibuy_qty`: integer quantity for multi-buy deals (e.g. 3 for "3 for R46" or "3 for 2"), else null.
- `multibuy_total_zar`: total ZAR price for that bundle (e.g. 46.0 for "3 for R46"; for "3 for 2" leave null or compute 2 * single price), else null.

Do not invent prices or products not visible in the PDF. Skip store banners, Ts&Cs, and contact footers."""


def infer_store_id_from_filename(filename: str) -> Optional[StoreId]:
    """Map a leaflet PDF filename (e.g. 'checkers.pdf', 'pnp_dec.pdf', 'dis-chem.pdf') to StoreId."""
    stem = Path(filename).stem.lower().strip()
    for token, store_id in _FILENAME_TOKENS:
        if stem == token or re.search(rf"(^|[^a-z0-9]){re.escape(token)}([^a-z0-9]|$)", stem):
            return store_id
    return None


def scan_drive_leaflets(leaflets_dir: Path) -> tuple[dict[StoreId, list[Path]], list[StoreId]]:
    """Scan leaflets_dir for PDFs mapped to MANUAL_LEAFLET_STORES and report missing stores."""
    found: dict[StoreId, list[Path]] = {}
    if leaflets_dir.exists() and leaflets_dir.is_dir():
        for pdf_path in sorted(leaflets_dir.glob("*.pdf")):
            store_id = infer_store_id_from_filename(pdf_path.name)
            if store_id and store_id in MANUAL_LEAFLET_STORES:
                found.setdefault(store_id, []).append(pdf_path)
    missing = [s for s in MANUAL_LEAFLET_STORES if s not in found]
    return found, missing


def format_leaflet_status_report(
    leaflets_dir: Path,
) -> tuple[str, dict[StoreId, list[Path]], list[StoreId]]:
    """Build a human-readable weekly checklist of auto-fetched, found, and missing leaflet stores."""
    found, missing = scan_drive_leaflets(leaflets_dir)
    lines: list[str] = [
        "=== DEALR WEEKLY SOURCE & LEAFLET CHECKLIST ===",
        f"Drive leaflets folder: {leaflets_dir}",
        "",
        "AUTO-FETCHED BY COLAB:",
    ]
    for label in AUTO_FETCHED_STORES:
        lines.append(f"  [AUTO] {label}")

    lines.append("")
    lines.append("MANUAL WEEKLY PDF DROP-IN (Dealr/leaflets/):")
    if found:
        for store_id in MANUAL_LEAFLET_STORES:
            if store_id in found:
                names = ", ".join(p.name for p in found[store_id])
                lines.append(f"  [FOUND] {STORE_DISPLAY_NAMES[store_id]} ({names})")
    if missing:
        for store_id in missing:
            lines.append(
                f"  [MISSING] {STORE_DISPLAY_NAMES[store_id]} -> drop '{store_id}.pdf' into Dealr/leaflets/"
            )
    else:
        lines.append("  All 6 manual weekly leaflet PDFs are present.")

    lines.append("===============================================")
    return "\n".join(lines), found, missing


def _normalize_loyalty(raw: Optional[str], store_id: StoreId) -> Optional[LoyaltyProgram]:
    if not raw:
        return None
    cleaned = raw.strip().lower()
    if cleaned in _LOYALTY_ALIASES:
        return _LOYALTY_ALIASES[cleaned]
    for key, val in _LOYALTY_ALIASES.items():
        if key in cleaned:
            return val
    if "card" in cleaned or "savings" in cleaned or "benefit" in cleaned or "shopper" in cleaned:
        return DEFAULT_LOYALTY_BY_STORE.get(store_id)
    return None


def extract_deals_with_gemini(
    pdf_path: Path,
    store_id: StoreId,
    api_key: str,
    model: str = "gemini-helium",
) -> list[dict[str, Any]]:
    """Extract structured deals from a PDF flyer using Gemini (`google-genai` Interactions API)."""
    from google import genai  # Lazy import so unit tests/text fallback work without SDK installed

    pdf_bytes = pdf_path.read_bytes()
    pdf_b64 = base64.b64encode(pdf_bytes).decode("utf-8")

    client = genai.Client(api_key=api_key)
    interaction = client.interactions.create(
        model=model,
        input=[
            {"type": "document", "mime_type": "application/pdf", "data": pdf_b64},
            {
                "type": "text",
                "text": (
                    f"Retailer: {STORE_DISPLAY_NAMES[store_id]} (store_id='{store_id}').\n"
                    f"{_GEMINI_EXTRACTION_PROMPT}"
                ),
            },
        ],
        response_format=_DEAL_LIST_SCHEMA,
    )
    text = (interaction.output_text or "").strip()
    if not text:
        return []
    payload = json.loads(text)
    deals = payload.get("deals", [])
    return deals if isinstance(deals, list) else []


def extract_deals_from_pdf_text(pdf_path: Path, store_id: StoreId) -> list[dict[str, Any]]:
    """Lightweight `pypdf` text fallback for text-based PDFs when GEMINI_API_KEY is not set."""
    reader = PdfReader(str(pdf_path))
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]

    price_re = re.compile(r"R\s*\d{1,4}(?:[.,]\d{1,2})?", re.IGNORECASE)
    deals: list[dict[str, Any]] = []
    for idx, line in enumerate(lines):
        if not price_re.search(line):
            continue
        price = parse_zar_price(line)
        if price is None or price < 3.0 or price > 1500.0:
            continue
        title = price_re.sub("", line).strip(" -:|,")
        if len(title) < 4 and idx > 0:
            title = lines[idx - 1].strip(" -:|,")
        if len(title) < 4:
            continue
        mb_qty, mb_total, _ = parse_multibuy_deal(line, single_price_zar=price)
        deals.append(
            {
                "raw_title": title,
                "brand": None,
                "pack_size_raw": title,
                "regular_price": price,
                "promo_price": None,
                "promo_label": line if mb_qty else f"{STORE_DISPLAY_NAMES[store_id]} leaflet",
                "promo_valid_until": None,
                "loyalty_program": None,
                "multibuy_qty": mb_qty,
                "multibuy_total_zar": mb_total,
            }
        )
    return deals


def normalize_extracted_deal(
    deal: dict[str, Any],
    store_id: StoreId,
    run_id: str,
    fetched_at: Optional[str] = None,
    idx: int = 1,
) -> Optional[PriceSnapshot]:
    """Validate and convert an extracted leaflet deal dict into a PriceSnapshot."""
    title = str(deal.get("raw_title") or "").strip()
    if not title:
        return None

    regular = parse_zar_price(deal.get("regular_price"))
    promo = parse_zar_price(deal.get("promo_price"))
    if (regular is None or regular <= 0) and (promo is not None and promo > 0):
        regular = promo
        promo = None
    if regular is None or regular < 3.0 or regular > 1500.0:
        return None
    if promo is not None and (promo < 3.0 or promo > regular):
        promo = None

    effective = promo if promo is not None else regular
    promo_label = str(deal.get("promo_label") or "").strip() or None
    mb_qty_raw = deal.get("multibuy_qty")
    mb_total_raw = parse_zar_price(deal.get("multibuy_total_zar"))
    mb_qty: Optional[int] = int(mb_qty_raw) if isinstance(mb_qty_raw, (int, float)) and int(mb_qty_raw) >= 2 else None
    mb_total: Optional[float] = mb_total_raw if mb_total_raw and mb_total_raw > 0 else None
    mb_unit: Optional[float] = None

    if mb_qty is not None and mb_total is not None:
        mb_unit = round(mb_total / mb_qty, 2)
        if mb_unit >= effective:
            mb_qty, mb_total, mb_unit = None, None, None
    else:
        parsed_qty, parsed_total, parsed_unit = parse_multibuy_deal(
            promo_label or title,
            single_price_zar=effective,
        )
        if parsed_qty and parsed_total and parsed_unit and parsed_unit < effective:
            mb_qty, mb_total, mb_unit = parsed_qty, parsed_total, parsed_unit

    loyalty = _normalize_loyalty(deal.get("loyalty_program"), store_id)
    valid_until = str(deal.get("promo_valid_until") or "").strip() or None
    if valid_until and not re.match(r"^\d{4}-\d{2}-\d{2}", valid_until):
        valid_until = None

    brand_raw = str(deal.get("brand") or "").strip() or None
    pack_size_raw = str(deal.get("pack_size_raw") or "").strip() or title
    category_raw = "Personal Care" if store_id in ("clicks", "dischem") else "Groceries"
    ts = fetched_at or now_sast_iso()
    digest = hashlib.sha1(f"{run_id}:{store_id}:{idx}:{title}:{regular}".encode("utf-8")).hexdigest()[:10]

    return PriceSnapshot(
        snapshot_id=f"drv-{store_id}-{digest}",
        run_id=run_id,
        store_id=store_id,
        source_url=STORE_SPECIALS_URLS[store_id],
        raw_title=title,
        brand=brand_raw,
        category_raw=category_raw,
        pack_size_raw=pack_size_raw,
        currency="ZAR",
        regular_price=round(regular, 2),
        promo_price=round(promo, 2) if promo is not None else None,
        promo_label=promo_label,
        promo_valid_until=valid_until[:10] if valid_until else None,
        multibuy_qty=mb_qty,
        multibuy_total_zar=round(mb_total, 2) if mb_total is not None else None,
        multibuy_unit_zar=round(mb_unit, 2) if mb_unit is not None else None,
        loyalty_program=loyalty,
        in_stock=True,
        fetched_at=ts,
    )


def parse_drive_leaflets_dir(
    leaflets_dir: Path,
    run_id: str,
    api_key: Optional[str] = None,
    model: str = "gemini-helium",
) -> list[PriceSnapshot]:
    """Scan Drive leaflets folder, print reminder report, and parse all found PDFs."""
    report, found, _ = format_leaflet_status_report(leaflets_dir)
    print(report)

    if not found:
        return []

    snapshots: list[PriceSnapshot] = []
    fetched_at = now_sast_iso()
    use_gemini = bool(api_key and api_key.strip())
    if not use_gemini:
        logger.warning(
            "GEMINI_API_KEY not set; using pypdf text extraction fallback. "
            "Set GEMINI_API_KEY in Colab Secrets for graphic-heavy flyers."
        )

    for store_id, paths in found.items():
        for pdf_path in paths:
            try:
                if use_gemini:
                    raw_deals = extract_deals_with_gemini(pdf_path, store_id, api_key=api_key.strip(), model=model)
                else:
                    raw_deals = extract_deals_from_pdf_text(pdf_path, store_id)
            except Exception as exc:
                logger.warning("[%s] Failed to parse %s: %s", store_id, pdf_path.name, exc)
                continue

            store_snaps: list[PriceSnapshot] = []
            for idx, deal in enumerate(raw_deals, start=1):
                snap = normalize_extracted_deal(
                    deal,
                    store_id=store_id,
                    run_id=run_id,
                    fetched_at=fetched_at,
                    idx=idx,
                )
                if snap is not None:
                    store_snaps.append(snap)
            print(f"  Parsed {len(store_snaps)} valid snapshots from {pdf_path.name} ({STORE_DISPLAY_NAMES[store_id]})")
            snapshots.extend(store_snaps)

    return snapshots


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Parse weekly PDF leaflets from Google Drive into Dealr snapshots.")
    parser.add_argument(
        "--leaflets-dir",
        default="/content/drive/MyDrive/Dealr/leaflets",
        help="Folder containing manual weekly retailer leaflet PDFs.",
    )
    parser.add_argument("--out", required=True, help="Output JSONL path.")
    parser.add_argument("--run-id", default=None, help="Run identifier (defaults to current SAST ISO week).")
    parser.add_argument("--model", default="gemini-helium", help="Gemini model ID for multimodal PDF parsing.")
    args = parser.parse_args(argv)

    run_id = args.run_id or current_sast_run_id()
    api_key = os.environ.get("GEMINI_API_KEY", "")
    snaps = parse_drive_leaflets_dir(
        leaflets_dir=Path(args.leaflets_dir),
        run_id=run_id,
        api_key=api_key,
        model=args.model,
    )
    out_path = Path(args.out)
    written = write_snapshots_jsonl(snaps, out_path)
    print(f"Drive leaflets complete: {written} snapshots written to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

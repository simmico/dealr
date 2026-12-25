"""Unit tests for Google Drive leaflet PDF parser, Clicks/Dis-Chem, and 3-for-2 multi-buys."""

from __future__ import annotations

import json
from pathlib import Path

from contracts.python.models import STORE_DISPLAY_NAMES
from pipeline.matching import build_canonical_products
from scrapers.core.parsing import parse_multibuy_deal
from scrapers.parse_drive_leaflets import (
    format_leaflet_status_report,
    infer_store_id_from_filename,
    normalize_extracted_deal,
)


def test_infer_store_id_from_filename() -> None:
    assert infer_store_id_from_filename("checkers.pdf") == "checkers"
    assert infer_store_id_from_filename("checkers_dec_2026.pdf") == "checkers"
    assert infer_store_id_from_filename("picknpay.pdf") == "picknpay"
    assert infer_store_id_from_filename("pnp_specials.pdf") == "picknpay"
    assert infer_store_id_from_filename("makro.pdf") == "makro"
    assert infer_store_id_from_filename("spar.pdf") == "spar"
    assert infer_store_id_from_filename("clicks.pdf") == "clicks"
    assert infer_store_id_from_filename("dischem.pdf") == "dischem"
    assert infer_store_id_from_filename("dis-chem_flyer.pdf") == "dischem"
    assert infer_store_id_from_filename("random_brochure.pdf") is None


def test_format_leaflet_status_report_shows_found_and_missing(tmp_path: Path) -> None:
    (tmp_path / "checkers.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "dis-chem_flyer.pdf").write_bytes(b"%PDF-1.4")

    report, found, missing = format_leaflet_status_report(tmp_path)
    assert "AUTO-FETCHED BY COLAB:" in report
    assert "Walmart SA" in report
    assert "[FOUND] Checkers (checkers.pdf)" in report
    assert "[FOUND] Dis-Chem (dis-chem_flyer.pdf)" in report
    assert "[MISSING] Pick n Pay" in report
    assert "[MISSING] Makro" in report
    assert "[MISSING] SPAR" in report
    assert "[MISSING] Clicks" in report
    assert set(found.keys()) == {"checkers", "dischem"}
    assert set(missing) == {"picknpay", "makro", "spar", "clicks"}


def test_parse_multibuy_deal_supports_three_for_two() -> None:
    assert parse_multibuy_deal("3 for 2", single_price_zar=60.0) == (3, 120.0, 40.0)
    assert parse_multibuy_deal("Buy 2 pay for 1", single_price_zar=50.0) == (2, 50.0, 25.0)
    # Must not mistake pack size like "3 for 200ml" as a 3-for-2 deal
    assert parse_multibuy_deal("3 for 200ml", single_price_zar=60.0) == (None, None, None)


def test_clicks_and_dischem_personal_care_strict_guardrails() -> None:
    assert STORE_DISPLAY_NAMES["clicks"] == "Clicks"
    assert STORE_DISPLAY_NAMES["dischem"] == "Dis-Chem"

    essentials = json.loads(Path("contracts/daily_essentials.json").read_text(encoding="utf-8"))
    snaps = [
        normalize_extracted_deal(
            {
                "raw_title": "Pantene Pro-V Repair Shampoo 400ml",
                "brand": "Pantene",
                "pack_size_raw": "400ml",
                "regular_price": 79.99,
                "promo_price": 69.99,
                "promo_label": "3 for 2",
                "loyalty_program": "ClubCard",
                "promo_valid_until": "2026-12-31",
            },
            store_id="clicks",
            run_id="2026-W52",
            idx=1,
        ),
        normalize_extracted_deal(
            {
                "raw_title": "Head & Shoulders Classic Shampoo 400ml",
                "brand": "Head & Shoulders",
                "pack_size_raw": "400ml",
                "regular_price": 84.99,
                "promo_price": 74.99,
                "promo_label": "Benefit special",
                "loyalty_program": "Benefit",
            },
            store_id="dischem",
            run_id="2026-W52",
            idx=2,
        ),
        # Should be rejected because Clicks is strictly personal-care only
        normalize_extracted_deal(
            {
                "raw_title": "Simba Creamy Cheese Chips 120g",
                "brand": "Simba",
                "pack_size_raw": "120g",
                "regular_price": 22.99,
            },
            store_id="clicks",
            run_id="2026-W52",
            idx=3,
        ),
    ]
    valid_snaps = [s for s in snaps if s is not None]
    assert len(valid_snaps) == 3

    products, _ = build_canonical_products(valid_snaps, curated_staples=essentials, curated_only=True)
    slugs = {p.slug for p in products}
    assert slugs == {"shampoo-conditioner"}
    assert "chips" not in slugs

    shampoo = products[0]
    offers = [o for v in shampoo.variants for o in v.offers]
    clicks_offer = next(o for o in offers if o.store_id == "clicks")
    dischem_offer = next(o for o in offers if o.store_id == "dischem")

    assert clicks_offer.loyalty_program == "ClubCard"
    assert clicks_offer.multibuy_qty == 3
    assert clicks_offer.multibuy_total_zar == 139.98
    assert clicks_offer.multibuy_unit_zar == 46.66
    assert dischem_offer.loyalty_program == "Benefit"

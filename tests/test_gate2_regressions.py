"""Gate 2 critic regression tests reproducing verified parsing and compliance edge-case bugs."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from scrapers import fetch_walmart_leaflet as walmart_mod
from scrapers.core.compliance import RobotsGuard
from scrapers.core.parsing import parse_pack_size, parse_zar_price


class _FakeResp:
    def __init__(self, url: str, status_code: int = 200, text: str = "", headers: dict[str, str] | None = None) -> None:
        self.url = url
        self.status_code = status_code
        self.text = text
        self.content = text.encode("utf-8")
        self.headers = headers or {}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=httpx.Request("GET", self.url), response=httpx.Response(self.status_code))


def test_a4_pocket_file_does_not_parse_as_4_pocket() -> None:
    """Real session_2026-W52-colab item: 'A4 POCKET' must not match '4 pocket'."""
    qty, measure, display = parse_pack_size("BUTTERFLY A4 POCKET FILE 20PG")
    assert (qty, measure, display) == (20.0, "each", "20 pages")


def test_decimal_cm_does_not_parse_fractional_digit_as_cm() -> None:
    """Real session_2026-W52-colab items: '13.4cm' must not strip '13.' and parse as '4 cm'."""
    qty, measure, display = parse_pack_size("Waltons Primeline Orange Handle Scissors, 13.4cm")
    assert measure == "each"
    assert qty != 4.0
    assert display != "4 cm"


def test_parse_zar_price_does_not_truncate_four_digit_unformatted_prices() -> None:
    """ZAR_PRICE_RE must not match '129' out of '1299' or '2' out of '2 for R50'."""
    assert parse_zar_price("R1299") == 1299.0
    assert parse_zar_price("1299") == 1299.0
    assert parse_zar_price("R-10.00") is None


def test_walmart_leaflet_skips_http_200_html_antibot_response(monkeypatch: pytest.MonkeyPatch) -> None:
    """fetch_and_parse_walmart_leaflet must skip non-PDF HTTP 200 HTML responses without crashing."""

    def fake_get(url: str, **kwargs: Any) -> _FakeResp:
        if url.endswith("/robots.txt"):
            return _FakeResp(url=url, status_code=200, text="User-agent: *\nAllow: /\n")
        return _FakeResp(
            url=url,
            status_code=200,
            text="<html><body>Just a moment...</body></html>",
            headers={"content-type": "text/html"},
        )

    monkeypatch.setattr(httpx, "get", fake_get)
    guard = RobotsGuard(min_delay_seconds=0.0)
    snaps = walmart_mod.fetch_and_parse_walmart_leaflet(run_id="2026-W52", guard=guard)
    assert snaps == []


def test_parse_multibuy_deal_extracts_qty_total_and_unit() -> None:
    from scrapers.core.parsing import parse_multibuy_deal

    assert parse_multibuy_deal("3 for R46") == (3, 46.0, 15.33)
    assert parse_multibuy_deal("Buy 2 for R50.00") == (2, 50.0, 25.0)
    assert parse_multibuy_deal("3 @ R46.50") == (3, 46.5, 15.5)
    assert parse_multibuy_deal("Regular price R22.99") == (None, None, None)


def test_strict_allowed_brands_rejects_unlisted_brand_and_prevents_other() -> None:
    from contracts.python.models import PriceSnapshot
    from pipeline.matching import build_canonical_products

    curated = [
        {
            "slug": "chips",
            "title": "Chips",
            "category": "pantry",
            "sources": ["picknpay", "woolworths"],
            "allowed_brands": [
                {"name": "Simba", "aliases": ["simba", "nik naks"], "partner_feed": None},
                {"name": "Doritos", "aliases": ["doritos"], "partner_feed": None},
            ],
            "match_keywords": ["chips", "simba", "doritos"],
            "exclude_keywords": ["frozen"],
            "allowed_units": ["g"],
            "min_qty_base": 80,
            "max_qty_base": 300,
        }
    ]
    snaps = [
        PriceSnapshot(
            snapshot_id="s-simba",
            run_id="2026-W52",
            store_id="picknpay",
            source_url="https://www.pnp.co.za/simba-120g",
            raw_title="Simba Creamy Cheese Flavoured Potato Chips 120g",
            regular_price=22.99,
            promo_label="3 for R46",
            fetched_at="2026-12-25T10:00:00+02:00",
        ),
        PriceSnapshot(
            snapshot_id="s-doritos",
            run_id="2026-W52",
            store_id="picknpay",
            source_url="https://www.pnp.co.za/doritos-145g",
            raw_title="Doritos Sweet Chilli Corn Chips 145g",
            regular_price=24.99,
            fetched_at="2026-12-25T10:00:00+02:00",
        ),
        PriceSnapshot(
            snapshot_id="s-unknown",
            run_id="2026-W52",
            store_id="picknpay",
            source_url="https://www.pnp.co.za/mystery-chips-120g",
            raw_title="Mystery Crunch Potato Chips 120g",
            regular_price=18.99,
            fetched_at="2026-12-25T10:00:00+02:00",
        ),
    ]
    products, _ = build_canonical_products(snaps, curated_staples=curated, curated_only=True)
    assert len(products) == 1
    offers = [o for v in products[0].variants for o in v.offers]
    brands = {o.brand for o in offers}
    assert brands == {"Simba", "Doritos"}
    assert "Other" not in brands

    simba_offer = next(o for o in offers if o.brand == "Simba")
    assert simba_offer.multibuy_qty == 3
    assert simba_offer.multibuy_total_zar == 46.0
    assert simba_offer.multibuy_unit_zar == 15.33


def test_per_product_sources_excludes_woolworths_from_back_to_school() -> None:
    import json
    from pathlib import Path
    from contracts.python.models import PriceSnapshot
    from pipeline.matching import build_canonical_products

    spotlight = json.loads(Path("contracts/active_spotlight.json").read_text(encoding="utf-8"))
    snaps = [
        PriceSnapshot(
            snapshot_id="s-ww-ruler",
            run_id="2026-W52",
            store_id="woolworths",
            source_url="https://www.woolworths.co.za/prod/bic-ruler-30cm",
            raw_title="BIC 30cm Ruler",
            brand="BIC",
            regular_price=19.99,
            fetched_at="2026-12-25T10:00:00+02:00",
        ),
        PriceSnapshot(
            snapshot_id="s-waltons-ruler",
            run_id="2026-W52",
            store_id="waltons",
            source_url="https://www.waltons.co.za/bic-ruler-30cm",
            raw_title="BIC 30cm Clear Ruler",
            brand="BIC",
            regular_price=12.99,
            fetched_at="2026-12-25T10:00:00+02:00",
        ),
    ]
    products, _ = build_canonical_products(
        snaps,
        curated_staples=spotlight["curated_families"],
        curated_only=True,
    )
    assert len(products) == 1
    stores = {o.store_id for v in products[0].variants for o in v.offers}
    assert stores == {"waltons"}


def test_qa_report_flags_missing_or_other_brand_when_strict() -> None:
    from contracts.python.models import CanonicalProduct, ProductVariant, StoreOffer
    from pipeline.qa import generate_qa_report

    prod = CanonicalProduct(
        product_id="prod-1",
        slug="chips",
        title="Chips",
        category="pantry",
        best_price_zar=20.0,
        highest_price_zar=20.0,
        max_savings_zar=0.0,
        store_count=1,
        variant_count=1,
        updated_at="2026-12-25T10:00:00+02:00",
        variants=[
            ProductVariant(
                variant_id="var-120-g",
                pack_size_display="120 g",
                unit_quantity=120.0,
                unit_measure="g",
                best_price_zar=20.0,
                highest_price_zar=20.0,
                max_savings_zar=0.0,
                store_count=1,
                offers=[
                    StoreOffer(
                        offer_id="off-1",
                        store_id="picknpay",
                        store_name="Pick n Pay",
                        product_url="https://www.pnp.co.za/chips",
                        raw_title="Chips 120g",
                        brand="Other",
                        regular_price_zar=20.0,
                        effective_price_zar=20.0,
                        unit_price_zar=166.67,
                        unit_price_label="R166.67 / kg",
                        last_verified_at="2026-12-25T10:00:00+02:00",
                    )
                ],
            )
        ],
    )
    qa = generate_qa_report([prod], [], check_strict_brands=True)
    assert any("unapproved brand" in a.lower() for a in qa.anomalies)


def test_match_allowed_brand_resolves_national_brands_sold_at_woolworths() -> None:
    from pipeline.normalize import match_allowed_brand

    allowed = [
        {"name": "Baby Soft", "aliases": ["baby soft"], "partner_feed": None},
        {"name": "Twinsaver", "aliases": ["twinsaver"], "partner_feed": None},
        {"name": "Woolworths", "aliases": ["woolworths", "woolies", "ww"], "partner_feed": None},
    ]
    assert (
        match_allowed_brand(
            "Baby Soft Fresh White Two Ply Toilet Paper 18 pk",
            "Woolworths",
            "woolworths",
            allowed,
        )
        == "Baby Soft"
    )
    assert (
        match_allowed_brand(
            "Bulk Super Soft 2 Ply Toilet Paper 18 pk",
            "Woolworths",
            "woolworths",
            allowed,
        )
        == "Woolworths"
    )

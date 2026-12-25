"""Deterministic offline tests for compliance guards, brochure PDFs, store parsers, and matching rules."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from contracts.python.models import PriceSnapshot
from pipeline.matching import build_canonical_products
from scrapers import fetch_brochures as brochures_mod
from scrapers import fetch_walmart_leaflet as walmart_mod
from scrapers.adapters.stores import (
    CrazyStoreAdapter,
    SparAdapter,
    StationeryOnlineAdapter,
    WaltonsAdapter,
    WestPackAdapter,
    WoolworthsAdapter,
)
from scrapers.core import browser as browser_mod
from scrapers.core.compliance import (
    RobotsGuard,
    detect_anti_bot,
    should_skip_http_status,
)
from scrapers.core.parsing import compute_unit_price, parse_pack_size
from scrapers.run_spotlight import is_off_topic_snapshot, load_active_spotlight

REPO_ROOT = Path(__file__).resolve().parent.parent


def _build_minimal_pdf(text_lines: list[str]) -> bytes:
    """Construct a valid single-page uncompressed PDF containing the given text lines."""
    escaped = []
    for line in text_lines:
        safe = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        escaped.append(f"({safe}) Tj T*")
    stream_body = "BT /F1 12 Tf 72 720 Td 16 TL\n" + "\n".join(escaped) + "\nET"
    stream_bytes = stream_body.encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        ),
    ]

    buf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buf))
        buf.extend(obj)

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(buf)


class _FakeResponse:
    def __init__(
        self,
        url: str,
        status_code: int = 200,
        text: str = "",
        content: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.url = url
        self.status_code = status_code
        self.text = text
        self.content = content if content is not None else text.encode("utf-8")
        self.headers = headers or {}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            req = httpx.Request("GET", self.url)
            resp = httpx.Response(self.status_code, request=req)
            raise httpx.HTTPStatusError(f"HTTP {self.status_code}", request=req, response=resp)


# ---------------------------------------------------------------------------
# 1. Compliance: RobotsGuard, redirects, HTTP status skipping, anti-bot
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [
        (200, False),
        (201, False),
        (301, False),
        (410, False),
        (401, True),
        (403, True),
        (404, True),
        (429, True),
        (500, True),
        (502, True),
        (503, True),
        (599, True),
    ],
)
def test_should_skip_http_status(status_code: int, expected: bool) -> None:
    assert should_skip_http_status(status_code) is expected


def test_detect_anti_bot_headers_and_body() -> None:
    assert detect_anti_bot("<html><body>Normal specials page</body></html>", {"content-type": "text/html"}) is None
    assert (
        detect_anti_bot("<html></html>", {"CF-Mitigated": "challenge"})
        == "header:cf-mitigated=challenge"
    )
    assert (
        detect_anti_bot("<html></html>", {"X-DataDome": "protected"})
        == "header:datadome"
    )
    assert (
        detect_anti_bot("<div>Please verify you are human to continue</div>")
        == "verify you are human"
    )
    assert (
        detect_anti_bot("<div class='cf-turnstile'></div>")
        == "cf-turnstile"
    )


def test_robots_guard_statuses_and_http_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def make_guard_for(status_or_exc: int | Exception, body: str = "") -> RobotsGuard:
        def fake_get(url: str, **kwargs: Any) -> _FakeResponse:
            if isinstance(status_or_exc, Exception):
                raise status_or_exc
            return _FakeResponse(url=url, status_code=status_or_exc, text=body)

        monkeypatch.setattr(httpx, "get", fake_get)
        return RobotsGuard(min_delay_seconds=0.0)

    # 200 OK parses Disallow and Sitemap directives
    g_200 = make_guard_for(
        200,
        "User-agent: *\nDisallow: /cat\nSitemap: https://example.co.za/sitemap.xml\n",
    )
    assert g_200.can_fetch("https://example.co.za/browse/milk") is True
    assert g_200.can_fetch("https://example.co.za/cat?Ntt=butter") is False
    info_200 = g_200.get_robots_info("https://example.co.za")
    assert info_200["http_status"] == 200
    assert info_200["disallow_all"] is False
    assert info_200["sitemaps"] == ["https://example.co.za/sitemap.xml"]

    # 404 / 410 -> allow_all per RFC 9309
    for code in (404, 410):
        g_absent = make_guard_for(code)
        assert g_absent.can_fetch("https://absent.co.za/anything") is True
        info = g_absent.get_robots_info("https://absent.co.za")
        assert info["allow_all"] is True
        assert info["disallow_all"] is False

    # 401, 403, 429, 500, 503 -> fail-closed disallow_all
    for code in (401, 403, 429, 500, 503):
        g_closed = make_guard_for(code)
        assert g_closed.can_fetch("https://blocked.co.za/specials") is False
        info = g_closed.get_robots_info("https://blocked.co.za")
        assert info["http_status"] == code
        assert info["disallow_all"] is True
        assert info["allow_all"] is False

    # httpx.HTTPError -> fail-closed disallow_all
    g_err = make_guard_for(httpx.ConnectTimeout("timed out"))
    assert g_err.can_fetch("https://timeout.co.za/specials") is False
    info_err = g_err.get_robots_info("https://timeout.co.za")
    assert info_err["http_status"] is None
    assert info_err["disallow_all"] is True


def test_can_fetch_final_redirect_revalidation_http_and_browser(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_get(url: str, **kwargs: Any) -> _FakeResponse:
        if url.endswith("/robots.txt"):
            return _FakeResponse(
                url=url,
                status_code=200,
                text="User-agent: *\nDisallow: /blocked\nDisallow: /search\n",
            )
        # Simulate HTTP redirect from allowed /start to disallowed /blocked
        return _FakeResponse(
            url="https://www.spar.co.za/blocked",
            status_code=200,
            text="<html><body>Blocked</body></html>",
        )

    monkeypatch.setattr(httpx, "get", fake_get)
    guard = RobotsGuard(min_delay_seconds=0.0)
    assert guard.can_fetch("https://www.spar.co.za/start") is True
    assert guard.can_fetch_final("https://www.spar.co.za/blocked") is False

    adapter = SparAdapter(guard=guard)
    html = adapter.fetch_html("https://www.spar.co.za/start")
    assert html is None
    assert adapter.last_skip_reason == "robots_disallowed_after_redirect"

    # Also test BrowserFetcher post-redirect robots re-validation
    class _FakeBrowserPage:
        def __init__(self) -> None:
            self.url = "https://www.spar.co.za/blocked"
            self.closed = False

        def goto(self, url: str, **kwargs: Any) -> Any:
            return type("Resp", (), {"status": 200, "headers": {}})()

        def wait_for_selector(self, *args: Any, **kwargs: Any) -> None:
            pass

        def wait_for_timeout(self, ms: int) -> None:
            pass

        def content(self) -> str:
            return "<html><body>Blocked</body></html>"

        def close(self) -> None:
            self.closed = True

    bf = browser_mod.BrowserFetcher(guard=guard, settle_ms=0)
    fake_page = _FakeBrowserPage()
    bf._context = type("Ctx", (), {"new_page": lambda self: fake_page})()
    rendered = bf.fetch_rendered_html("https://www.spar.co.za/start")
    assert rendered is None
    assert bf.last_skip_reason == "robots_disallowed_after_redirect"
    assert fake_page.closed is True


# ---------------------------------------------------------------------------
# 2. Brochure PDF & Walmart Leaflet Compliance Routing
# ---------------------------------------------------------------------------


def test_fetch_brochures_and_walmart_leaflet_robots_redirects_and_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[str] = []
    valid_pdf = _build_minimal_pdf(
        [
            "Validity: 22 December 2026 - 25 January 2027",
            "Clover Full Cream Milk 2 L CLOVER R2995 each",
        ]
    )

    def fake_get(url: str, **kwargs: Any) -> _FakeResponse:
        calls.append(url)
        if url == "https://cdn1.waltons.co.za/robots.txt":
            return _FakeResponse(url=url, status_code=200, text="User-agent: *\nDisallow: /\n")
        if url == "https://www.massmart.co.za/robots.txt":
            return _FakeResponse(
                url=url,
                status_code=200,
                text="User-agent: *\nDisallow: /private/\n",
            )
        if url == "https://www.walmart.co.za/robots.txt":
            return _FakeResponse(url=url, status_code=403, text="Forbidden")
        if url == "https://www.spar.co.za/robots.txt":
            return _FakeResponse(url=url, status_code=200, text="User-agent: *\nAllow: /\n")
        if url == "https://www.massmart.co.za/redirect-to-private.pdf":
            return _FakeResponse(
                url="https://www.massmart.co.za/private/secret.pdf",
                status_code=200,
                content=valid_pdf,
                headers={"content-type": "application/pdf"},
            )
        if url == "https://www.spar.co.za/err-403.pdf":
            return _FakeResponse(url=url, status_code=403, text="Forbidden")
        if url == "https://www.spar.co.za/err-503.pdf":
            return _FakeResponse(url=url, status_code=503, text="Unavailable")
        if url == walmart_mod.WALMART_LEAFLET_URL:
            return _FakeResponse(
                url=url,
                status_code=200,
                content=valid_pdf,
                headers={"content-type": "application/pdf"},
            )
        raise AssertionError(f"Unexpected URL fetched: {url}")

    monkeypatch.setattr(httpx, "get", fake_get)
    guard = RobotsGuard(min_delay_seconds=0.0)

    # Disallowed PDF (cdn1.waltons.co.za) must NOT trigger a GET for the PDF itself
    waltons_pdf = "https://cdn1.waltons.co.za/documents/waltons-bene-brochure.pdf"
    assert brochures_mod.fetch_and_parse_brochure("waltons", waltons_pdf, run_id="2026-W52", guard=guard) == []
    assert waltons_pdf not in calls
    assert "https://cdn1.waltons.co.za/robots.txt" in calls

    # Redirect into disallowed /private/ must be skipped
    assert (
        brochures_mod.fetch_and_parse_brochure(
            "walmart_sa",
            "https://www.massmart.co.za/redirect-to-private.pdf",
            run_id="2026-W52",
            guard=guard,
        )
        == []
    )

    # HTTP 403 / 503 must be skipped cleanly
    assert (
        brochures_mod.fetch_and_parse_brochure(
            "spar",
            "https://www.spar.co.za/err-403.pdf",
            run_id="2026-W52",
            guard=guard,
        )
        == []
    )
    assert (
        brochures_mod.fetch_and_parse_brochure(
            "spar",
            "https://www.spar.co.za/err-503.pdf",
            run_id="2026-W52",
            guard=guard,
        )
        == []
    )

    # fetch_walmart_leaflet respects fail-closed robots.txt (403 on walmart.co.za) without fetching PDF
    blocked_leaflet = "https://www.walmart.co.za/leaflet.pdf"
    assert walmart_mod.fetch_and_parse_walmart_leaflet(run_id="2026-W52", url=blocked_leaflet, guard=guard) == []
    assert blocked_leaflet not in calls

    # Valid compliant Massmart Walmart SA leaflet parses into PriceSnapshot
    leaflet_snaps = brochures_mod.fetch_and_parse_brochure(
        "walmart_sa",
        walmart_mod.WALMART_LEAFLET_URL,
        run_id="2026-W52",
        guard=guard,
    )
    assert len(leaflet_snaps) == 1
    assert leaflet_snaps[0].store_id == "walmart_sa"
    assert leaflet_snaps[0].regular_price == 29.95
    assert leaflet_snaps[0].promo_valid_until == "2027-01-25"

    # Generic brochure parser handles standard R 49.99 format
    generic_pdf = _build_minimal_pdf(["Sunfoil Pure Sunflower Oil 2 L R49.99"])
    generic_snaps = brochures_mod.parse_brochure_pdf(
        generic_pdf,
        store_id="spar",
        run_id="2026-W52",
        source_url="https://www.spar.co.za/specials/weekly.pdf",
    )
    assert len(generic_snaps) == 1
    assert generic_snaps[0].store_id == "spar"
    assert generic_snaps[0].regular_price == 49.99


# ---------------------------------------------------------------------------
# 3. Store Adapter Offline HTML / JSON Fixtures
# ---------------------------------------------------------------------------


def test_spar_adapter_dom_parser() -> None:
    html = """
    <html><body>
      <a class="Deal_card_123" href="/specials/clover-milk?utm_source=web">
        <figure><img src="/images/milk.jpg" /></figure>
        <img src="/assets/spar-rewards-badge.png" />
        <span class="Deal_title_123">Clover Full Cream Milk</span>
        <div class="Deal_bodyCopy_123">2 L</div>
        <span class="Deal_price_123">R34.99</span>
        <span class="Deal_label_123">Save R5.00</span>
      </a>
      <a class="Deal_card_123" href="/spar2u-app">
        <span class="Deal_title_123">Tastic Parboiled Rice 2kg</span>
        <span class="Deal_price_123">R42.50</span>
      </a>
    </body></html>
    """
    adapter = SparAdapter()
    snaps = adapter.parse_dom_products(html, "https://www.spar.co.za/national-specials?ref=nav", run_id="2026-W52")
    assert len(snaps) == 2

    milk = snaps[0]
    assert milk.store_id == "spar"
    assert milk.raw_title == "Clover Full Cream Milk 2 L"
    assert milk.source_url == "https://www.spar.co.za/specials/clover-milk"
    assert milk.promo_price == 34.99
    assert milk.regular_price == 39.99
    assert milk.promo_label == "SPAR Rewards Save R5.00"
    assert milk.image_url == "https://www.spar.co.za/images/milk.jpg"

    rice = snaps[1]
    assert rice.source_url == "https://www.spar.co.za/national-specials"
    assert rice.regular_price == 42.50
    assert rice.promo_price is None


def test_waltons_adapter_inertia_parser() -> None:
    inertia_payload = {
        "component": "Products",
        "props": {
            "products": {
                "data": [
                    {
                        "title": "Croxley A4 20 Pocket Flip File",
                        "slug": "croxley-a4-20-pocket-flip-file",
                        "sku": "CRX-20PF",
                        "brand": "Croxley",
                        "image": "https://cdn1.waltons.co.za/images/flip.jpg",
                        "in_stock": True,
                        "price": {"min": "24.99", "was": "29.99", "off": 17},
                    },
                    {
                        "title": "BIC Cristal Ballpoint Pens 10 Pack",
                        "slug": "bic-cristal-10pk",
                        "sku": "BIC-10",
                        "brand": "BIC",
                        "in_stock": False,
                        "price": {"min": 39.95},
                    },
                ]
            }
        },
    }
    html = f"<html><body><div id='app' data-page='{json.dumps(inertia_payload)}'></div></body></html>"
    adapter = WaltonsAdapter()
    snaps = adapter.parse_dom_products(html, "https://www.waltons.co.za/specials", run_id="2026-W52")
    assert len(snaps) == 2

    assert snaps[0].store_id == "waltons"
    assert snaps[0].source_url == "https://www.waltons.co.za/buy/croxley-a4-20-pocket-flip-file"
    assert snaps[0].regular_price == 29.99
    assert snaps[0].promo_price == 24.99
    assert snaps[0].promo_label == "Save 17%"
    assert snaps[0].brand == "Croxley"
    assert snaps[1].in_stock is False
    assert snaps[1].regular_price == 39.95


def test_stationeryonline_adapter_dom_parser() -> None:
    html = """
    <html><body>
      <article class="Product_card_abc">
        <a href="/products/pritt-glue-stick-43g">
          <img src="/media/pritt.jpg" />
          <h3>Pritt Glue Stick 43g</h3>
        </a>
        <div class="Product_price_abc">R49.90</div>
        <span class="Product_badge_abc">Back to School</span>
      </article>
    </body></html>
    """
    adapter = StationeryOnlineAdapter()
    snaps = adapter.parse_dom_products(html, "https://www.stationeryonline.co.za/back-to-school", run_id="2026-W52")
    assert len(snaps) == 1
    assert snaps[0].store_id == "stationeryonline"
    assert snaps[0].source_url == "https://www.stationeryonline.co.za/products/pritt-glue-stick-43g"
    assert snaps[0].regular_price == 49.90
    assert snaps[0].promo_label == "Back to School"


def test_crazystore_adapter_dom_parser() -> None:
    html = """
    <html><body>
      <div class="bg-white rounded p-2">
        <a href="/products/stationery/ruler-30cm/071-001/?utm_source=promo">
          <img src="/img/ruler.jpg" alt="Shatterproof Ruler 30cm" />
          <p class="line-clamp-2">Shatterproof Ruler 30cm</p>
        </a>
        <span class="line-through">R15.00</span>
        <p class="font-bold">R10.00</p>
      </div>
      <div class="bg-white rounded p-2">
        <a href="/products/stationery/placeholder/071-002/">
          <img src="/static/placeholder.png" />
          <p class="line-clamp-2">Wax Crayons 12 Pack</p>
        </a>
        <p class="font-bold">R19.99</p>
      </div>
    </body></html>
    """
    adapter = CrazyStoreAdapter()
    snaps = adapter.parse_dom_products(html, "https://www.crazystore.co.za/promotions/", run_id="2026-W52")
    assert len(snaps) == 2
    assert snaps[0].store_id == "crazystore"
    assert snaps[0].source_url == "https://www.crazystore.co.za/products/stationery/ruler-30cm/071-001/"
    assert snaps[0].regular_price == 15.00
    assert snaps[0].promo_price == 10.00
    assert snaps[0].image_url == "https://www.crazystore.co.za/img/ruler.jpg"
    assert snaps[1].image_url is None


def test_westpack_adapter_dom_parser() -> None:
    html = """
    <html><body>
      <vogi-portal-article-card>
        <a class="article-name" href="/product/sistema-lunchbox--123">Sistema Bento Lunchbox 1.2L</a>
        <img src="/assets/sistema.webp" />
        <div class="price-container">
          <div class="normal">R149.90</div>
          <div class="promo">R119.90</div>
        </div>
      </vogi-portal-article-card>
    </body></html>
    """
    adapter = WestPackAdapter()
    snaps = adapter.parse_dom_products(html, "https://www.westpacklifestyle.co.za/brands/sistema--15", run_id="2026-W52")
    assert len(snaps) == 1
    assert snaps[0].store_id == "westpack"
    assert snaps[0].source_url == "https://www.westpacklifestyle.co.za/product/sistema-lunchbox--123"
    assert snaps[0].regular_price == 149.90
    assert snaps[0].promo_price == 119.90
    assert snaps[0].promo_label == "R119.90"


def test_woolworths_adapter_dom_parser() -> None:
    html = """
    <html><body>
      <article data-testid="product-card"
               data-cnstrc-item-id="6009245253756"
               data-cnstrc-item-name="Woolworths Full Cream Milk 2L"
               data-cnstrc-item-price="41.99">
        <div data-testid="product-card-price"><strong>R34.99</strong></div>
        <div data-testid="promo-badge">WRewards</div>
        <img src="/images/ww-milk.jpg" />
      </article>
    </body></html>
    """
    adapter = WoolworthsAdapter()
    snaps = adapter.parse_dom_products(html, "https://www.woolworths.co.za/browse/food-south-africa/milk", run_id="2026-W52")
    assert len(snaps) == 1
    assert snaps[0].store_id == "woolworths"
    assert snaps[0].source_url == "https://www.woolworths.co.za/prod/_/A-6009245253756"
    assert snaps[0].sku_or_gtin == "6009245253756"
    assert snaps[0].brand == "Woolworths"
    assert snaps[0].regular_price == 41.99
    assert snaps[0].promo_price == 34.99
    assert snaps[0].loyalty_program == "WRewards"


# ---------------------------------------------------------------------------
# 4. Pack Size Extensions, Rulers vs Food Guard, and 100-orange-juice Slug
# ---------------------------------------------------------------------------


def test_count_pack_re_extensions() -> None:
    assert parse_pack_size("Pritt Back to School 8PC Value Set") == (8.0, "each", "8 pack")
    assert parse_pack_size("Faber-Castell Colouring Pencils 12-Pack") == (12.0, "each", "12 pack")
    assert parse_pack_size("Maped 2-Piece Ruler & Protractor Set") == (2.0, "each", "2 pack")


def test_pack_of_prioritized_over_sku_digits() -> None:
    title = "Bic Kids Evolution Stripes Colour Pencils 9505221 Pack of 12"
    qty, unit, display = parse_pack_size(title)
    assert qty == 12.0
    assert unit == "each"
    assert display == "12 pack"
    unit_price_zar, unit_label = compute_unit_price(44.95, qty, unit)
    assert unit_price_zar is not None and unit_price_zar > 0
    assert unit_price_zar == 3.75
    assert unit_label == "R3.75 / unit"

    spotlight = load_active_spotlight(REPO_ROOT / "contracts/active_spotlight.json")
    snap = PriceSnapshot(
        snapshot_id="snap-waltons-909be2224d23",
        run_id="2026-W52-colab",
        store_id="waltons",
        source_url="https://www.waltons.co.za/buy/bic-kids-evolution-stripes-colour-pencils-9505221-pack-of-12",
        sku_or_gtin="207023",
        raw_title=title,
        brand="Bic",
        category_raw="Back to School",
        pack_size_raw=title,
        regular_price=60.0,
        promo_price=44.95,
        fetched_at="2026-12-25T03:22:35+02:00",
    )
    prods, _ = build_canonical_products(
        [snap],
        curated_staples=spotlight.curated_families,
        curated_only=True,
        prioritize_seasonal=True,
    )
    assert len(prods) == 1
    assert prods[0].variants[0].pack_size_display == "12 pack"
    assert prods[0].variants[0].offers[0].unit_price_zar == 3.75


def test_rulers_excludes_food_weights_and_orange_juice_slug() -> None:
    spotlight = load_active_spotlight(REPO_ROOT / "contracts/active_spotlight.json")

    fruity_ruler = PriceSnapshot(
        snapshot_id="ww-fruity-1",
        run_id="2026-W52",
        store_id="woolworths",
        source_url="https://www.woolworths.co.za/prod/_/A-6009245253756",
        raw_title="Fabulously Fruity Apple Flavoured Fruity Ruler 14 g",
        brand="Woolworths",
        category_raw="Back to School",
        pack_size_raw="14 g",
        regular_price=14.99,
        fetched_at="2026-12-25T08:00:00+02:00",
    )
    snack_ruler_omitted_pack = PriceSnapshot(
        snapshot_id="ww-snack-2",
        run_id="2026-W52",
        store_id="woolworths",
        source_url="https://www.woolworths.co.za/prod/_/A-6009245253799",
        raw_title="Berry Snack Ruler 10 x 18 g",
        brand="Woolworths",
        category_raw="Back to School",
        pack_size_raw="each",
        regular_price=49.99,
        fetched_at="2026-12-25T08:00:00+02:00",
    )
    real_ruler = PriceSnapshot(
        snapshot_id="wal-ruler-1",
        run_id="2026-W52",
        store_id="waltons",
        source_url="https://www.waltons.co.za/buy/croxley-30cm-ruler",
        raw_title="Croxley Shatterproof Ruler 30cm",
        brand="Croxley",
        category_raw="Back to School",
        pack_size_raw="30cm",
        regular_price=12.99,
        fetched_at="2026-12-25T08:00:00+02:00",
    )

    assert is_off_topic_snapshot(fruity_ruler) is True
    spot_prods, _ = build_canonical_products(
        [fruity_ruler, snack_ruler_omitted_pack, real_ruler],
        curated_staples=spotlight.curated_families,
        curated_only=True,
        prioritize_seasonal=True,
    )
    assert len(spot_prods) == 1
    assert spot_prods[0].title == "30 cm Rulers"
    assert spot_prods[0].slug == "30-cm-rulers"
    assert len(spot_prods[0].variants) == 1
    assert spot_prods[0].variants[0].unit_measure == "each"
    assert spot_prods[0].variants[0].pack_size_display == "30 cm"

    # 100-orange-juice slug alignment against contracts/daily_essentials.json
    daily_curated = json.loads((REPO_ROOT / "contracts/daily_essentials.json").read_text(encoding="utf-8"))
    oj_1l = PriceSnapshot(
        snapshot_id="ww-oj-1l",
        run_id="2026-W52",
        store_id="woolworths",
        source_url="https://www.woolworths.co.za/prod/_/A-1001",
        raw_title="Liqui-Fruit 100% Orange Juice 1L",
        brand="Liqui-Fruit",
        category_raw="Beverages",
        pack_size_raw="1L",
        regular_price=34.99,
        fetched_at="2026-12-25T08:00:00+02:00",
    )
    oj_200ml = PriceSnapshot(
        snapshot_id="ww-oj-200ml",
        run_id="2026-W52",
        store_id="woolworths",
        source_url="https://www.woolworths.co.za/prod/_/A-1002",
        raw_title="Liqui-Fruit Orange Juice 200ml",
        brand="Liqui-Fruit",
        category_raw="Beverages",
        pack_size_raw="200ml",
        regular_price=12.99,
        fetched_at="2026-12-25T08:00:00+02:00",
    )
    daily_prods, _ = build_canonical_products([oj_1l, oj_200ml], curated_staples=daily_curated, curated_only=True)
    slugs = [p.slug for p in daily_prods]
    assert "100-orange-juice" in slugs
    assert "orange-juice" not in slugs
    oj_prod = next(p for p in daily_prods if p.slug == "100-orange-juice")
    assert [v.pack_size_display for v in oj_prod.variants] == ["1 L"]


def test_dischem_adapter_dom_parser() -> None:
    from scrapers.adapters import DischemAdapter

    html = """
    <ul>
      <li class="product-item">
        <div class="product-item-info">
          <a class="product-item-link" href="https://www.dischem.co.za/colgate-total-100ml">Colgate Total Toothpaste 100ml</a>
          <span class="old-price"><span class="price">R 64.99</span></span>
          <span class="special-price"><span class="price">R 49.99</span></span>
          <span class="promo-badge">Benefit Deal</span>
          <img class="product-image-photo" src="https://www.dischem.co.za/media/colgate.jpg" />
        </div>
      </li>
    </ul>
    """
    adapter = DischemAdapter()
    snaps = adapter.parse_dom_products(html, "https://www.dischem.co.za/catalogsearch/result/?q=colgate", "2026-W52")
    assert len(snaps) == 1
    s = snaps[0]
    assert s.store_id == "dischem"
    assert s.raw_title == "Colgate Total Toothpaste 100ml"
    assert s.regular_price == 64.99
    assert s.promo_price == 49.99
    assert s.loyalty_program == "Benefit"
    assert s.image_url == "https://www.dischem.co.za/media/colgate.jpg"


def test_spar_adapter_decodes_gtin_brand_and_buy_any_multibuy() -> None:
    import base64
    from scrapers.adapters import SparAdapter
    from scrapers.core.parsing import parse_multibuy_deal

    assert parse_multibuy_deal("Buy Any 2 for R 40.00") == (2, 40.0, 20.0)

    def b64_img(gtin: str) -> str:
        raw = f"product_images/{gtin}/{gtin}-53-42".encode("utf-8")
        return "/assets/ingestion/api/cdn/images/" + base64.b64encode(raw).decode("ascii").rstrip("=")

    html = f"""
    <div>
      <a class="_card_abc" href="/spar2u-app">
        <figure><img src="{b64_img('6009710720622')}" alt="Potato Chips" /></figure>
        <span class="_label_abc">Save R 10.00</span>
        <span class="_title_abc">Potato Chips</span>
        <div class="_bodyCopy_abc">120 g</div>
        <span class="_priceLabel_abc">Buy Any 2 for</span>
        <span class="_price_abc">R 40.00</span>
      </a>
      <a class="_card_abc" href="/spar2u-app">
        <figure><img src="{b64_img('6001087006750')}" alt="5-in-1 Handwash Powder" /></figure>
        <span class="_label_abc">Save R 13.00</span>
        <span class="_title_abc">5-in-1 Handwash Powder</span>
        <div class="_bodyCopy_abc">2 kg</div>
        <span class="_price_abc">R 56.99</span>
      </a>
      <a class="_card_abc" href="/spar2u-app">
        <figure><img src="{b64_img('6001008619465')}" alt="Extra Shelf Life Milk" /></figure>
        <span class="_title_abc">Extra Shelf Life Milk</span>
        <div class="_bodyCopy_abc">2 L</div>
        <span class="_price_abc">R 31.99</span>
      </a>
    </div>
    """
    adapter = SparAdapter()
    snaps = adapter.parse_dom_products(html, "https://www.spar.co.za/national-specials", "2026-W52")
    assert len(snaps) == 3

    chips, soap, milk = snaps
    assert chips.sku_or_gtin == "6009710720622"
    assert chips.brand == "Simba"
    assert chips.regular_price == 25.0
    assert chips.multibuy_qty == 2
    assert chips.multibuy_total_zar == 40.0
    assert chips.multibuy_unit_zar == 20.0

    assert soap.sku_or_gtin == "6001087006750"
    assert soap.brand == "Sunlight"
    assert soap.regular_price == 69.99
    assert soap.promo_price == 56.99

    assert milk.sku_or_gtin == "6001008619465"
    assert milk.brand == "SPAR"

"""Compliant South African grocery & stationery source discovery CLI.

Checks robots.txt first for every candidate origin, strictly obeys Allow/Disallow
rules, re-validates post-redirect URLs, never solves or bypasses CAPTCHAs or
anti-bot gates, probes allowed brochure/catalogue/specials/stationery paths,
and writes structured JSON + Markdown discovery reports.
"""

from __future__ import annotations

import argparse
import io
import json
import logging
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urljoin, urlparse
import xml.etree.ElementTree as ET

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader

from scrapers.core.compliance import (
    DEFAULT_USER_AGENT,
    RobotsGuard,
    detect_anti_bot,
    should_skip_http_status,
)

SAST = timezone(timedelta(hours=2))
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("dealr.discover")

ZAR_PRICE_RE = re.compile(r"\bR\s*\d+(?:[., ]\d{2,3})*\b")

STANDARD_PATHS: tuple[str, ...] = (
    "/",
    "/specials",
    "/catalogues",
    "/catalogue",
    "/brochures",
    "/brochure",
    "/leaflets",
    "/promotions",
    "/stationery",
    "/back-to-school",
    "/sitemap.xml",
)


@dataclass(frozen=True)
class RetailerSpec:
    store_id: str
    retailer_name: str
    category_group: str  # "grocery" | "stationery"
    store_scope: str  # "grocery" | "stationery" | "general_with_stationery"
    origins: tuple[str, ...]
    extra_urls: tuple[str, ...] = ()
    browser_wait_selector: Optional[str] = None


RETAILERS: tuple[RetailerSpec, ...] = (
    # --- Required SA Grocery Retailers ---
    RetailerSpec(
        store_id="checkers",
        retailer_name="Checkers",
        category_group="grocery",
        store_scope="grocery",
        origins=("https://www.checkers.co.za", "https://www.sixty60.co.za"),
        extra_urls=(
            "https://www.checkers.co.za/c-2256/All-Departments/Food/Milk-Butter-and-Eggs",
            "https://www.checkers.co.za/specials",
        ),
    ),
    RetailerSpec(
        store_id="shoprite",
        retailer_name="Shoprite",
        category_group="grocery",
        store_scope="grocery",
        origins=("https://www.shoprite.co.za",),
        extra_urls=(
            "https://www.shoprite.co.za/c-2256/All-Departments",
        ),
    ),
    RetailerSpec(
        store_id="makro",
        retailer_name="Makro",
        category_group="grocery",
        store_scope="general_with_stationery",
        origins=("https://www.makro.co.za",),
        extra_urls=(
            "https://www.makro.co.za/food-beverages/c/f",
            "https://www.makro.co.za/stationery-office/c/so",
        ),
    ),
    RetailerSpec(
        store_id="game",
        retailer_name="Game",
        category_group="grocery",
        store_scope="general_with_stationery",
        origins=("https://www.game.co.za",),
        extra_urls=(
            "https://www.game.co.za/l/promotions",
        ),
    ),
    RetailerSpec(
        store_id="spar",
        retailer_name="Spar",
        category_group="grocery",
        store_scope="grocery",
        origins=("https://www.spar.co.za",),
        extra_urls=(
            "https://www.spar.co.za/national-specials",
            "https://www.spar.co.za/region-and-national-specials",
            "https://www.spar.co.za/regional-specials/NR",
        ),
    ),
    RetailerSpec(
        store_id="woolworths",
        retailer_name="Woolworths",
        category_group="grocery",
        store_scope="general_with_stationery",
        origins=("https://www.woolworths.co.za",),
        browser_wait_selector="article[data-testid='product-card']",
        extra_urls=(
            "https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs/butter-margarine/butter-spreads",
            "https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs",
            "https://www.woolworths.co.za/browse/food-south-africa/pantry",
            "https://www.woolworths.co.za/browse/food-south-africa/beverages-juices",
            "https://www.woolworths.co.za/browse/food-south-africa/household",
            "https://www.woolworths.co.za/cat?Ntt=salted+butter",
            "https://www.woolworths.co.za/cat?Ntt=orange+juice",
            "https://www.woolworths.co.za/cat?Ntt=flip+file",
            "https://www.woolworths.co.za/cat?Ntt=30cm+ruler",
        ),
    ),
    RetailerSpec(
        store_id="picknpay",
        retailer_name="Pick n Pay",
        category_group="grocery",
        store_scope="general_with_stationery",
        origins=("https://www.pnp.co.za",),
        extra_urls=(
            "https://www.pnp.co.za/c/pnpbase?q=%3Arelevance%3Acategory%3Amilk-dairy-and-eggs",
        ),
    ),
    RetailerSpec(
        store_id="walmart_sa",
        retailer_name="Walmart SA",
        category_group="grocery",
        store_scope="general_with_stationery",
        origins=("https://www.walmart.co.za", "https://www.massmart.co.za"),
        extra_urls=(
            "https://www.massmart.co.za/content/dam/massmart/documents/walmart-sa-stores/walmart-catalogue/leaflet.pdf",
            "https://www.massmart.co.za/walmart-sa",
            "https://www.walmart.co.za/grocery",
        ),
    ),
    # --- SA Stationery & Candidate Stationery Retailers ---
    RetailerSpec(
        store_id="pna",
        retailer_name="PNA",
        category_group="stationery",
        store_scope="stationery",
        origins=("https://www.pna.co.za",),
        extra_urls=(
            "https://www.pna.co.za/products",
            "https://www.pna.co.za/collections/all",
            "https://www.pna.co.za/collections/stationery",
        ),
    ),
    RetailerSpec(
        store_id="waltons",
        retailer_name="Waltons",
        category_group="stationery",
        store_scope="stationery",
        origins=("https://www.waltons.co.za",),
        extra_urls=(
            "https://www.waltons.co.za/shop/stationery-school-crafts/writing-instruments/ballpoint-gel-pens-refills",
            "https://www.waltons.co.za/shop/stationery-school-crafts/writing-instruments/colouring-pencils-for-kids-adults",
            "https://www.waltons.co.za/deals",
            "https://www.waltons.co.za/school-stationery",
        ),
    ),
    RetailerSpec(
        store_id="cna",
        retailer_name="CNA",
        category_group="stationery",
        store_scope="stationery",
        origins=("https://www.cna.co.za",),
        extra_urls=(
            "https://www.cna.co.za/collections/stationery",
            "https://www.cna.co.za/collections/back-to-school",
        ),
    ),
    RetailerSpec(
        store_id="officenational",
        retailer_name="Office National",
        category_group="stationery",
        store_scope="stationery",
        origins=("https://www.officenational.co.za",),
        extra_urls=(
            "https://www.officenational.co.za/stationery",
            "https://www.officenational.co.za/specials",
        ),
    ),
    RetailerSpec(
        store_id="crazystore",
        retailer_name="The Crazy Store",
        category_group="stationery",
        store_scope="general_with_stationery",
        origins=("https://www.crazystore.co.za",),
        extra_urls=(
            "https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/general-novelty-stationery/12-digit-calculator-19-x-14cm/071-002883/",
            "https://www.crazystore.co.za/catalogue",
        ),
    ),
    RetailerSpec(
        store_id="westpack",
        retailer_name="West Pack Lifestyle",
        category_group="stationery",
        store_scope="general_with_stationery",
        origins=("https://www.westpacklifestyle.co.za",),
        extra_urls=(
            "https://www.westpacklifestyle.co.za/collections/stationery",
            "https://www.westpacklifestyle.co.za/products.json?limit=5",
        ),
    ),
    RetailerSpec(
        store_id="bargainbooks",
        retailer_name="Bargain Books",
        category_group="stationery",
        store_scope="general_with_stationery",
        origins=("https://www.bargainbooks.co.za",),
        extra_urls=(
            "https://www.bargainbooks.co.za/product-category/stationery/",
        ),
    ),
    RetailerSpec(
        store_id="stationeryonline",
        retailer_name="Stationery Online",
        category_group="stationery",
        store_scope="stationery",
        origins=("https://www.stationeryonline.co.za",),
        extra_urls=(
            "https://www.stationeryonline.co.za/collections/all",
            "https://www.stationeryonline.co.za/products.json?limit=5",
        ),
    ),
    RetailerSpec(
        store_id="takealot",
        retailer_name="Takealot",
        category_group="stationery",
        store_scope="general_with_stationery",
        origins=("https://www.takealot.com",),
        extra_urls=(
            "https://www.takealot.com/stationery",
        ),
    ),
    RetailerSpec(
        store_id="amazon_za",
        retailer_name="Amazon.co.za",
        category_group="stationery",
        store_scope="general_with_stationery",
        origins=("https://www.amazon.co.za",),
        extra_urls=(
            "https://www.amazon.co.za/gp/bestsellers/grocery",
            "https://www.amazon.co.za/gp/bestsellers/office-products",
        ),
    ),
)


@dataclass
class ProbeResult:
    url: str
    can_fetch: bool
    can_fetch_final: Optional[bool] = None
    http_status: Optional[int] = None
    final_url: Optional[str] = None
    content_type: Optional[str] = None
    anti_bot_detected: bool = False
    anti_bot_marker: Optional[str] = None
    json_ld_products: int = 0
    zar_prices_detected: int = 0
    pdf_links: list[str] = field(default_factory=list)
    public_endpoints: list[str] = field(default_factory=list)
    platform_hints: list[str] = field(default_factory=list)
    pdf_extractable: Optional[bool] = None
    pdf_pages: Optional[int] = None
    browser_probe_status: Optional[str] = None
    browser_json_ld_products: int = 0
    browser_dom_products: int = 0
    browser_zar_prices: int = 0
    coverage_hits: list[str] = field(default_factory=list)
    note: str = ""


def _count_json_ld_products(soup: BeautifulSoup) -> int:
    count = 0

    def _walk(node: Any) -> None:
        nonlocal count
        if isinstance(node, list):
            for el in node:
                _walk(el)
        elif isinstance(node, dict):
            ntype = node.get("@type")
            if ntype == "Product" or (isinstance(ntype, list) and "Product" in ntype):
                count += 1
            if "@graph" in node:
                _walk(node["@graph"])
            if "itemListElement" in node:
                _walk(node["itemListElement"])
            if "item" in node:
                _walk(node["item"])

    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = (script.string or "").strip()
        if not raw:
            continue
        try:
            _walk(json.loads(raw))
        except Exception:
            continue
    return count


def _detect_platform_and_endpoints(html: str, origin: str) -> tuple[list[str], list[str]]:
    lowered = html.lower()
    platforms: list[str] = []
    endpoints: list[str] = []
    if "cdn.shopify.com" in lowered or "shopify.theme" in lowered:
        platforms.append("shopify")
        endpoints.append(f"{origin}/products.json?limit=5")
    if "woocommerce" in lowered or "wp-content/plugins/woocommerce" in lowered:
        platforms.append("woocommerce")
        endpoints.append(f"{origin}/wp-json/wc/store/v1/products")
    if "__next_data__" in lowered:
        platforms.append("nextjs")
    if "magento" in lowered or "mage/" in lowered:
        platforms.append("magento")
    if "cnstrc" in lowered or "constructor.io" in lowered:
        platforms.append("constructor_io")
    return platforms, endpoints


def _extract_pdf_and_brochure_links(soup: BeautifulSoup, base_url: str) -> list[str]:
    links: list[str] = []
    seen: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = str(a["href"]).strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        full = urljoin(base_url, href)
        lower_full = full.lower()
        text = a.get_text(" ", strip=True).lower()
        if ".pdf" in lower_full or any(
            kw in lower_full or kw in text for kw in ("brochure", "catalogue", "leaflet", "pamphlet", "flyer")
        ):
            if full not in seen:
                seen.add(full)
                links.append(full)
        if len(links) >= 15:
            break
    return links


def _coverage_signals(text: str) -> list[str]:
    lowered = text.lower()
    hits: list[str] = []
    if "salted butter" in lowered or "butter" in lowered:
        hits.append("butter")
    if "orange juice" in lowered:
        hits.append("orange-juice")
    if any(kw in lowered for kw in ("stationery", "flip file", "counter book", "glue stick", "ballpoint", "ruler")):
        hits.append("stationery")
    return hits


def _probe_single_url(
    url: str,
    guard: RobotsGuard,
    timeout: float,
    browser_fetcher: Any = None,
    allow_browser_fallback: bool = False,
    browser_wait_selector: Optional[str] = None,
) -> ProbeResult:
    if not guard.can_fetch(url):
        return ProbeResult(url=url, can_fetch=False, note="robots_disallowed")

    guard.wait_for_slot(url)
    try:
        resp = httpx.get(
            url,
            headers={
                "User-Agent": DEFAULT_USER_AGENT,
                "Accept-Language": "en-ZA,en;q=0.9",
            },
            timeout=timeout,
            follow_redirects=True,
        )
    except httpx.HTTPError as exc:
        return ProbeResult(
            url=url,
            can_fetch=True,
            note=f"http_error:{type(exc).__name__}: {exc}",
        )

    final_url = str(resp.url)
    can_final = guard.can_fetch_final(final_url)
    content_type = resp.headers.get("content-type", "").split(";")[0].strip()

    if "/blocked?" in final_url.lower() or final_url.lower().rstrip("/").endswith("/blocked"):
        return ProbeResult(
            url=url,
            can_fetch=True,
            can_fetch_final=can_final,
            http_status=resp.status_code,
            final_url=final_url,
            content_type=content_type,
            anti_bot_detected=True,
            anti_bot_marker="redirect:/blocked",
            note="anti_bot_redirect_blocked",
        )

    if not can_final:
        return ProbeResult(
            url=url,
            can_fetch=True,
            can_fetch_final=False,
            http_status=resp.status_code,
            final_url=final_url,
            content_type=content_type,
            note="robots_disallowed_after_redirect",
        )

    if should_skip_http_status(resp.status_code):
        return ProbeResult(
            url=url,
            can_fetch=True,
            can_fetch_final=True,
            http_status=resp.status_code,
            final_url=final_url,
            content_type=content_type,
            note=f"http_{resp.status_code}",
        )

    if resp.status_code != 200:
        return ProbeResult(
            url=url,
            can_fetch=True,
            can_fetch_final=True,
            http_status=resp.status_code,
            final_url=final_url,
            content_type=content_type,
            note=f"non_200_http_{resp.status_code}",
        )

    # PDF response
    if "pdf" in content_type.lower() or final_url.lower().split("?")[0].endswith(".pdf"):
        if not resp.content.startswith(b"%PDF-"):
            return ProbeResult(
                url=url,
                can_fetch=True,
                can_fetch_final=True,
                http_status=200,
                final_url=final_url,
                content_type=content_type,
                pdf_extractable=False,
                note="not_valid_pdf_header",
            )
        try:
            reader = PdfReader(io.BytesIO(resp.content))
            text = "\n".join((p.extract_text() or "") for p in reader.pages[:6])
            zar_count = len(ZAR_PRICE_RE.findall(text))
            hits = _coverage_signals(text)
            return ProbeResult(
                url=url,
                can_fetch=True,
                can_fetch_final=True,
                http_status=200,
                final_url=final_url,
                content_type=content_type,
                zar_prices_detected=zar_count,
                pdf_extractable=bool(text.strip()),
                pdf_pages=len(reader.pages),
                coverage_hits=hits,
                note=f"pdf_bytes={len(resp.content)}",
            )
        except Exception as exc:
            return ProbeResult(
                url=url,
                can_fetch=True,
                can_fetch_final=True,
                http_status=200,
                final_url=final_url,
                content_type=content_type,
                pdf_extractable=False,
                note=f"pdf_parse_error:{type(exc).__name__}",
            )

    # JSON response (e.g. Shopify products.json or WooCommerce Store API)
    if "json" in content_type.lower() or final_url.lower().split("?")[0].endswith(".json"):
        try:
            payload = resp.json()
            item_count = 0
            if isinstance(payload, dict) and isinstance(payload.get("products"), list):
                item_count = len(payload["products"])
            elif isinstance(payload, list):
                item_count = len(payload)
            raw_txt = resp.text[:30000]
            return ProbeResult(
                url=url,
                can_fetch=True,
                can_fetch_final=True,
                http_status=200,
                final_url=final_url,
                content_type=content_type,
                json_ld_products=item_count,
                zar_prices_detected=len(ZAR_PRICE_RE.findall(raw_txt)),
                public_endpoints=[final_url] if item_count > 0 else [],
                coverage_hits=_coverage_signals(raw_txt),
                note=f"json_items={item_count}",
            )
        except Exception:
            pass

    # XML Sitemap response
    if "xml" in content_type.lower() or final_url.lower().split("?")[0].endswith(".xml"):
        try:
            root = ET.fromstring(resp.text)
            locs = [el.text.strip() for el in root.iter() if el.tag.endswith("loc") and el.text]
            interesting = [
                loc
                for loc in locs
                if any(
                    kw in loc.lower()
                    for kw in (".pdf", "brochure", "catalogue", "leaflet", "special", "stationery", "butter", "juice")
                )
            ][:10]
            return ProbeResult(
                url=url,
                can_fetch=True,
                can_fetch_final=True,
                http_status=200,
                final_url=final_url,
                content_type=content_type,
                pdf_links=[l for l in interesting if ".pdf" in l.lower()],
                public_endpoints=interesting,
                note=f"sitemap_locs={len(locs)}",
            )
        except Exception as exc:
            return ProbeResult(
                url=url,
                can_fetch=True,
                can_fetch_final=True,
                http_status=200,
                final_url=final_url,
                content_type=content_type,
                note=f"xml_parse_error:{type(exc).__name__}",
            )

    # HTML response
    html = resp.text
    marker = detect_anti_bot(html, resp.headers)
    if marker:
        return ProbeResult(
            url=url,
            can_fetch=True,
            can_fetch_final=True,
            http_status=200,
            final_url=final_url,
            content_type=content_type,
            anti_bot_detected=True,
            anti_bot_marker=marker,
            note=f"anti_bot:{marker}",
        )

    parsed_final = urlparse(final_url)
    origin = f"{parsed_final.scheme}://{parsed_final.netloc}"
    soup = BeautifulSoup(html, "html.parser")
    json_ld_count = _count_json_ld_products(soup)
    visible_text = soup.get_text(" ", strip=True)
    zar_count = len(ZAR_PRICE_RE.findall(visible_text))
    pdf_links = _extract_pdf_and_brochure_links(soup, final_url)
    platforms, endpoints = _detect_platform_and_endpoints(html, origin)
    hits = _coverage_signals(visible_text)

    browser_status: Optional[str] = None
    browser_json_ld = 0
    browser_dom = 0
    browser_zar = 0

    has_direct_pdf_link = any(pl.lower().split("?")[0].endswith(".pdf") for pl in pdf_links)
    if (
        allow_browser_fallback
        and browser_fetcher is not None
        and json_ld_count == 0
        and zar_count == 0
        and not has_direct_pdf_link
    ):
        rendered = browser_fetcher.fetch_rendered_html(final_url, wait_selector=browser_wait_selector)
        if rendered:
            browser_status = "rendered_200"
            rsoup = BeautifulSoup(rendered, "html.parser")
            browser_json_ld = _count_json_ld_products(rsoup)
            if browser_wait_selector:
                browser_dom = len(rsoup.select(browser_wait_selector))
            rtext = rsoup.get_text(" ", strip=True)
            browser_zar = len(ZAR_PRICE_RE.findall(rtext))
            for pl in _extract_pdf_and_brochure_links(rsoup, final_url):
                if pl not in pdf_links:
                    pdf_links.append(pl)
            for h in _coverage_signals(rtext):
                if h not in hits:
                    hits.append(h)
        else:
            browser_status = browser_fetcher.last_skip_reason or "browser_skipped"
            if browser_status.startswith("anti_bot:"):
                return ProbeResult(
                    url=url,
                    can_fetch=True,
                    can_fetch_final=True,
                    http_status=200,
                    final_url=final_url,
                    content_type=content_type,
                    anti_bot_detected=True,
                    anti_bot_marker=browser_status.split(":", 1)[1],
                    browser_probe_status=browser_status,
                    note=f"browser_{browser_status}",
                )

    return ProbeResult(
        url=url,
        can_fetch=True,
        can_fetch_final=True,
        http_status=200,
        final_url=final_url,
        content_type=content_type,
        json_ld_products=json_ld_count,
        zar_prices_detected=zar_count,
        pdf_links=pdf_links,
        public_endpoints=endpoints,
        platform_hints=platforms,
        browser_probe_status=browser_status,
        browser_json_ld_products=browser_json_ld,
        browser_dom_products=browser_dom,
        browser_zar_prices=browser_zar,
        coverage_hits=hits,
        note=f"html_bytes={len(html)}",
    )


def discover_retailer(
    spec: RetailerSpec,
    guard: RobotsGuard,
    timeout: float = 15.0,
    browser_fetcher: Any = None,
) -> dict[str, Any]:
    logger.info("Discovering %s (%s)...", spec.retailer_name, ", ".join(spec.origins))
    robots_infos: list[dict[str, Any]] = []
    candidate_urls: list[str] = []
    seen_urls: set[str] = set()

    def _add_url(u: str) -> None:
        if u not in seen_urls:
            seen_urls.add(u)
            candidate_urls.append(u)

    for extra in spec.extra_urls:
        _add_url(extra)

    for origin in spec.origins:
        info = guard.get_robots_info(origin)
        robots_infos.append(info)
        for path in STANDARD_PATHS:
            _add_url(f"{origin}{path}")
        for sm in info["sitemaps"][:2]:
            _add_url(sm)

    probed: list[ProbeResult] = []
    discovered_pdfs: list[dict[str, Any]] = []
    discovered_endpoints: list[str] = []
    discovered_platform_endpoints: list[str] = []
    seen_endpoint_probes: set[str] = set()
    browser_probes_used = 0
    origin_anti_bot_blocked: set[str] = set()

    for url in candidate_urls:
        parsed_u = urlparse(url)
        u_origin = f"{parsed_u.scheme}://{parsed_u.netloc}"
        if u_origin in origin_anti_bot_blocked:
            probed.append(
                ProbeResult(
                    url=url,
                    can_fetch=guard.can_fetch(url),
                    anti_bot_detected=True,
                    note="skipped_after_origin_anti_bot_gate",
                )
            )
            continue

        allow_browser = browser_fetcher is not None and browser_probes_used < 3 and not url.endswith(".xml")
        result = _probe_single_url(
            url,
            guard=guard,
            timeout=timeout,
            browser_fetcher=browser_fetcher,
            allow_browser_fallback=allow_browser,
            browser_wait_selector=spec.browser_wait_selector,
        )
        if result.browser_probe_status is not None:
            browser_probes_used += 1
        probed.append(result)

        if result.anti_bot_detected:
            origin_anti_bot_blocked.add(u_origin)

        for ep in result.public_endpoints:
            if ep not in discovered_endpoints:
                discovered_endpoints.append(ep)
            if (".json" in ep.lower() or "wp-json" in ep.lower()) and ep not in seen_endpoint_probes:
                seen_endpoint_probes.add(ep)
                discovered_platform_endpoints.append(ep)

        if result.pdf_extractable:
            discovered_pdfs.append(
                {
                    "url": result.final_url or result.url,
                    "pages": result.pdf_pages,
                    "zar_prices_detected": result.zar_prices_detected,
                    "coverage_hits": result.coverage_hits,
                }
            )
        for pl in result.pdf_links:
            if pl.lower().split("?")[0].endswith(".pdf") and pl not in seen_urls and len(discovered_pdfs) < 4:
                seen_urls.add(pl)
                pdf_res = _probe_single_url(pl, guard=guard, timeout=timeout)
                probed.append(pdf_res)
                if pdf_res.pdf_extractable:
                    discovered_pdfs.append(
                        {
                            "url": pdf_res.final_url or pdf_res.url,
                            "pages": pdf_res.pdf_pages,
                            "zar_prices_detected": pdf_res.zar_prices_detected,
                            "coverage_hits": pdf_res.coverage_hits,
                        }
                    )

    # Probe up to 2 discovered platform JSON endpoints (Shopify /products.json or WooCommerce store API)
    for ep in discovered_platform_endpoints[:2]:
        if ep not in seen_urls:
            seen_urls.add(ep)
            ep_res = _probe_single_url(ep, guard=guard, timeout=timeout)
            probed.append(ep_res)

    primary_robots = robots_infos[0]
    any_http_200 = any(p.http_status == 200 and p.can_fetch and p.can_fetch_final for p in probed)
    any_anti_bot = any(p.anti_bot_detected for p in probed)
    extractable_pdf = any(p.get("zar_prices_detected", 0) > 0 or (p.get("pages") or 0) > 0 for p in discovered_pdfs)
    extractable_web = any(
        p.http_status == 200
        and p.can_fetch
        and p.can_fetch_final
        and not p.anti_bot_detected
        and (
            p.json_ld_products > 0
            or p.zar_prices_detected > 0
            or p.browser_json_ld_products > 0
            or p.browser_dom_products > 0
            or p.browser_zar_prices > 0
        )
        for p in probed
    )

    if not any_http_200:
        if all(r["disallow_all"] for r in robots_infos):
            decision = "skipped"
            reason = f"robots.txt fail-closed/disallow_all ({primary_robots['reason']})"
        elif any(p.http_status in (401, 403, 429) or (p.http_status and p.http_status >= 500) for p in probed):
            statuses = sorted({p.http_status for p in probed if p.http_status is not None})
            decision = "skipped"
            reason = f"HTTP error statuses from Colab: {statuses}"
        else:
            decision = "skipped"
            reason = "No allowed URL returned HTTP 200"
    elif extractable_pdf or extractable_web:
        decision = "included"
        parts = []
        if extractable_pdf:
            parts.append(f"{len(discovered_pdfs)} extractable PDF(s)")
        if extractable_web:
            parts.append("compliant web/JSON-LD/JSON product data")
        reason = "Verified " + " + ".join(parts)
    elif any_anti_bot:
        decision = "skipped"
        markers = sorted({p.anti_bot_marker for p in probed if p.anti_bot_marker})
        reason = f"Anti-bot/CAPTCHA gate detected ({', '.join(markers)})"
    else:
        decision = "skipped"
        reason = "HTTP 200 reached on allowed pages, but no extractable ZAR product listings or PDFs found"

    coverage = sorted({hit for p in probed for hit in p.coverage_hits})
    return {
        "store_id": spec.store_id,
        "retailer_name": spec.retailer_name,
        "category_group": spec.category_group,
        "store_scope": spec.store_scope,
        "origins_checked": list(spec.origins),
        "robots_url": primary_robots["robots_url"],
        "robots_http_status": primary_robots["http_status"],
        "robots_reason": primary_robots["reason"],
        "sitemaps": [sm for r in robots_infos for sm in r["sitemaps"]],
        "robots_by_origin": robots_infos,
        "discovered_pdfs": discovered_pdfs,
        "discovered_endpoints": discovered_endpoints,
        "coverage_signals": coverage,
        "decision": decision,
        "reason": reason,
        "probed_urls": [asdict(p) for p in probed],
    }


def render_markdown_report(summary: dict[str, Any]) -> str:
    lines: list[str] = [
        "# Dealr Compliant Source Discovery Report",
        "",
        f"- **Generated at (SAST):** {summary['generated_at']}",
        f"- **User-Agent:** `{summary['user_agent']}`",
        f"- **Retailers checked:** {summary['total_retailers']} "
        f"(Included: {summary['included_count']}, Skipped: {summary['skipped_count']})",
        "",
        "## Summary Table",
        "",
        "| Retailer | Group | Scope | Primary `robots.txt` | Decision | PDFs / Endpoints | Reason |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]

    for r in summary["retailers"]:
        rob = f"{r['robots_http_status']} ({r['robots_reason']})"
        pdfs = len(r["discovered_pdfs"])
        eps = len(r["discovered_endpoints"])
        lines.append(
            f"| {r['retailer_name']} (`{r['store_id']}`) | {r['category_group']} | {r['store_scope']} | "
            f"{rob} | **{r['decision'].upper()}** | {pdfs} PDFs, {eps} endpoints | {r['reason']} |"
        )

    lines.extend(["", "## Retailer Probe Details", ""])
    for r in summary["retailers"]:
        lines.append(f"### {r['retailer_name']} (`{r['store_id']}`) — {r['decision'].upper()}")
        lines.append(f"- **Group / Scope:** {r['category_group']} / {r['store_scope']}")
        lines.append(f"- **Origins:** {', '.join(r['origins_checked'])}")
        for rob in r["robots_by_origin"]:
            lines.append(
                f"- **robots.txt (`{rob['robots_url']}`):** status={rob['http_status']} | "
                f"reason={rob['reason']} | sitemaps={len(rob['sitemaps'])}"
            )
        lines.append(f"- **Decision Reason:** {r['reason']}")
        if r["discovered_pdfs"]:
            lines.append("- **Discovered Extractable PDFs:**")
            for pdf in r["discovered_pdfs"]:
                lines.append(
                    f"  - {pdf['url']} (pages={pdf['pages']}, zar_prices={pdf['zar_prices_detected']}, hits={pdf['coverage_hits']})"
                )
        if r["coverage_signals"]:
            lines.append(f"- **Coverage Signals:** {', '.join(r['coverage_signals'])}")
        lines.append("- **Probed URLs:**")
        for p in r["probed_urls"]:
            flags = []
            if not p["can_fetch"]:
                flags.append("robots_disallowed")
            if p["can_fetch_final"] is False:
                flags.append("redirect_disallowed")
            if p["anti_bot_detected"]:
                flags.append(f"anti_bot={p['anti_bot_marker']}")
            if p["json_ld_products"]:
                flags.append(f"json_ld={p['json_ld_products']}")
            if p["zar_prices_detected"]:
                flags.append(f"zar_prices={p['zar_prices_detected']}")
            if p["browser_probe_status"]:
                flags.append(
                    f"browser={p['browser_probe_status']}(ld={p['browser_json_ld_products']},dom={p.get('browser_dom_products', 0)},zar={p['browser_zar_prices']})"
                )
            flag_str = ", ".join(flags) if flags else p["note"]
            lines.append(f"  - `{p['url']}` -> status={p['http_status']} | {flag_str}")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compliant SA grocery & stationery source discovery.")
    parser.add_argument("--out-json", default="data/discovery/source_discovery_summary.json")
    parser.add_argument("--out-md", default="data/discovery/SOURCE_DISCOVERY.md")
    parser.add_argument("--browser", action="store_true", help="Enable read-only Playwright probe for JS-rendered allowed pages.")
    parser.add_argument("--delay", type=float, default=0.8, help="Polite per-domain delay in seconds.")
    parser.add_argument("--timeout", type=float, default=15.0, help="HTTP timeout in seconds.")
    args = parser.parse_args()

    guard = RobotsGuard(min_delay_seconds=args.delay, timeout_seconds=min(args.timeout, 12.0))
    results: list[dict[str, Any]] = []

    if args.browser:
        from scrapers.core.browser import BrowserFetcher

        with BrowserFetcher(guard=guard, timeout_ms=20000, settle_ms=2500) as bf:
            for spec in RETAILERS:
                results.append(discover_retailer(spec, guard=guard, timeout=args.timeout, browser_fetcher=bf))
    else:
        for spec in RETAILERS:
            results.append(discover_retailer(spec, guard=guard, timeout=args.timeout, browser_fetcher=None))

    included = [r["store_id"] for r in results if r["decision"] == "included"]
    skipped = [r["store_id"] for r in results if r["decision"] == "skipped"]
    summary: dict[str, Any] = {
        "generated_at": datetime.now(SAST).isoformat(timespec="seconds"),
        "user_agent": DEFAULT_USER_AGENT,
        "total_retailers": len(results),
        "included_count": len(included),
        "skipped_count": len(skipped),
        "included_stores": included,
        "skipped_stores": skipped,
        "retailers": results,
    }

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    out_md = Path(args.out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(render_markdown_report(summary), encoding="utf-8")

    logger.info(
        "Discovery complete: %d included (%s), %d skipped (%s). Saved %s and %s.",
        len(included),
        ", ".join(included),
        len(skipped),
        ", ".join(skipped),
        out_json,
        out_md,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

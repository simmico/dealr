"""South African grocery and stationery store adapters (robots.txt-compliant)."""

from __future__ import annotations

import base64
import hashlib
import json
import re
from typing import Optional
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from contracts.python.models import PriceSnapshot
from scrapers.core.base import BaseStoreAdapter, now_sast_iso
from scrapers.core.parsing import clean_product_url, parse_multibuy_deal, parse_zar_price

# Verified South African GS1 EAN-13 prefixes (longest match first).
# 6001008 maps to SPAR own-brand so should_exclude_house_brand filters it cleanly.
SA_GTIN_BRAND_PREFIXES: tuple[tuple[str, str], ...] = (
    ("6009710720622", "Lay's"),
    ("600971072", "Simba"),
    ("600971039", "Stork"),
    ("6001008", "SPAR"),
    ("6001019", "Baby Soft"),
    ("6001049", "Parmalat"),
    ("6001056", "Bakers"),
    ("6001069", "Black Cat"),
    ("6001087", "Sunlight"),
    ("6001231", "Tastic"),
    ("6001240", "Liqui-Fruit"),
    ("6001299", "Clover"),
    ("6001306", "Sunfoil"),
)


def _decode_spar_gtin(img_src: Optional[str]) -> Optional[str]:
    """Decode the 13-digit EAN-13 barcode embedded in SPAR CDN image URLs."""
    if not img_src or "/cdn/images/" not in img_src:
        return None
    tok = img_src.split("/cdn/images/")[-1].split("?")[0].strip()
    pad = "=" * ((4 - len(tok) % 4) % 4)
    try:
        decoded = base64.b64decode(tok + pad).decode("utf-8", errors="ignore")
    except Exception:
        return None
    match = re.search(r"\b(\d{13})\b", decoded)
    return match.group(1) if match else None


def _brand_from_gtin(gtin: Optional[str]) -> Optional[str]:
    if not gtin:
        return None
    for prefix, brand_name in SA_GTIN_BRAND_PREFIXES:
        if gtin.startswith(prefix):
            return brand_name
    return None


class WoolworthsAdapter(BaseStoreAdapter):
    store_id = "woolworths"
    store_name = "Woolworths"
    base_url = "https://www.woolworths.co.za"
    default_loyalty_program = "WRewards"
    requires_browser = True
    wait_selector = "article[data-testid='product-card']"
    seed_urls = [
        "https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs",
        "https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs/milk",
        "https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs/milk/fresh-milk",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/long-life-milk-dairy-alternatives/long-life-milk/full-cream",
        "https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs/eggs",
        "https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs/butter-margarine",
        "https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs/cheese",
        "https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs/yoghurt",
        "https://www.woolworths.co.za/browse/food-south-africa/bakery/bread-rolls",
        "https://www.woolworths.co.za/browse/food-south-africa/bakery/biscuits-rusks-and-crackers",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/jams-honey-spreads/nut-butters",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/cans-jars-packaged-foods",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/oils-vinegars",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/pasta-rice-noodles",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/grains-legumes-seeds-powders",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/sugar-flour-baking",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/breakfast-cereals-bars",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/condiments-sauces-pastes",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/salad-dressings-mayo",
        "https://www.woolworths.co.za/browse/food-south-africa/pantry/coffee-tea-hot-drinks",
        "https://www.woolworths.co.za/browse/food-south-africa/beverages-juices/fruit-vegetable-juices",
        "https://www.woolworths.co.za/browse/food-south-africa/beverages-juices/fruit-vegetable-juices/boxed-juices",
        "https://www.woolworths.co.za/browse/food-south-africa/beverages-juices/sodas",
        "https://www.woolworths.co.za/browse/food-south-africa/beverages-juices/water-ice-blocks",
        "https://www.woolworths.co.za/browse/food-south-africa/chocolates-sweets-snacks/chips-dips/potato-chips",
        "https://www.woolworths.co.za/browse/food-south-africa/frozen-food/poultry",
        "https://www.woolworths.co.za/browse/food-south-africa/frozen-food/chips-rice-potatoes",
        "https://www.woolworths.co.za/browse/food-south-africa/frozen-food/vegetables",
        "https://www.woolworths.co.za/browse/food-south-africa/cleaning/washing-powder-detergents",
        "https://www.woolworths.co.za/browse/food-south-africa/cleaning/dishwashing",
        "https://www.woolworths.co.za/browse/food-south-africa/cleaning/disinfectant-bleach",
        "https://www.woolworths.co.za/browse/food-south-africa/cleaning/bathroom-toilet-cleaners",
        "https://www.woolworths.co.za/browse/food-south-africa/household/refuse-bags-liners",
        "https://www.woolworths.co.za/browse/food-south-africa/household/toilet-paper-wipes",
        "https://www.woolworths.co.za/browse/food-south-africa/toiletries-health/oral-care",
        "https://www.woolworths.co.za/browse/food-south-africa/toiletries-health/bath-shower-soap",
        "https://www.woolworths.co.za/browse/food-south-africa/toiletries-health/body-care",
        "https://www.woolworths.co.za/browse/food-south-africa/toiletries-health/hair-care",
    ]
    spotlight_seed_urls = [
        "https://www.woolworths.co.za/browse/online-feature-south-africa/kids/school-uniforms/stationery",
        "https://www.woolworths.co.za/browse/online-feature-south-africa/kids/school-uniforms/lunchboxes-bottles",
        "https://www.woolworths.co.za/browse/food-south-africa/kids/kids-lunchboxes-bottles",
        "https://www.woolworths.co.za/browse/online-feature-south-africa/homeware/home-gifting/stationery",
    ]
    card_selectors = ["article[data-testid='product-card']"]
    title_selectors = [
        "[data-testid='product-card-title']",
        "[data-testid='product-title']",
        "h2",
        "h3",
        "a[title]",
        "a[href]",
    ]
    price_selectors = [
        "[data-testid='product-card-price'] strong",
        "[data-testid='product-card-price']",
    ]
    promo_selectors = ["[data-testid*='promo']", "[data-testid*='badge']", "[class*='promo']"]
    link_selectors = ["a[href]"]
    image_selectors = ["img[src]", "img[data-src]"]


class CheckersAdapter(BaseStoreAdapter):
    store_id = "checkers"
    store_name = "Checkers"
    base_url = "https://www.checkers.co.za"
    default_loyalty_program = "Xtra Savings"
    seed_urls = [
        "https://www.checkers.co.za/c-2256/All-Departments/Food/Milk-Butter-and-Eggs",
    ]


class PicknPayAdapter(BaseStoreAdapter):
    store_id = "picknpay"
    store_name = "Pick n Pay"
    base_url = "https://www.pnp.co.za"
    default_loyalty_program = "Smart Shopper"
    requires_browser = True
    wait_selector = "ui-product-grid-item, .product-grid-item, [class*='product-card']"
    seed_urls = [
        "https://www.pnp.co.za/c/pnpbase?q=%3Arelevance%3Acategory%3Amilk-dairy-and-eggs",
        "https://www.pnp.co.za/c/pnpbase?q=%3Arelevance%3Acategory%3Afood-cupboard",
    ]
    card_selectors = ["ui-product-grid-item", ".product-grid-item", "article"]
    title_selectors = [".product-grid-item__info-container__name", "h3", "h2", "a"]
    price_selectors = [".price", "[class*='price']"]
    promo_selectors = [".promotion", "[class*='smart-shopper']", "[class*='promo']"]
    link_selectors = ["a[href*='/p/']", "a[href]"]
    image_selectors = ["img[src]", "img[data-src]"]


class MakroAdapter(BaseStoreAdapter):
    store_id = "makro"
    store_name = "Makro"
    base_url = "https://www.makro.co.za"
    default_loyalty_program = "mCard"
    requires_browser = True
    wait_selector = "[data-id], a[href*='/p/']"
    seed_urls = [
        "https://www.makro.co.za/food-beverages/c/f",
    ]
    card_selectors = ["[data-id]", "div[class*='product']"]
    title_selectors = ["a[title]", "h2", "h3"]
    price_selectors = ["[class*='price']"]
    promo_selectors = ["[class*='promo']", "[class*='mcard']"]
    link_selectors = ["a[href*='/p/']", "a[href]"]
    image_selectors = ["img[src]"]


class AmazonZAAdapter(BaseStoreAdapter):
    store_id = "amazon_za"
    store_name = "Amazon.co.za"
    base_url = "https://www.amazon.co.za"
    default_loyalty_program = None
    seed_urls = [
        "https://www.amazon.co.za/gp/bestsellers/grocery",
    ]


class WalmartSAAdapter(BaseStoreAdapter):
    store_id = "walmart_sa"
    store_name = "Walmart SA"
    base_url = "https://www.walmart.co.za"
    default_loyalty_program = None
    requires_browser = True
    wait_selector = "[class*='product'], article"
    seed_urls = [
        "https://www.walmart.co.za/grocery",
    ]
    card_selectors = ["article", "[class*='product-card']", "[class*='product']"]
    title_selectors = ["h2", "h3", "a[title]"]
    price_selectors = ["[class*='price']"]
    promo_selectors = ["[class*='promo']", "[class*='rollback']"]
    link_selectors = ["a[href]"]
    image_selectors = ["img[src]"]


class SparAdapter(BaseStoreAdapter):
    store_id = "spar"
    store_name = "SPAR"
    base_url = "https://www.spar.co.za"
    default_loyalty_program = None
    requires_browser = False
    seed_urls = [
        "https://www.spar.co.za/national-specials",
        "https://www.spar.co.za/regional-specials/NR",
    ]

    def parse_dom_products(
        self,
        html: str,
        page_url: str,
        run_id: str,
        category_raw: str = "Groceries",
    ) -> list[PriceSnapshot]:
        soup = BeautifulSoup(html, "html.parser")
        cards = soup.select("a[class*='_card_']")
        if not cards:
            return []

        fetched_at = now_sast_iso()
        snapshots: list[PriceSnapshot] = []
        seen: set[tuple[str, str]] = set()
        canonical_page_url = clean_product_url(page_url)

        for card in cards:
            title_el = card.select_one("span[class*='_title_']")
            title_part = title_el.get_text(" ", strip=True) if title_el else ""
            if not title_part:
                continue

            pack_el = card.select_one("div[class*='_bodyCopy_']")
            pack_part = pack_el.get_text(" ", strip=True) if pack_el else ""
            raw_title = (
                f"{title_part} {pack_part}".strip()
                if pack_part and pack_part.lower() not in title_part.lower()
                else title_part
            )

            price_el = card.select_one("span[class*='_price_']")
            price_val = parse_zar_price(price_el.get_text(" ", strip=True) if price_el else "")
            if not price_val or price_val <= 0:
                continue

            price_label_el = card.select_one("span[class*='_priceLabel_']")
            price_label_text = price_label_el.get_text(" ", strip=True) if price_label_el else ""

            label_el = card.select_one("span[class*='_label_']")
            label_text = label_el.get_text(" ", strip=True) if label_el else ""
            has_rewards_icon = any(
                "rewards" in str(img.get("src") or "").lower()
                for img in card.select("img[src]")
            )

            savings: Optional[float] = None
            save_match = re.search(r"save\s+r\s*([0-9]+(?:[.,][0-9]{1,2})?)", label_text, re.IGNORECASE)
            if save_match:
                savings = parse_zar_price(save_match.group(1))

            mb_qty: Optional[int] = None
            mb_total: Optional[float] = None
            mb_unit: Optional[float] = None
            if price_label_text:
                mb_qty, mb_total, mb_unit = parse_multibuy_deal(f"{price_label_text} R {price_val:.2f}")

            regular_price = price_val
            promo_price: Optional[float] = None
            promo_label: Optional[str] = None
            if mb_qty and mb_total and mb_unit:
                regular_price = round((price_val + (savings or 0.0)) / mb_qty, 2)
                promo_price = None
                promo_label = f"{price_label_text} R {price_val:.2f}"
                if has_rewards_icon:
                    promo_label = f"SPAR Rewards {promo_label}"
            elif savings and savings > 0:
                regular_price = round(price_val + savings, 2)
                promo_price = price_val
                promo_label = f"SPAR Rewards {label_text}".strip() if has_rewards_icon else label_text
            elif label_text:
                promo_label = f"SPAR Rewards {label_text}".strip() if has_rewards_icon else label_text

            href = str(card.get("href") or "").strip()
            if href and href != "/spar2u-app":
                url = clean_product_url(urljoin(self.base_url, href))
            else:
                url = canonical_page_url

            img_el = card.select_one("figure img[src], img[src]")
            img_src = None
            if img_el and img_el.get("src"):
                img_src = urljoin(self.base_url, str(img_el["src"]))

            gtin = _decode_spar_gtin(img_src)
            inferred_brand = _brand_from_gtin(gtin)

            dedupe_key = (url, raw_title.lower())
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)

            digest = hashlib.sha1(f"{run_id}:spar:{url}:{raw_title}".encode("utf-8")).hexdigest()[:12]
            snapshots.append(
                PriceSnapshot(
                    snapshot_id=f"snap-spar-{digest}",
                    run_id=run_id,
                    store_id="spar",
                    source_url=url,
                    sku_or_gtin=gtin,
                    raw_title=raw_title,
                    brand=inferred_brand,
                    category_raw=category_raw,
                    pack_size_raw=pack_part or raw_title,
                    currency="ZAR",
                    regular_price=regular_price,
                    promo_price=promo_price,
                    promo_label=promo_label,
                    multibuy_qty=mb_qty,
                    multibuy_total_zar=mb_total,
                    multibuy_unit_zar=mb_unit,
                    loyalty_program=None,
                    in_stock=True,
                    image_url=img_src,
                    fetched_at=fetched_at,
                )
            )
        return snapshots


class WaltonsAdapter(BaseStoreAdapter):
    store_id = "waltons"
    store_name = "Waltons"
    base_url = "https://www.waltons.co.za"
    default_loyalty_program = None
    requires_browser = False
    seed_urls = [
        "https://www.waltons.co.za/specials",
        "https://www.waltons.co.za/specials?page=2",
    ]
    spotlight_seed_urls = [
        "https://www.waltons.co.za/specials",
        "https://www.waltons.co.za/specials?page=2",
        "https://www.waltons.co.za/shop/office-supplies/filing-systems-accessories/folders-pocket-files",
        "https://www.waltons.co.za/shop/stationery-school-crafts/diaries-books-notepads/hard-cover-exercise-books",
        "https://www.waltons.co.za/shop/stationery-school-crafts/diaries-books-notepads/exam-pads",
        "https://www.waltons.co.za/shop/stationery-school-crafts/writing-instruments/colouring-pencils-for-kids-adults",
        "https://www.waltons.co.za/shop/stationery-school-crafts/writing-instruments/wax-crayons-for-school",
        "https://www.waltons.co.za/shop/stationery-school-crafts/writing-instruments/pencils-mechanical-pencils-leads",
        "https://www.waltons.co.za/shop/stationery-school-crafts/stationery-essentials/erasers",
        "https://www.waltons.co.za/shop/stationery-school-crafts/stationery-essentials/sharpeners",
        "https://www.waltons.co.za/shop/stationery-school-crafts/adhesives/glue-glue-sticks",
        "https://www.waltons.co.za/shop/stationery-school-crafts/writing-instruments/ballpoint-gel-pens-refills",
        "https://www.waltons.co.za/shop/stationery-school-crafts/writing-instruments/highlighters",
        "https://www.waltons.co.za/shop/stationery-school-crafts/stationery-essentials/rulers-stencils",
        "https://www.waltons.co.za/shop/stationery-school-crafts/stationery-essentials/scissors",
        "https://www.waltons.co.za/shop/stationery-school-crafts/learning-scholastic-tools/maths-sets",
        "https://www.waltons.co.za/shop/stationery-school-crafts/stationery-essentials/book-covers-plastic-wraps",
        "https://www.waltons.co.za/shop/stationery-school-crafts/stationery-essentials/pencil-bags-cases",
        "https://www.waltons.co.za/shop/stationery-school-crafts/school-bags-lunchware/lunch-boxes-cooler-bags",
    ]

    def _extract_inertia_products(self, soup: BeautifulSoup) -> list[dict]:
        app_el = soup.select_one("#app[data-page]")
        if app_el and app_el.get("data-page"):
            try:
                payload = json.loads(str(app_el["data-page"]))
                products = payload.get("props", {}).get("products", {})
                if isinstance(products, dict) and isinstance(products.get("data"), list):
                    return products["data"]
            except json.JSONDecodeError:
                pass

        for script in soup.find_all("script"):
            raw = (script.string or "").strip()
            if '"component":"Products"' not in raw and '"products":' not in raw:
                continue
            try:
                payload = json.loads(raw)
                products = payload.get("props", {}).get("products", {})
                if isinstance(products, dict) and isinstance(products.get("data"), list):
                    return products["data"]
            except json.JSONDecodeError:
                continue
        return []

    def parse_dom_products(
        self,
        html: str,
        page_url: str,
        run_id: str,
        category_raw: str = "Stationery",
    ) -> list[PriceSnapshot]:
        soup = BeautifulSoup(html, "html.parser")
        items = self._extract_inertia_products(soup)
        if not items:
            return []

        fetched_at = now_sast_iso()
        snapshots: list[PriceSnapshot] = []
        seen: set[tuple[str, str]] = set()

        for item in items:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            slug = str(item.get("slug") or "").strip()
            if not title or not slug:
                continue

            price_obj = item.get("price") or {}
            if not isinstance(price_obj, dict):
                continue
            min_price = parse_zar_price(price_obj.get("min"))
            if min_price is None or min_price <= 0:
                continue

            was_price = parse_zar_price(price_obj.get("was"))
            regular_price = was_price if (was_price and was_price > min_price) else min_price
            promo_price = min_price if (was_price and was_price > min_price) else None
            off_pct = price_obj.get("off")
            promo_label = f"Save {off_pct}%" if (promo_price and off_pct) else None

            url = clean_product_url(urljoin(self.base_url, f"/buy/{slug.lstrip('/')}"))
            dedupe_key = (url, title.lower())
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)

            sku = item.get("sku")
            brand = item.get("brand")
            image_url = item.get("image")
            in_stock = bool(item.get("in_stock", True))

            digest = hashlib.sha1(f"{run_id}:waltons:{url}:{title}".encode("utf-8")).hexdigest()[:12]
            snapshots.append(
                PriceSnapshot(
                    snapshot_id=f"snap-waltons-{digest}",
                    run_id=run_id,
                    store_id="waltons",
                    source_url=url,
                    sku_or_gtin=str(sku).strip() if sku else None,
                    raw_title=title,
                    brand=str(brand).strip() if brand else None,
                    category_raw=category_raw,
                    pack_size_raw=title,
                    currency="ZAR",
                    regular_price=regular_price,
                    promo_price=promo_price,
                    promo_label=promo_label,
                    loyalty_program=None,
                    in_stock=in_stock,
                    image_url=str(image_url) if image_url else None,
                    fetched_at=fetched_at,
                )
            )
        return snapshots


class StationeryOnlineAdapter(BaseStoreAdapter):
    store_id = "stationeryonline"
    store_name = "Stationery Online"
    base_url = "https://www.stationeryonline.co.za"
    default_loyalty_program = None
    requires_browser = False
    seed_urls = [
        "https://www.stationeryonline.co.za/back-to-school",
        "https://www.stationeryonline.co.za/products?page=1",
    ]
    spotlight_seed_urls = [
        "https://www.stationeryonline.co.za/back-to-school",
        "https://www.stationeryonline.co.za/products?page=1",
        "https://www.stationeryonline.co.za/products?page=2",
        "https://www.stationeryonline.co.za/products?page=3",
    ]
    card_selectors = ["article[class*='_card']", "article"]
    title_selectors = ["h3", "h2", "a[href*='/products/']"]
    price_selectors = ["[class*='_price']", "[class*='price']"]
    promo_selectors = ["[class*='_badge']", "[class*='sale']"]
    link_selectors = ["a[href^='/products/']", "a[href]"]
    image_selectors = ["img[src]"]


class CrazyStoreAdapter(BaseStoreAdapter):
    store_id = "crazystore"
    store_name = "The Crazy Store"
    base_url = "https://www.crazystore.co.za"
    default_loyalty_program = None
    requires_browser = False
    seed_urls = [
        "https://www.crazystore.co.za/promotions/",
    ]
    spotlight_seed_urls = [
        "https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/",
        "https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/?page=2",
        "https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/?page=3",
        "https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/?page=4",
        "https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/?page=5",
        "https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/?page=6",
        "https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/ballpens/",
        "https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/office-school-accessories/",
        "https://www.crazystore.co.za/products/stationery-arts-and-crafts/arts-crafts/arts-crafts/",
        "https://www.crazystore.co.za/promotions/",
    ]

    def parse_dom_products(
        self,
        html: str,
        page_url: str,
        run_id: str,
        category_raw: str = "Stationery",
    ) -> list[PriceSnapshot]:
        soup = BeautifulSoup(html, "html.parser")
        cards = [
            el for el in soup.select("div.bg-white")
            if el.find("a", href=re.compile(r"^/products/")) and el.select_one("p.font-bold")
        ]
        if not cards:
            return []

        fetched_at = now_sast_iso()
        snapshots: list[PriceSnapshot] = []
        seen: set[tuple[str, str]] = set()

        for card in cards:
            link_el = card.select_one("a[href^='/products/']")
            if not link_el or not link_el.get("href"):
                continue
            url = clean_product_url(urljoin(self.base_url, str(link_el["href"])))

            title_el = card.select_one("p.line-clamp-2") or card.select_one("p")
            img_el = card.select_one("img")
            title = (
                title_el.get_text(" ", strip=True)
                if title_el
                else str(img_el.get("alt") or "").strip() if img_el else ""
            )
            if not title:
                continue

            price_texts = [p.get_text(" ", strip=True) for p in card.select("p.font-bold, span[class*='line-through']")]
            parsed_prices = [p for p in (parse_zar_price(t) for t in price_texts) if p and p > 0]
            if not parsed_prices:
                continue

            regular_price = max(parsed_prices)
            min_price = min(parsed_prices)
            promo_price = min_price if min_price < regular_price else None

            img_src = None
            if img_el and img_el.get("src"):
                raw_src = str(img_el["src"])
                if "placeholder" not in raw_src.lower():
                    img_src = urljoin(self.base_url, raw_src)

            dedupe_key = (url, title.lower())
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)

            digest = hashlib.sha1(f"{run_id}:crazystore:{url}:{title}".encode("utf-8")).hexdigest()[:12]
            snapshots.append(
                PriceSnapshot(
                    snapshot_id=f"snap-crazystore-{digest}",
                    run_id=run_id,
                    store_id="crazystore",
                    source_url=url,
                    sku_or_gtin=None,
                    raw_title=title,
                    brand=None,
                    category_raw=category_raw,
                    pack_size_raw=title,
                    currency="ZAR",
                    regular_price=regular_price,
                    promo_price=promo_price,
                    promo_label="Promotion" if ("promotions" in page_url or promo_price) else None,
                    loyalty_program=None,
                    in_stock=True,
                    image_url=img_src,
                    fetched_at=fetched_at,
                )
            )
        return snapshots


class WestPackAdapter(BaseStoreAdapter):
    store_id = "westpack"
    store_name = "West Pack Lifestyle"
    base_url = "https://www.westpacklifestyle.co.za"
    default_loyalty_program = None
    requires_browser = True
    wait_selector = "vogi-portal-article-card"
    seed_urls = [
        "https://www.westpacklifestyle.co.za/",
    ]
    spotlight_seed_urls = [
        "https://www.westpacklifestyle.co.za/brands/bic--219",
        "https://www.westpacklifestyle.co.za/brands/butterfly--181",
        "https://www.westpacklifestyle.co.za/brands/croxley--222",
        "https://www.westpacklifestyle.co.za/brands/pritt--185",
        "https://www.westpacklifestyle.co.za/brands/addis--109",
        "https://www.westpacklifestyle.co.za/brands/sistema--15",
        "https://www.westpacklifestyle.co.za/brands/treeline--149",
        "https://www.westpacklifestyle.co.za/brands/stabilo--23",
        "https://www.westpacklifestyle.co.za/",
    ]
    card_selectors = ["vogi-portal-article-card"]
    title_selectors = ["a.article-name", "mat-card-title"]
    price_selectors = ["div.normal", "div.promo", ".price-container"]
    promo_selectors = ["div.promo"]
    link_selectors = ["a.article-name[href]", "a[href^='/product/']"]
    image_selectors = ["img[src]"]


class DischemAdapter(BaseStoreAdapter):
    store_id = "dischem"
    store_name = "Dis-Chem"
    base_url = "https://www.dischem.co.za"
    default_loyalty_program = "Benefit"
    requires_browser = False
    seed_urls = [
        "https://www.dischem.co.za/shop-by-department/personal-care/toiletries/oral-care",
        "https://www.dischem.co.za/shop-by-department/personal-care/toiletries/bath-and-shower",
        "https://www.dischem.co.za/shop-by-department/personal-care/toiletries/body-moisturisers",
        "https://www.dischem.co.za/shop-by-department/personal-care/toiletries/deodorants",
        "https://www.dischem.co.za/shop-by-department/men-s/deodorants/roll-on",
        "https://www.dischem.co.za/shop-by-department/men-s/deodorants/body-sprays",
        "https://www.dischem.co.za/shop-by-department/personal-care/hair-care/wash-and-care",
        "https://www.dischem.co.za/shop-by-department/personal-care/hair-care",
        "https://www.dischem.co.za/shop-by-department/personal-care/toiletries/intimate-care",
        "https://www.dischem.co.za/shop-by-department/baby-child/nappies-wipes-accessories",
    ]
    card_selectors = ["li.product-item"]
    title_selectors = ["a.product-item-link"]
    price_selectors = ["span.price"]
    promo_selectors = [".promo-badge", ".amasty-label-text", ".product-label", ".badge"]
    link_selectors = ["a.product-item-link"]
    image_selectors = ["img.product-image-photo"]

    def parse_dom_products(
        self,
        html: str,
        page_url: str,
        run_id: str,
        category_raw: str = "personal-care",
    ) -> list[PriceSnapshot]:
        soup = BeautifulSoup(html, "html.parser")
        cards = soup.select("li.product-item, div.product-item-info")
        if not cards:
            return []

        fetched_at = now_sast_iso()
        snapshots: list[PriceSnapshot] = []
        seen: set[tuple[str, str]] = set()

        for card in cards:
            link_el = card.select_one("a.product-item-link")
            if not link_el or not link_el.get("href"):
                continue
            title = link_el.get_text(" ", strip=True)
            url = clean_product_url(urljoin(self.base_url, str(link_el["href"])))
            if not title or not url:
                continue

            special_el = card.select_one(".special-price span.price")
            old_el = card.select_one(".old-price span.price")
            any_price_el = card.select_one("span.price")

            special_price = parse_zar_price(special_el.get_text(strip=True)) if special_el else None
            old_price = parse_zar_price(old_el.get_text(strip=True)) if old_el else None
            fallback_price = parse_zar_price(any_price_el.get_text(strip=True)) if any_price_el else None

            if special_price and old_price and special_price < old_price:
                regular_price = old_price
                promo_price = special_price
            else:
                regular_price = old_price or special_price or fallback_price
                promo_price = None

            if regular_price is None or regular_price <= 0:
                continue

            dedupe_key = (url, title.lower())
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)

            promo_el = card.select_one(".promo-badge, .amasty-label-text, .product-label, .badge")
            promo_label = promo_el.get_text(" ", strip=True) if promo_el else None
            loyalty = self.detect_loyalty_program(f"{title} {promo_label or ''}")

            img_el = card.select_one("img.product-image-photo")
            img_src = None
            if img_el:
                raw_img = img_el.get("src") or img_el.get("data-src")
                if raw_img:
                    img_src = urljoin(self.base_url, str(raw_img))

            digest = hashlib.sha1(f"{run_id}:dischem:{url}:{title}".encode("utf-8")).hexdigest()[:12]
            snapshots.append(
                PriceSnapshot(
                    snapshot_id=f"snap-dischem-{digest}",
                    run_id=run_id,
                    store_id="dischem",
                    source_url=url,
                    raw_title=title,
                    brand=None,
                    category_raw=category_raw,
                    pack_size_raw=title,
                    currency="ZAR",
                    regular_price=regular_price,
                    promo_price=promo_price,
                    promo_label=promo_label,
                    loyalty_program=loyalty,
                    in_stock=True,
                    image_url=img_src,
                    fetched_at=fetched_at,
                )
            )
        return snapshots


ADAPTER_REGISTRY: dict[str, type[BaseStoreAdapter]] = {
    "woolworths": WoolworthsAdapter,
    "checkers": CheckersAdapter,
    "picknpay": PicknPayAdapter,
    "makro": MakroAdapter,
    "amazon_za": AmazonZAAdapter,
    "walmart_sa": WalmartSAAdapter,
    "spar": SparAdapter,
    "waltons": WaltonsAdapter,
    "stationeryonline": StationeryOnlineAdapter,
    "crazystore": CrazyStoreAdapter,
    "westpack": WestPackAdapter,
    "dischem": DischemAdapter,
}

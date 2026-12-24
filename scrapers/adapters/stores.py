"""v1 South African grocery store adapters with Playwright DOM selectors where allowed."""

from __future__ import annotations

from scrapers.core.base import BaseStoreAdapter


class WoolworthsAdapter(BaseStoreAdapter):
    store_id = "woolworths"
    store_name = "Woolworths"
    base_url = "https://www.woolworths.co.za"
    default_loyalty_program = "WRewards"
    requires_browser = True
    wait_selector = "article, .product-list__item, [class*='product-card']"
    seed_urls = [
        "https://www.woolworths.co.za/cat/Food/Milk-Dairy-Eggs/_/N-1z13sk5",
        "https://www.woolworths.co.za/cat/Food/Food-Cupboard/_/N-1z13sji",
    ]
    card_selectors = [".product-list__item", "article.product-card", "[data-testid='product-card']"]
    title_selectors = [".range--title", "h2", "h3", "a[title]"]
    price_selectors = [".price", "[class*='price']"]
    promo_selectors = [".promo", "[class*='promo']", "[class*='wrewards']"]
    link_selectors = ["a[href*='/prod/']", "a[href]"]
    image_selectors = ["img[src]", "img[data-src]"]


class CheckersAdapter(BaseStoreAdapter):
    store_id = "checkers"
    store_name = "Checkers"
    base_url = "https://www.checkers.co.za"
    default_loyalty_program = "Xtra Savings"
    # Note: checkers.co.za disallows automated category crawling in robots.txt;
    # RobotsGuard automatically respects this. Use scrapers/import_csv.py for Checkers specials.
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


ADAPTER_REGISTRY: dict[str, type[BaseStoreAdapter]] = {
    "woolworths": WoolworthsAdapter,
    "checkers": CheckersAdapter,
    "picknpay": PicknPayAdapter,
    "makro": MakroAdapter,
    "amazon_za": AmazonZAAdapter,
    "walmart_sa": WalmartSAAdapter,
}

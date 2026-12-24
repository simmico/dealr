"""v1 South African grocery store adapters."""

from __future__ import annotations

from scrapers.core.base import BaseStoreAdapter


class WoolworthsAdapter(BaseStoreAdapter):
    store_id = "woolworths"
    store_name = "Woolworths"
    base_url = "https://www.woolworths.co.za"
    default_loyalty_program = "WRewards"
    seed_urls = [
        "https://www.woolworths.co.za/cat/Food/Milk-Dairy-Eggs/_/N-1z13sk5",
        "https://www.woolworths.co.za/cat/Food/Food-Cupboard/_/N-1z13sji",
    ]


class CheckersAdapter(BaseStoreAdapter):
    store_id = "checkers"
    store_name = "Checkers"
    base_url = "https://www.checkers.co.za"
    default_loyalty_program = "Xtra Savings"
    seed_urls = [
        "https://www.checkers.co.za/c-2256/All-Departments/Food/Milk-Butter-and-Eggs",
        "https://www.checkers.co.za/c-2256/All-Departments/Food/Food-Cupboard",
    ]


class PicknPayAdapter(BaseStoreAdapter):
    store_id = "picknpay"
    store_name = "Pick n Pay"
    base_url = "https://www.pnp.co.za"
    default_loyalty_program = "Smart Shopper"
    seed_urls = [
        "https://www.pnp.co.za/c/pnpbase?q=%3Arelevance%3Acategory%3Amilk-dairy-and-eggs",
        "https://www.pnp.co.za/c/pnpbase?q=%3Arelevance%3Acategory%3Afood-cupboard",
    ]


class MakroAdapter(BaseStoreAdapter):
    store_id = "makro"
    store_name = "Makro"
    base_url = "https://www.makro.co.za"
    default_loyalty_program = "mCard"
    seed_urls = [
        "https://www.makro.co.za/food/c/1",
        "https://www.makro.co.za/household/c/2",
    ]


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
    seed_urls = [
        "https://www.walmart.co.za/grocery",
    ]


ADAPTER_REGISTRY: dict[str, type[BaseStoreAdapter]] = {
    "woolworths": WoolworthsAdapter,
    "checkers": CheckersAdapter,
    "picknpay": PicknPayAdapter,
    "makro": MakroAdapter,
    "amazon_za": AmazonZAAdapter,
    "walmart_sa": WalmartSAAdapter,
}

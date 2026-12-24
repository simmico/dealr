"""Normalization helpers: category mapping, house-brand rules, and staple key extraction."""

from __future__ import annotations

import re
from typing import Optional

from contracts.python.models import CategoryId, PriceSnapshot

NON_WOOLWORTHS_HOUSE_BRANDS = {
    "no name",
    "pnp",
    "pick n pay",
    "ritebrand",
    "housebrand",
    "house brand",
    "simple truth",
    "forage and feast",
    "forage & feast",
    "makro",
    "m-choice",
    "great value",
}

WOOLWORTHS_BRANDS = {"woolworths", "woolies", "ww"}


def is_woolworths_house_brand(snapshot: PriceSnapshot) -> bool:
    brand = (snapshot.brand or "").strip().lower()
    title_lower = snapshot.raw_title.lower()
    if snapshot.store_id != "woolworths":
        return False
    return brand in WOOLWORTHS_BRANDS or title_lower.startswith("woolworths ")


def should_exclude_house_brand(snapshot: PriceSnapshot) -> bool:
    """Skip generic store house brands, except Woolworths own-brand staples."""
    if snapshot.store_id == "woolworths":
        return False
    brand = (snapshot.brand or "").strip().lower()
    if brand in NON_WOOLWORTHS_HOUSE_BRANDS:
        return True
    title_lower = snapshot.raw_title.lower()
    return any(title_lower.startswith(f"{hb} ") for hb in NON_WOOLWORTHS_HOUSE_BRANDS)


def normalize_category(category_raw: str, title: str) -> CategoryId:
    haystack = f"{category_raw} {title}".lower()
    if "peanut butter" in haystack:
        return "pantry"
    if any(k in haystack for k in ("milk", "egg", "butter", "cheese", "yoghurt", "dairy", "cream")):
        return "dairy-eggs"
    if any(k in haystack for k in ("coffee", "tea", "rooibos", "juice", "cola", "soda", "water", "beverage", "drink")):
        return "beverages"
    if any(k in haystack for k in ("washing", "detergent", "toilet", "dish", "bleach", "household", "laundry")):
        return "household"
    if any(k in haystack for k in ("bread", "bun", "rusk", "bakery", "roll")):
        return "bakery"
    if any(k in haystack for k in ("frozen", "ice cream", "peas", "chips frozen")):
        return "frozen"
    if any(k in haystack for k in ("soap", "shampoo", "toothpaste", "nappies", "personal")):
        return "personal-care"
    if any(
        k in haystack
        for k in (
            "stationery",
            "counter book",
            "exercise book",
            "pencil",
            "crayon",
            "glue stick",
            "pritt",
            "ballpoint",
            "highlighter",
            "lunchbox",
            "lunch box",
            "school bag",
            "easter",
            "charcoal",
            "braai",
        )
    ):
        return "seasonal"
    return "pantry"


def normalize_staple_stem(title: str, brand: Optional[str]) -> str:
    """Strip brand names, pack sizes, and filler words to build a clean staple comparison stem."""
    text = title.lower()
    if brand:
        text = re.sub(rf"\b{re.escape(brand.lower())}\b", " ", text)
    for noise in (
        "woolworths",
        "woolies",
        "clover",
        "parmalat",
        "nulaid",
        "sunfoil",
        "tastic",
        "jacobs",
        "black cat",
        "sunlight",
        "liqui-fruit",
        "baby soft",
        "free range",
        "fresh",
        "pure",
        "long grain",
        "parboiled",
        "100%",
    ):
        text = re.sub(rf"\b{re.escape(noise)}\b", " ", text)
    text = re.sub(r"\b\d+(?:[.,]\d+)?\s*(?:kg|g|ml|l|lt|pack|pk|s)\b", " ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = [t for t in text.split() if len(t) > 1]
    return " ".join(tokens)


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return cleaned or "product"

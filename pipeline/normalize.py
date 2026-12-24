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

KNOWN_BRANDS: tuple[tuple[str, str], ...] = (
    ("lay's", "Lay's"),
    ("lays", "Lay's"),
    ("doritos", "Doritos"),
    ("simba", "Simba"),
    ("pringles", "Pringles"),
    ("willards", "Willards"),
    ("nik naks", "Simba"),
    ("niknaks", "Simba"),
    ("clover", "Clover"),
    ("parmalat", "Parmalat"),
    ("danone", "Danone"),
    ("nutriday", "Danone"),
    ("nulaid", "Nulaid"),
    ("top lay", "Top Lay"),
    ("black cat", "Black Cat"),
    ("yum yum", "Yum Yum"),
    ("reese's", "Reese's"),
    ("koo", "Koo"),
    ("tastic", "Tastic"),
    ("sunfoil", "Sunfoil"),
    ("jacobs", "Jacobs Krönung"),
    ("nescafe", "Nescafe"),
    ("liqui-fruit", "Liqui-Fruit"),
    ("rhodes", "Rhodes"),
    ("bakers", "Bakers"),
    ("jungle", "Jungle"),
    ("sunlight", "Sunlight"),
    ("baby soft", "Baby Soft"),
    ("pritt", "Pritt"),
    ("bostik", "Bostik"),
    ("staedtler", "Staedtler"),
    ("faber-castell", "Faber-Castell"),
    ("croxley", "Croxley"),
    ("bic", "BIC"),
    ("maped", "Maped"),
    ("butterfly", "Butterfly"),
    ("treeline", "Treeline"),
    ("freedom stat", "Freedom Stat"),
    ("teddy", "Teddy"),
    ("addis", "Addis"),
    ("sistema", "Sistema"),
    ("miss molly", "Miss Molly"),
    ("lumoss", "Lumoss"),
)


def canonicalize_brand(raw_title: str, brand: Optional[str], store_id: str) -> Optional[str]:
    """Infer and normalise canonical brand names (fixes Lay'S, missing PnP brands, and Woolworths national brands)."""
    title_norm = raw_title.replace("’", "'").lower()
    for token, canonical in KNOWN_BRANDS:
        if re.search(rf"\b{re.escape(token)}\b", title_norm):
            return canonical

    if brand:
        cleaned = brand.replace("’", "'").strip()
        cleaned = re.sub(r"'S\b", "'s", cleaned)
        lowered = cleaned.lower()
        for token, canonical in KNOWN_BRANDS:
            if lowered == token:
                return canonical
        return cleaned

    if store_id == "woolworths":
        return "Woolworths"
    return None


def is_woolworths_house_brand(snapshot: PriceSnapshot) -> bool:
    if snapshot.store_id != "woolworths":
        return False
    inferred = canonicalize_brand(snapshot.raw_title, snapshot.brand, snapshot.store_id)
    if inferred and inferred.lower() not in WOOLWORTHS_BRANDS:
        return False
    brand = (snapshot.brand or "").strip().lower()
    title_lower = snapshot.raw_title.lower()
    return brand in WOOLWORTHS_BRANDS or title_lower.startswith("woolworths ") or inferred == "Woolworths"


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

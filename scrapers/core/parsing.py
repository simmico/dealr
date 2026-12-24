"""South African ZAR currency, URL cleanup, and pack-size / unit-price parsers."""

from __future__ import annotations

import re
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from contracts.python.models import UnitMeasure

TRACKING_PARAM_PREFIXES = ("utm_", "fbclid", "gclid", "mc_", "ref", "yclid", "srsltid")

ZAR_PRICE_RE = re.compile(r"R?\s*([0-9]{1,3}(?:[\s,][0-9]{3})*(?:[.,][0-9]{1,2})?|[0-9]+(?:[.,][0-9]{1,2})?)")

MULTIPACK_RE = re.compile(
    r"(\d+)\s*[xX×]\s*(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l|lt|ltr|litre|litres)\b",
    re.IGNORECASE,
)
SINGLE_UNIT_RE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l|lt|ltr|litre|litres)\b",
    re.IGNORECASE,
)
COUNT_PACK_RE = re.compile(
    r"(\d+)\s*(?:pack|pk|pck|rolls?|['’]s|s|ea|each|count)\b",
    re.IGNORECASE,
)
POCKET_RE = re.compile(r"(\d+)\s*pockets?\b", re.IGNORECASE)
QUIRE_RE = re.compile(r"(\d+)\s*quire\b", re.IGNORECASE)
PAGES_RE = re.compile(r"(\d+)\s*(?:pages?|pg|sheets?|leaves?)\b", re.IGNORECASE)
CM_RE = re.compile(r"(\d+)\s*cm\b", re.IGNORECASE)


def clean_product_url(url: str) -> str:
    """Strip common tracking query parameters while keeping canonical product URL intact."""
    parsed = urlparse(url.strip())
    kept = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if not any(k.lower().startswith(prefix) for prefix in TRACKING_PARAM_PREFIXES)
    ]
    return urlunparse(
        (
            parsed.scheme or "https",
            parsed.netloc.lower(),
            parsed.path,
            "",
            urlencode(kept),
            "",
        )
    )


def parse_zar_price(raw: str | float | int | None) -> Optional[float]:
    """Parse South African Rand strings like 'R 129.99', 'R1 299,50', or numeric values."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return round(float(raw), 2) if raw >= 0 else None

    text = str(raw).strip()
    if not text:
        return None

    match = ZAR_PRICE_RE.search(text)
    if not match:
        return None

    token = match.group(1).replace(" ", "")
    if "," in token and "." in token:
        token = token.replace(",", "")
    elif "," in token:
        parts = token.split(",")
        if len(parts[-1]) == 2:
            token = "".join(parts[:-1]) + "." + parts[-1]
        else:
            token = token.replace(",", "")

    try:
        value = float(token)
    except ValueError:
        return None
    return round(value, 2) if value >= 0 else None


def _normalize_measure(unit: str) -> UnitMeasure:
    u = unit.lower()
    if u in ("l", "lt", "ltr", "litre", "litres"):
        return "l"
    if u == "ml":
        return "ml"
    if u == "kg":
        return "kg"
    if u == "g":
        return "g"
    return "each"


def parse_pack_size(text: str | None) -> tuple[float, UnitMeasure, str]:
    """Extract normalized (quantity, measure, display) from raw pack size or product title."""
    if not text:
        return (1.0, "each", "1 each")

    multi = MULTIPACK_RE.search(text)
    if multi:
        count = int(multi.group(1))
        qty = float(multi.group(2).replace(",", "."))
        measure = _normalize_measure(multi.group(3))
        total_qty = round(count * qty, 4)
        if measure == "ml" and total_qty >= 1000:
            return (round(total_qty / 1000.0, 3), "l", f"{count} x {int(qty) if qty.is_integer() else qty} ml")
        if measure == "g" and total_qty >= 1000:
            return (round(total_qty / 1000.0, 3), "kg", f"{count} x {int(qty) if qty.is_integer() else qty} g")
        unit_display = "L" if measure == "l" else measure
        return (total_qty, measure, f"{count} x {int(qty) if qty.is_integer() else qty} {unit_display}")

    single = SINGLE_UNIT_RE.search(text)
    if single:
        qty = float(single.group(1).replace(",", "."))
        measure = _normalize_measure(single.group(2))
        if measure == "ml" and qty >= 1000:
            litres = round(qty / 1000.0, 3)
            label = f"{int(litres) if litres.is_integer() else litres} L"
            return (litres, "l", label)
        if measure == "g" and qty >= 1000:
            kg = round(qty / 1000.0, 3)
            label = f"{int(kg) if kg.is_integer() else kg} kg"
            return (kg, "kg", label)
        qty_str = str(int(qty)) if qty.is_integer() else f"{qty:g}"
        unit_display = "L" if measure == "l" else measure
        return (qty, measure, f"{qty_str} {unit_display}")

    pocket_match = POCKET_RE.search(text)
    if pocket_match:
        pockets = int(pocket_match.group(1))
        return (float(pockets), "each", f"{pockets} pocket")

    quire_match = QUIRE_RE.search(text)
    if quire_match:
        quires = int(quire_match.group(1))
        pages = quires * 96
        return (float(pages), "each", f"{quires} Quire ({pages} pg)")

    pages_match = PAGES_RE.search(text)
    if pages_match:
        pages = int(pages_match.group(1))
        if pages in (96, 192, 288, 384):
            quires = pages // 96
            return (float(pages), "each", f"{quires} Quire ({pages} pg)")
        return (float(pages), "each", f"{pages} pages")

    cm_match = CM_RE.search(text)
    if cm_match:
        cm = int(cm_match.group(1))
        return (float(cm), "each", f"{cm} cm")

    count_match = COUNT_PACK_RE.search(text)
    if count_match:
        count = int(count_match.group(1))
        return (float(count), "each", f"{count} pack")

    return (1.0, "each", "1 each")


def compute_unit_price(
    price_zar: float,
    quantity: float,
    measure: UnitMeasure,
) -> tuple[Optional[float], Optional[str]]:
    """Compute standardized South African unit price (R/kg, R/L, or R/each)."""
    if price_zar <= 0 or quantity <= 0:
        return (None, None)

    if measure == "g":
        per_kg = round(price_zar / (quantity / 1000.0), 2)
        return (per_kg, f"R{per_kg:.2f} / kg")
    if measure == "kg":
        per_kg = round(price_zar / quantity, 2)
        return (per_kg, f"R{per_kg:.2f} / kg")
    if measure == "ml":
        per_l = round(price_zar / (quantity / 1000.0), 2)
        return (per_l, f"R{per_l:.2f} / L")
    if measure == "l":
        per_l = round(price_zar / quantity, 2)
        return (per_l, f"R{per_l:.2f} / L")

    per_each = round(price_zar / quantity, 2)
    return (per_each, f"R{per_each:.2f} / unit")

"""Quality-assurance checks and anomaly reporting for weekly Colab runs."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from contracts.python.models import CanonicalProduct, PriceSnapshot

NON_DIRECT_URL_TOKENS: tuple[str, ...] = (
    "/search/",
    "/search?",
    "?ntt=",
    "&ntt=",
    "/s?k=",
)


@dataclass
class QAReport:
    total_products: int
    total_variants: int
    total_offers: int
    excluded_snapshots: int
    verified_drops: int
    offers_per_store: dict[str, int]
    anomalies: list[str]
    uncovered_staples: list[str] = field(default_factory=list)


def find_uncovered_staples(
    products: Iterable[CanonicalProduct],
    daily_essentials_path: Path = Path("contracts/daily_essentials.json"),
) -> list[str]:
    """Return curated staple slugs from daily_essentials.json missing from products."""
    if not daily_essentials_path.exists():
        return []
    try:
        essentials = json.loads(daily_essentials_path.read_text(encoding="utf-8"))
    except Exception:
        return []
    present_slugs = {p.slug for p in products}
    return [
        str(item["slug"])
        for item in essentials
        if isinstance(item, dict) and item.get("slug") and item["slug"] not in present_slugs
    ]


def generate_qa_report(
    products: Iterable[CanonicalProduct],
    excluded_snapshots: Iterable[PriceSnapshot],
    check_direct_urls: bool = False,
    expected_slugs: Iterable[str] = (),
    check_strict_brands: bool = False,
) -> QAReport:
    product_list = list(products)
    excluded_list = list(excluded_snapshots)
    store_counts: Counter[str] = Counter()
    anomalies: list[str] = []
    verified_drops = 0
    total_variants = 0
    total_offers = 0

    present_slugs = {p.slug for p in product_list}
    for expected in expected_slugs:
        if expected not in present_slugs:
            anomalies.append(f"Missing expected staple with 0 offers: {expected}")

    for prod in product_list:
        for variant in prod.variants:
            total_variants += 1
            if not variant.pack_size_display.strip() or variant.unit_quantity <= 0:
                anomalies.append(
                    f"Invalid pack size on {prod.title}: {variant.pack_size_display!r} ({variant.unit_quantity} {variant.unit_measure})"
                )
            for offer in variant.offers:
                total_offers += 1
                store_counts[offer.store_name] += 1
                if offer.is_verified_drop:
                    verified_drops += 1
                if offer.discount_pct > 75.0:
                    anomalies.append(
                        f"High discount ({offer.discount_pct:.1f}%) on {prod.title} ({variant.pack_size_display}) at {offer.store_name}: R{offer.effective_price_zar:.2f}"
                    )
                if offer.effective_price_zar <= 1.0:
                    anomalies.append(
                        f"Suspicious low price (R{offer.effective_price_zar:.2f}) on {prod.title} at {offer.store_name}"
                    )
                if offer.regular_price_zar > 0 and offer.effective_price_zar > offer.regular_price_zar:
                    anomalies.append(
                        f"Inconsistent price (effective R{offer.effective_price_zar:.2f} > regular R{offer.regular_price_zar:.2f}) on {prod.title} at {offer.store_name}"
                    )
                if offer.effective_price_zar > 0 and (
                    offer.unit_price_zar is None or offer.unit_price_zar <= 0
                ):
                    anomalies.append(
                        f"Missing or non-positive unit price on {prod.title} ({variant.pack_size_display}) at {offer.store_name}"
                    )
                if check_strict_brands and (
                    not offer.brand or offer.brand.strip().lower() == "other"
                ):
                    anomalies.append(
                        f"Missing or unapproved brand ({offer.brand!r}) on {prod.title} ({variant.pack_size_display}) at {offer.store_name}: {offer.raw_title}"
                    )
                if check_direct_urls:
                    url_lower = offer.product_url.lower()
                    if not url_lower.startswith(("http://", "https://")) or any(
                        tok in url_lower for tok in NON_DIRECT_URL_TOKENS
                    ):
                        anomalies.append(
                            f"Non-direct search URL on {prod.title} at {offer.store_name}: {offer.product_url}"
                        )

    return QAReport(
        total_products=len(product_list),
        total_variants=total_variants,
        total_offers=total_offers,
        excluded_snapshots=len(excluded_list),
        verified_drops=verified_drops,
        offers_per_store=dict(sorted(store_counts.items())),
        anomalies=anomalies,
    )

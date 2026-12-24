"""Quality-assurance checks and anomaly reporting for weekly Colab runs."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable

from contracts.python.models import CanonicalProduct, PriceSnapshot


@dataclass
class QAReport:
    total_products: int
    total_variants: int
    total_offers: int
    excluded_snapshots: int
    verified_drops: int
    offers_per_store: dict[str, int]
    anomalies: list[str]


def generate_qa_report(
    products: Iterable[CanonicalProduct],
    excluded_snapshots: Iterable[PriceSnapshot],
    check_direct_urls: bool = False,
    expected_slugs: Iterable[str] = (),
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
                if check_direct_urls:
                    url_lower = offer.product_url.lower()
                    if any(tok in url_lower for tok in ("/search/", "/search?", "?ntt=", "/s?k=")):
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

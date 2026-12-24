"""Historical 30-day median computation and verified price drop checks."""

from __future__ import annotations

from collections import defaultdict
from statistics import median
from typing import Iterable, Optional

from contracts.python.models import PriceSnapshot


def build_history_index(history_snapshots: Iterable[PriceSnapshot]) -> dict[str, list[float]]:
    """Index historical effective prices by store_id + sku_or_gtin (or source_url)."""
    buckets: dict[str, list[float]] = defaultdict(list)
    for snap in history_snapshots:
        effective = snap.promo_price if snap.promo_price is not None else snap.regular_price
        if effective <= 0:
            continue
        if snap.sku_or_gtin:
            buckets[f"{snap.store_id}:sku:{snap.sku_or_gtin}"].append(effective)
        buckets[f"{snap.store_id}:url:{snap.source_url}"].append(effective)
    return buckets


def compute_verified_drop(
    snapshot: PriceSnapshot,
    effective_price: float,
    history_index: dict[str, list[float]],
    drop_threshold: float = 0.95,
) -> tuple[Optional[float], bool]:
    """Return (median_30d_price_zar, is_verified_drop) using prior weekly snapshots."""
    prices: list[float] = []
    if snapshot.sku_or_gtin:
        prices = history_index.get(f"{snapshot.store_id}:sku:{snapshot.sku_or_gtin}", [])
    if not prices:
        prices = history_index.get(f"{snapshot.store_id}:url:{snapshot.source_url}", [])

    if len(prices) < 2:
        return (None, False)

    med = round(float(median(prices)), 2)
    is_drop = effective_price <= round(med * drop_threshold, 2)
    return (med, is_drop)

"""Hybrid SKU/GTIN + fuzzy staple family matcher with size variants and Woolworths exception."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from statistics import median
from typing import Iterable, Optional
from urllib.parse import urlparse

from rapidfuzz import fuzz

ALLOWED_STORE_DOMAINS: dict[str, tuple[str, ...]] = {
    "woolworths": ("woolworths.co.za",),
    "picknpay": ("pnp.co.za",),
    "walmart_sa": ("walmart.co.za", "massmart.co.za"),
    "checkers": ("checkers.co.za", "sixty60.co.za"),
    "makro": ("makro.co.za",),
    "amazon_za": ("amazon.co.za",),
    "spar": ("spar.co.za",),
    "waltons": ("waltons.co.za",),
    "stationeryonline": ("stationeryonline.co.za",),
    "crazystore": ("crazystore.co.za",),
    "westpack": ("westpacklifestyle.co.za",),
    "clicks": ("clicks.co.za",),
    "dischem": ("dischem.co.za",),
}


def _url_matches_store(url: str, store_id: str) -> bool:
    host = (urlparse(url).netloc or "").lower()
    allowed = ALLOWED_STORE_DOMAINS.get(store_id, ())
    return any(host == d or host.endswith(f".{d}") for d in allowed)

from contracts.python.models import (
    STORE_DISPLAY_NAMES,
    CanonicalProduct,
    PriceSnapshot,
    ProductVariant,
    StoreOffer,
    UnitMeasure,
)
from pipeline.history import build_history_index, compute_verified_drop
from pipeline.normalize import (
    canonicalize_brand,
    is_woolworths_house_brand,
    match_allowed_brand,
    normalize_category,
    normalize_staple_stem,
    should_exclude_house_brand,
    slugify,
)
from scrapers.core.parsing import (
    clean_product_url,
    compute_unit_price,
    parse_multibuy_deal,
    parse_pack_size,
)


@dataclass
class _VariantBucket:
    sku_keys: set[str] = field(default_factory=set)
    unit_quantity: float = 1.0
    unit_measure: UnitMeasure = "each"
    pack_size_display: str = "1 each"
    snapshots: list[PriceSnapshot] = field(default_factory=list)


@dataclass
class _FamilyCluster:
    staple_stem: str
    curated_title: Optional[str] = None
    curated_category: Optional[str] = None
    allowed_brands: list[dict | str] = field(default_factory=list)
    variants: list[_VariantBucket] = field(default_factory=list)


def _load_curated_staples(path: Path = Path("contracts/daily_essentials.json")) -> list[dict]:
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


def _qty_in_base_units(qty: float, measure: UnitMeasure) -> float:
    if measure == "kg":
        return qty * 1000.0
    if measure == "l":
        return qty * 1000.0
    return qty


def _match_curated_staple(
    snap: PriceSnapshot,
    curated: list[dict],
    qty: float,
    measure: UnitMeasure,
) -> Optional[dict]:
    haystack = f"{snap.raw_title} {snap.brand or ''}".replace("’", "'").lower()
    base_qty = _qty_in_base_units(qty, measure)
    title_qty, title_measure, _ = parse_pack_size(snap.raw_title)

    for item in curated:
        sources = item.get("sources")
        if sources and snap.store_id not in sources:
            continue
        if not any(kw.lower() in haystack for kw in item.get("match_keywords", [])):
            continue
        excludes = item.get("exclude_keywords", [])
        if any(ex.lower() in haystack for ex in excludes):
            continue
        allowed_units = item.get("allowed_units")
        if allowed_units:
            if measure not in allowed_units:
                continue
            # Guard against food/weight items when pack_size_raw omitted weight (e.g. "each" stationery)
            if "each" in allowed_units and title_measure in ("g", "kg", "ml", "l") and title_measure not in allowed_units and title_qty > 0:
                continue
        min_qty = item.get("min_qty_base")
        if min_qty is not None and base_qty < float(min_qty):
            continue
        max_qty = item.get("max_qty_base")
        if max_qty is not None and base_qty > float(max_qty):
            continue
        allowed_brands = item.get("allowed_brands")
        if allowed_brands:
            resolved = match_allowed_brand(snap.raw_title, snap.brand, snap.store_id, allowed_brands)
            if resolved is None:
                continue
        return item
    return None


def _same_pack(q1: float, m1: UnitMeasure, q2: float, m2: UnitMeasure) -> bool:
    if m1 != m2:
        return False
    return abs(q1 - q2) <= max(0.05, q1 * 0.05)


def _strip_pack_from_title(raw_title: str) -> str:
    cleaned = re.sub(
        r"\b\d+\s*[xX×]\s*\d+(?:[.,]\d+)?\s*(?:kg|g|ml|l|lt|ltr)\b",
        "",
        raw_title,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\b\d+(?:[.,]\d+)?\s*(?:kg|g|ml|l|lt|ltr|pack|pk|rolls?|s)\b",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    return " ".join(cleaned.split()).strip(" -")


def _pick_family_title(family: _FamilyCluster) -> tuple[str, str | None]:
    all_snaps = [s for v in family.variants for s in v.snapshots]
    if family.curated_title:
        brands = sorted({s.brand for s in all_snaps if s.brand})
        return (family.curated_title, brands[0] if len(brands) == 1 else None)

    non_ww = [s for s in all_snaps if not is_woolworths_house_brand(s)]
    has_ww = any(is_woolworths_house_brand(s) for s in all_snaps)
    primary = non_ww[0] if non_ww else all_snaps[0]

    # When Woolworths own-brand is grouped alongside a national brand (e.g. Milk, Eggs, Butter),
    # present the clean everyday staple name (without pack size, since sizes are selectable tabs).
    if has_ww and non_ww:
        clean_stem = " ".join(word.capitalize() for word in family.staple_stem.split())
        return (clean_stem or _strip_pack_from_title(primary.raw_title), None)

    return (_strip_pack_from_title(primary.raw_title) or primary.raw_title.strip(), primary.brand)


def _unit_sort_key(variant: ProductVariant) -> tuple[str, float]:
    label = variant.pack_size_display.strip()
    if label.lower().startswith("grade "):
        grade_order = {
            "grade rr & r pack": 0.0,
            "grade 1-7 pack": 1.0,
            "grade 8-12 pack": 2.0,
        }
        return ("grade", grade_order.get(label.lower(), 99.0))
    base_qty = variant.unit_quantity
    if variant.unit_measure == "kg":
        return ("weight", base_qty * 1000)
    if variant.unit_measure == "g":
        return ("weight", base_qty)
    if variant.unit_measure == "l":
        return ("volume", base_qty * 1000)
    if variant.unit_measure == "ml":
        return ("volume", base_qty)
    return ("each", base_qty)


def build_canonical_products(
    current_snapshots: Iterable[PriceSnapshot],
    history_snapshots: Iterable[PriceSnapshot] = (),
    fuzzy_threshold: int = 84,
    curated_staples: Optional[list[dict]] = None,
    curated_only: bool = False,
    prioritize_seasonal: bool = False,
) -> tuple[list[CanonicalProduct], list[PriceSnapshot]]:
    """Group cleaned snapshots into staple families with selectable brands and pack-size variants."""
    excluded: list[PriceSnapshot] = []
    families: list[_FamilyCluster] = []
    history_index = build_history_index(history_snapshots)
    active_curated = curated_staples if curated_staples is not None else _load_curated_staples()

    for snap in current_snapshots:
        if (
            not snap.in_stock
            or snap.regular_price < 3.0
            or snap.regular_price > 1500.0
            or should_exclude_house_brand(snap)
            or not _url_matches_store(snap.source_url, snap.store_id)
        ):
            excluded.append(snap)
            continue

        qty, measure, display = parse_pack_size(snap.pack_size_raw or snap.raw_title)
        curated = _match_curated_staple(snap, active_curated, qty, measure)
        if curated_only and curated is None:
            continue
        if curated and curated.get("slug") == "school-stationery-packs":
            m_grade = re.search(r"\((Grade[^)]+)\)", snap.raw_title, flags=re.I)
            if m_grade:
                display = f"{m_grade.group(1).strip()} Pack"
        stem = curated["slug"] if curated else normalize_staple_stem(snap.raw_title, snap.brand)

        matched_family = None
        if curated:
            matched_family = next((f for f in families if f.staple_stem == curated["slug"]), None)
        elif stem:
            best_score = 0.0
            for fam in families:
                if fam.curated_title:
                    continue
                score = fuzz.token_sort_ratio(stem, fam.staple_stem)
                if score >= fuzzy_threshold and score > best_score:
                    best_score = score
                    matched_family = fam

        if matched_family is None:
            matched_family = _FamilyCluster(
                staple_stem=stem or slugify(snap.raw_title),
                curated_title=curated["title"] if curated else None,
                curated_category=curated["category"] if curated else None,
                allowed_brands=list(curated.get("allowed_brands", [])) if curated else [],
            )
            families.append(matched_family)

        matched_variant = None
        if snap.sku_or_gtin:
            for var in matched_family.variants:
                if snap.sku_or_gtin in var.sku_keys and _same_pack(qty, measure, var.unit_quantity, var.unit_measure):
                    matched_variant = var
                    break

        if matched_variant is None:
            for var in matched_family.variants:
                if _same_pack(qty, measure, var.unit_quantity, var.unit_measure):
                    matched_variant = var
                    break

        if matched_variant is None:
            matched_variant = _VariantBucket(
                sku_keys={snap.sku_or_gtin} if snap.sku_or_gtin else set(),
                unit_quantity=qty,
                unit_measure=measure,
                pack_size_display=display,
                snapshots=[snap],
            )
            matched_family.variants.append(matched_variant)
        else:
            if snap.sku_or_gtin:
                matched_variant.sku_keys.add(snap.sku_or_gtin)
            matched_variant.snapshots.append(snap)

    products: list[CanonicalProduct] = []
    for fam in families:
        title, canonical_brand = _pick_family_title(fam)
        all_snaps = [s for v in fam.variants for s in v.snapshots]
        category = fam.curated_category or normalize_category(all_snaps[0].category_raw, title)
        slug = slugify(title)
        product_id = f"prod-{hashlib.sha1(slug.encode('utf-8')).hexdigest()[:10]}"

        built_variants: list[ProductVariant] = []
        unique_stores: set[str] = set()

        for var in fam.variants:
            offers_by_store_brand: dict[tuple[str, str], StoreOffer] = {}
            titles_at_best_price: dict[tuple[str, str], set[str]] = {}
            for snap in var.snapshots:
                promo_expired = False
                if snap.promo_valid_until:
                    try:
                        promo_expired = date.fromisoformat(snap.promo_valid_until[:10]) < date.today()
                    except ValueError:
                        promo_expired = False

                active_promo = None if promo_expired else snap.promo_price
                active_promo_label = None if promo_expired else snap.promo_label
                active_loyalty = None if promo_expired else snap.loyalty_program
                effective = active_promo if active_promo is not None else snap.regular_price
                discount_pct = (
                    round(((snap.regular_price - effective) / snap.regular_price) * 100.0, 1)
                    if snap.regular_price > 0 and effective < snap.regular_price
                    else 0.0
                )
                unit_price_zar, unit_price_label = compute_unit_price(
                    effective, var.unit_quantity, var.unit_measure
                )
                median_30d, is_verified_drop = compute_verified_drop(snap, effective, history_index)

                if fam.allowed_brands:
                    resolved_brand = match_allowed_brand(
                        snap.raw_title, snap.brand, snap.store_id, fam.allowed_brands
                    )
                    if resolved_brand is None:
                        continue
                else:
                    resolved_brand = canonicalize_brand(snap.raw_title, snap.brand, snap.store_id)

                mb_qty = None if promo_expired else snap.multibuy_qty
                mb_total = None if promo_expired else snap.multibuy_total_zar
                mb_unit = None if promo_expired else snap.multibuy_unit_zar
                if mb_qty is None and not promo_expired:
                    parsed_qty, parsed_total, parsed_unit = parse_multibuy_deal(
                        active_promo_label or snap.raw_title,
                        single_price_zar=effective,
                    )
                    if parsed_qty and parsed_total and parsed_unit and parsed_unit < effective:
                        mb_qty, mb_total, mb_unit = parsed_qty, parsed_total, parsed_unit
                elif mb_qty is not None and (mb_total is None or mb_unit is None or mb_unit >= effective):
                    mb_qty, mb_total, mb_unit = None, None, None

                offer = StoreOffer(
                    offer_id=f"off-{snap.store_id}-{hashlib.sha1(snap.snapshot_id.encode('utf-8')).hexdigest()[:10]}",
                    store_id=snap.store_id,
                    store_name=STORE_DISPLAY_NAMES[snap.store_id],
                    product_url=clean_product_url(snap.source_url),
                    affiliate_url=None,
                    raw_title=snap.raw_title,
                    brand=resolved_brand,
                    is_woolworths_house_brand=is_woolworths_house_brand(snap),
                    regular_price_zar=round(snap.regular_price, 2),
                    promo_price_zar=round(active_promo, 2) if active_promo is not None else None,
                    effective_price_zar=round(effective, 2),
                    unit_price_zar=unit_price_zar,
                    unit_price_label=unit_price_label,
                    discount_pct=discount_pct,
                    median_30d_price_zar=median_30d,
                    is_verified_drop=is_verified_drop,
                    promo_label=active_promo_label,
                    promo_valid_until=None if promo_expired else snap.promo_valid_until,
                    multibuy_qty=mb_qty,
                    multibuy_total_zar=round(mb_total, 2) if mb_total is not None else None,
                    multibuy_unit_zar=round(mb_unit, 2) if mb_unit is not None else None,
                    loyalty_program=active_loyalty,
                    in_stock=snap.in_stock,
                    last_verified_at=snap.fetched_at,
                )

                key = (snap.store_id, (resolved_brand or "").strip().lower())
                existing = offers_by_store_brand.get(key)
                norm_title = offer.raw_title.strip().lower()
                if existing is None or offer.effective_price_zar < existing.effective_price_zar:
                    offers_by_store_brand[key] = offer
                    titles_at_best_price[key] = {norm_title}
                elif abs(offer.effective_price_zar - existing.effective_price_zar) < 0.01:
                    titles_at_best_price.setdefault(key, {existing.raw_title.strip().lower()}).add(norm_title)
                    if offer.multibuy_qty and not existing.multibuy_qty:
                        offers_by_store_brand[key] = offer

            for key, offer in list(offers_by_store_brand.items()):
                if len(titles_at_best_price.get(key, ())) >= 2:
                    if offer.brand and offer.brand.lower() not in title.lower():
                        assorted_title = f"{offer.brand} {title} (Assorted) {var.pack_size_display}"
                    else:
                        assorted_title = f"{title} (Assorted) {var.pack_size_display}"
                    offers_by_store_brand[key] = offer.model_copy(
                        update={"raw_title": assorted_title}
                    )

            sorted_offers = sorted(offers_by_store_brand.values(), key=lambda o: o.effective_price_zar)
            if len(sorted_offers) >= 3:
                med = median(o.effective_price_zar for o in sorted_offers)
                filtered_outliers = [
                    o for o in sorted_offers
                    if (med / 3.0) <= o.effective_price_zar <= (med * 3.0)
                ]
                if filtered_outliers:
                    sorted_offers = filtered_outliers
            unique_stores.update(o.store_id for o in sorted_offers)
            v_prices = [o.effective_price_zar for o in sorted_offers]
            v_best = min(v_prices)
            v_high = max(v_prices)
            v_id = f"var-{slugify(var.pack_size_display)}"

            built_variants.append(
                ProductVariant(
                    variant_id=v_id,
                    pack_size_display=var.pack_size_display,
                    unit_quantity=var.unit_quantity,
                    unit_measure=var.unit_measure,
                    best_price_zar=v_best,
                    highest_price_zar=v_high,
                    max_savings_zar=round(v_high - v_best, 2),
                    store_count=len(sorted_offers),
                    has_verified_drop=any(o.is_verified_drop for o in sorted_offers),
                    offers=sorted_offers,
                )
            )

        built_variants.sort(key=_unit_sort_key)
        all_best = min(v.best_price_zar for v in built_variants)
        all_high = max(v.highest_price_zar for v in built_variants)
        max_save = max(v.max_savings_zar for v in built_variants)
        image_url = next((s.image_url for s in all_snaps if s.image_url), None)
        latest_ts = max(s.fetched_at for s in all_snaps)

        products.append(
            CanonicalProduct(
                product_id=product_id,
                slug=slug,
                title=title,
                brand=canonical_brand,
                category=category,
                image_url=image_url,
                best_price_zar=all_best,
                highest_price_zar=all_high,
                max_savings_zar=round(max_save, 2),
                store_count=len(unique_stores),
                variant_count=len(built_variants),
                has_verified_drop=any(v.has_verified_drop for v in built_variants),
                variants=built_variants,
                updated_at=latest_ts,
            )
        )

    if prioritize_seasonal:
        products.sort(
            key=lambda p: (
                0 if p.category == "seasonal" else 1,
                -p.store_count,
                -p.variant_count,
                -p.max_savings_zar,
                p.title,
            )
        )
    else:
        products.sort(key=lambda p: (-p.variant_count, -p.store_count, -p.max_savings_zar, p.title))
    return products, excluded

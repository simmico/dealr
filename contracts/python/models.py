"""Shared Pydantic v2 data contracts for Dealr (ZAR / South Africa)."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

StoreId = Literal[
    "woolworths",
    "checkers",
    "picknpay",
    "makro",
    "amazon_za",
    "walmart_sa",
    "spar",
    "waltons",
    "stationeryonline",
    "crazystore",
    "westpack",
    "clicks",
    "dischem",
]

LoyaltyProgram = Literal[
    "WRewards",
    "Xtra Savings",
    "Smart Shopper",
    "mCard",
    "ClubCard",
    "Benefit",
]

UnitMeasure = Literal["g", "kg", "ml", "l", "each"]

CategoryId = Literal[
    "dairy-eggs",
    "pantry",
    "lunchbox",
    "beverages",
    "household",
    "bakery",
    "frozen",
    "personal-care",
    "seasonal",
]

STORE_DISPLAY_NAMES: dict[str, str] = {
    "woolworths": "Woolworths",
    "checkers": "Checkers",
    "picknpay": "Pick n Pay",
    "makro": "Makro",
    "amazon_za": "Amazon.co.za",
    "walmart_sa": "Walmart SA",
    "spar": "SPAR",
    "waltons": "Waltons",
    "stationeryonline": "Stationery Online",
    "crazystore": "The Crazy Store",
    "westpack": "West Pack Lifestyle",
    "clicks": "Clicks",
    "dischem": "Dis-Chem",
}


class PriceSnapshot(BaseModel):
    """Append-only raw weekly price observation from a store adapter."""

    snapshot_id: str = Field(..., min_length=1)
    run_id: str = Field(..., min_length=1)
    store_id: StoreId
    source_url: str = Field(..., min_length=1)
    sku_or_gtin: Optional[str] = None
    raw_title: str = Field(..., min_length=1)
    brand: Optional[str] = None
    category_raw: str = ""
    pack_size_raw: Optional[str] = None
    currency: Literal["ZAR"] = "ZAR"
    regular_price: float = Field(..., ge=0)
    promo_price: Optional[float] = Field(default=None, ge=0)
    promo_label: Optional[str] = None
    promo_valid_until: Optional[str] = None
    multibuy_qty: Optional[int] = Field(default=None, ge=2)
    multibuy_total_zar: Optional[float] = Field(default=None, ge=0)
    multibuy_unit_zar: Optional[float] = Field(default=None, ge=0)
    loyalty_program: Optional[LoyaltyProgram] = None
    in_stock: bool = True
    image_url: Optional[str] = None
    fetched_at: str = Field(..., min_length=1)

    @field_validator("promo_price")
    @classmethod
    def promo_not_above_regular(cls, value: Optional[float], info) -> Optional[float]:
        regular = info.data.get("regular_price")
        if value is not None and regular is not None and value > regular:
            return None
        return value


class StoreOffer(BaseModel):
    """Cleaned store-level offer attached to a product size variant."""

    offer_id: str
    store_id: StoreId
    store_name: str
    product_url: str
    affiliate_url: Optional[str] = None
    raw_title: str
    brand: Optional[str] = None
    is_woolworths_house_brand: bool = False
    regular_price_zar: float = Field(..., ge=0)
    promo_price_zar: Optional[float] = Field(default=None, ge=0)
    effective_price_zar: float = Field(..., ge=0)
    unit_price_zar: Optional[float] = Field(default=None, ge=0)
    unit_price_label: Optional[str] = None
    discount_pct: float = Field(default=0.0, ge=0, le=100)
    median_30d_price_zar: Optional[float] = Field(default=None, ge=0)
    is_verified_drop: bool = False
    promo_label: Optional[str] = None
    promo_valid_until: Optional[str] = None
    multibuy_qty: Optional[int] = Field(default=None, ge=2)
    multibuy_total_zar: Optional[float] = Field(default=None, ge=0)
    multibuy_unit_zar: Optional[float] = Field(default=None, ge=0)
    loyalty_program: Optional[LoyaltyProgram] = None
    in_stock: bool = True
    last_verified_at: str


class ProductVariant(BaseModel):
    """Specific pack size of a canonical staple (e.g. 1 L, 2 L, 6 x 1 L, 6 pack, 18 pack)."""

    variant_id: str
    pack_size_display: str
    unit_quantity: float = Field(..., gt=0)
    unit_measure: UnitMeasure
    best_price_zar: float = Field(..., ge=0)
    highest_price_zar: float = Field(..., ge=0)
    max_savings_zar: float = Field(..., ge=0)
    store_count: int = Field(..., ge=1)
    has_verified_drop: bool = False
    offers: list[StoreOffer] = Field(..., min_length=1)


class CanonicalProduct(BaseModel):
    """Published staple family containing one or more selectable pack-size variants."""

    product_id: str
    slug: str
    title: str
    brand: Optional[str] = None
    category: CategoryId
    image_url: Optional[str] = None
    best_price_zar: float = Field(..., ge=0)
    highest_price_zar: float = Field(..., ge=0)
    max_savings_zar: float = Field(..., ge=0)
    store_count: int = Field(..., ge=1)
    variant_count: int = Field(..., ge=1)
    has_verified_drop: bool = False
    variants: list[ProductVariant] = Field(..., min_length=1)
    updated_at: str


class ActiveSpotlight(BaseModel):
    """Admin-controlled seasonal spotlight configuration populated by its own scraper."""

    slug: str
    kicker: str
    title: str
    subtitle: str
    editorial_note: str
    sources: list[str] = Field(default_factory=list)
    queries: list[str] = Field(default_factory=list)
    curated_families: list[dict] = Field(default_factory=list)
    updated_at: str


class SeasonalCampaign(BaseModel):
    """Optional seasonal calendar preset."""

    slug: str
    kicker: str
    title: str
    subtitle: str
    editorial_note: str
    active_months: list[int]
    start_mm_dd: str
    end_mm_dd: str
    match_keywords: list[str] = Field(default_factory=list)
    match_categories: list[str] = Field(default_factory=list)

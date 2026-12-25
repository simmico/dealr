/**
 * Shared TypeScript contracts for Dealr (ZAR / South Africa).
 * Mirrors contracts/python/models.py.
 */

export type StoreId =
  | "woolworths"
  | "checkers"
  | "picknpay"
  | "makro"
  | "amazon_za"
  | "walmart_sa"
  | "spar"
  | "waltons"
  | "stationeryonline"
  | "crazystore"
  | "westpack"
  | "clicks"
  | "dischem";

export type LoyaltyProgram =
  | "WRewards"
  | "Xtra Savings"
  | "Smart Shopper"
  | "mCard"
  | "ClubCard"
  | "Benefit";

export type UnitMeasure = "g" | "kg" | "ml" | "l" | "each";

export type CategoryId =
  | "dairy-eggs"
  | "pantry"
  | "lunchbox"
  | "beverages"
  | "household"
  | "bakery"
  | "frozen"
  | "personal-care"
  | "seasonal";

export const STORE_DISPLAY_NAMES: Record<StoreId, string> = {
  woolworths: "Woolworths",
  checkers: "Checkers",
  picknpay: "Pick n Pay",
  makro: "Makro",
  amazon_za: "Amazon.co.za",
  walmart_sa: "Walmart SA",
  spar: "SPAR",
  waltons: "Waltons",
  stationeryonline: "Stationery Online",
  crazystore: "The Crazy Store",
  westpack: "West Pack Lifestyle",
  clicks: "Clicks",
  dischem: "Dis-Chem",
};

export interface StoreOffer {
  offer_id: string;
  store_id: StoreId;
  store_name: string;
  product_url: string;
  affiliate_url: string | null;
  raw_title: string;
  brand: string | null;
  is_woolworths_house_brand: boolean;
  regular_price_zar: number;
  promo_price_zar: number | null;
  effective_price_zar: number;
  unit_price_zar: number | null;
  unit_price_label: string | null;
  discount_pct: number;
  median_30d_price_zar: number | null;
  is_verified_drop: boolean;
  promo_label: string | null;
  promo_valid_until?: string | null;
  multibuy_qty?: number | null;
  multibuy_total_zar?: number | null;
  multibuy_unit_zar?: number | null;
  loyalty_program: LoyaltyProgram | null;
  in_stock: boolean;
  last_verified_at: string;
}

export interface ProductVariant {
  variant_id: string;
  pack_size_display: string;
  unit_quantity: number;
  unit_measure: UnitMeasure;
  best_price_zar: number;
  highest_price_zar: number;
  max_savings_zar: number;
  store_count: number;
  has_verified_drop: boolean;
  offers: StoreOffer[];
}

export interface CanonicalProduct {
  product_id: string;
  slug: string;
  title: string;
  brand: string | null;
  category: CategoryId;
  image_url: string | null;
  best_price_zar: number;
  highest_price_zar: number;
  max_savings_zar: number;
  store_count: number;
  variant_count: number;
  has_verified_drop: boolean;
  variants: ProductVariant[];
  updated_at: string;
}

export interface ActiveSpotlight {
  slug: string;
  kicker: string;
  title: string;
  subtitle: string;
  editorial_note: string;
  sources?: string[];
  queries: string[];
  updated_at: string;
}

export interface ShoppingListItem {
  id: string;
  product_id: string;
  variant_id: string;
  product_title: string;
  pack_size_display: string;
  store_id: StoreId;
  store_name: string;
  offer_id: string;
  unit_price_zar: number;
  loyalty_program: LoyaltyProgram | null;
  promo_label: string | null;
  product_url: string;
  quantity: number;
  multibuy_qty?: number | null;
  checked?: boolean;
}

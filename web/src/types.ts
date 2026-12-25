export type {
  ActiveSpotlight,
  CanonicalProduct,
  CategoryId,
  LoyaltyProgram,
  ProductVariant,
  ShoppingListItem,
  StoreId,
  StoreOffer,
  UnitMeasure,
} from "../../contracts/ts/index";

export { STORE_DISPLAY_NAMES } from "../../contracts/ts/index";

export interface CatalogMeta {
  run_id: string;
  currency: string;
  locale: string;
  product_count: number;
  variant_count?: number;
  offer_count?: number;
  verified_drops?: number;
  updated_at: string;
}

export interface DealrCatalog {
  meta: CatalogMeta;
  spotlight: import("../../contracts/ts/index").ActiveSpotlight | null;
  spotlight_products: import("../../contracts/ts/index").CanonicalProduct[];
  products: import("../../contracts/ts/index").CanonicalProduct[];
  source: "firestore" | "local-seed";
}

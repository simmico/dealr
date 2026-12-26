import { useMemo, useRef, useState } from "react";
import type {
  ActiveSpotlight,
  CanonicalProduct,
  ShoppingListItem,
} from "../types";
import { ProductCard } from "./ProductCard";

interface SeasonalSpotlightProps {
  spotlight: ActiveSpotlight | null;
  products: CanonicalProduct[];
  listItems: ShoppingListItem[];
  lastUpdatedLabel: string;
  transitionSlug?: string | null;
  onSelectProduct: (
    product: CanonicalProduct,
    matchedBrand?: string | null
  ) => void;
  onOpenRequest: () => void;
}

export function SeasonalSpotlight({
  spotlight,
  products,
  listItems,
  lastUpdatedLabel,
  transitionSlug = null,
  onSelectProduct,
  onOpenRequest,
}: SeasonalSpotlightProps) {
  const [search, setSearch] = useState("");
  const controlsAnchorRef = useRef<HTMLDivElement | null>(null);

  const scrollToResultsStart = () => {
    const anchor = controlsAnchorRef.current;
    if (!anchor) return;
    const headerHeight = window.innerWidth <= 767 ? 52 : 64;
    const targetY = Math.max(0, anchor.offsetTop - headerHeight);
    if (window.scrollY > targetY) {
      window.scrollTo({ top: targetY, behavior: "auto" });
    }
  };

  const filteredEntries = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) {
      return [...products]
        .sort((a, b) => {
          const aPinned = a.slug === "school-stationery-packs" ? 0 : 1;
          const bPinned = b.slug === "school-stationery-packs" ? 0 : 1;
          return aPinned - bPinned || a.title.localeCompare(b.title);
        })
        .map((product) => ({ product, matchedBrand: null as string | null }));
    }

    type RankedEntry = {
      product: CanonicalProduct;
      matchedBrand: string | null;
      tier: number;
    };

    const primaryMatches: RankedEntry[] = [];
    const fallbackMatches: RankedEntry[] = [];

    for (const prod of products) {
      const titleLower = prod.title.toLowerCase();
      const allBrands = Array.from(
        new Set(
          prod.variants
            .flatMap((v) => v.offers.map((o) => o.brand))
            .filter((b): b is string => Boolean(b))
        )
      );
      const brandHit = allBrands.find((b) => b.toLowerCase().includes(term));

      if (titleLower.includes(term)) {
        primaryMatches.push({
          product: prod,
          matchedBrand: null,
          tier: titleLower.startsWith(term) ? 0 : 1,
        });
      } else if (brandHit) {
        primaryMatches.push({
          product: prod,
          matchedBrand: brandHit,
          tier: 2,
        });
      } else {
        const sizes = prod.variants.map((v) => v.pack_size_display).join(" ");
        const offerTitles = prod.variants
          .flatMap((v) => v.offers.map((o) => o.raw_title))
          .join(" ");
        if (`${sizes} ${offerTitles}`.toLowerCase().includes(term)) {
          fallbackMatches.push({
            product: prod,
            matchedBrand: null,
            tier: 3,
          });
        }
      }
    }

    const chosen = primaryMatches.length > 0 ? primaryMatches : fallbackMatches;
    return chosen
      .sort(
        (a, b) =>
          a.tier - b.tier || a.product.title.localeCompare(b.product.title)
      )
      .map(({ product, matchedBrand }) => ({ product, matchedBrand }));
  }, [products, search]);

  if (!spotlight) return null;

  return (
    <div>
      <section className="hero-band">
        <div className="container">
          <p className="hero-eyebrow">{spotlight.kicker}</p>
          <h1 className="hero-title">{spotlight.title}</h1>
          <p className="hero-lead">{spotlight.editorial_note}</p>

          <div className="hero-meta-row tabular">
            <span className="hero-meta-item">{lastUpdatedLabel}</span>
          </div>
        </div>
      </section>

      <div ref={controlsAnchorRef} />
      <section className="controls-band">
        <div className="container controls-band__inner">
          <div className="controls-search-row">
            <div className="search-field search-field--prominent">
              <span className="material-symbols-outlined search-field__icon">
                search
              </span>
              <input
                type="search"
                className="search-field__input"
                placeholder="Search stationery or brands..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  scrollToResultsStart();
                }}
                aria-label={`Search ${spotlight.title}`}
              />
            </div>
          </div>
        </div>
      </section>

      <section className="catalog-section">
        <div className="container">
          {filteredEntries.length === 0 ? (
            <p className="modal-subtitle">
              {search.trim()
                ? "No matching items found. Try another search or "
                : `No seasonal items published yet for ${spotlight.title}. `}
              <button
                type="button"
                className="email-cta-link footer-link-btn"
                onClick={onOpenRequest}
              >
                request an item or store
              </button>
              .
            </p>
          ) : (
            <div className="product-grid">
              {filteredEntries.map(({ product, matchedBrand }) => {
                const inListCount = listItems
                  .filter((item) => item.product_id === product.product_id)
                  .reduce((sum, item) => sum + item.quantity, 0);

                return (
                  <ProductCard
                    key={product.product_id}
                    product={product}
                    inListCount={inListCount}
                    matchHint={
                      matchedBrand ? `Includes ${matchedBrand}` : null
                    }
                    isTransitionSource={transitionSlug === product.slug}
                    onSelect={(p) => onSelectProduct(p, matchedBrand)}
                  />
                );
              })}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

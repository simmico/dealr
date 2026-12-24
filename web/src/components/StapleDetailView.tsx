import { useEffect, useMemo, useState } from "react";
import type {
  CanonicalProduct,
  ProductVariant,
  ShoppingListItem,
  StoreOffer,
} from "../types";
import { formatZar } from "../lib/shoppingListExport";
import { resolveProductImage } from "../lib/productImages";

interface StapleDetailViewProps {
  product: CanonicalProduct;
  parentLabel: string;
  initialBrand: string | null;
  listItems: ShoppingListItem[];
  onBack: () => void;
  onAddOffer: (
    product: CanonicalProduct,
    variant: ProductVariant,
    offer: StoreOffer
  ) => void;
  onViewList: () => void;
}

function formatLoyaltyLabel(program: string): string {
  return program.toLowerCase().includes("card") ? program : `${program} card`;
}

export function StapleDetailView({
  product,
  parentLabel,
  initialBrand,
  listItems,
  onBack,
  onAddOffer,
  onViewList,
}: StapleDetailViewProps) {
  const availableBrands = useMemo(() => {
    const set = new Set<string>();
    for (const v of product.variants) {
      for (const o of v.offers) {
        if (o.brand) set.add(o.brand);
      }
    }
    return Array.from(set).sort((a, b) => a.localeCompare(b));
  }, [product]);

  const [selectedBrand, setSelectedBrand] = useState<string>("all");
  const [selectedVariantId, setSelectedVariantId] = useState<string>("");

  useEffect(() => {
    if (
      initialBrand &&
      availableBrands.some(
        (b) => b.toLowerCase() === initialBrand.toLowerCase()
      )
    ) {
      const exact = availableBrands.find(
        (b) => b.toLowerCase() === initialBrand.toLowerCase()
      );
      setSelectedBrand(exact ?? "all");
    } else {
      setSelectedBrand("all");
    }
  }, [product.product_id, initialBrand, availableBrands]);

  const visibleVariants = useMemo(() => {
    return product.variants
      .map((variant) => {
        const filteredOffers =
          selectedBrand === "all"
            ? variant.offers
            : variant.offers.filter((o) => o.brand === selectedBrand);
        if (filteredOffers.length === 0) return null;
        const bestPrice = Math.min(
          ...filteredOffers.map((o) => o.effective_price_zar)
        );
        const highestPrice = Math.max(
          ...filteredOffers.map((o) => o.effective_price_zar)
        );
        return {
          ...variant,
          offers: filteredOffers,
          best_price_zar: bestPrice,
          highest_price_zar: highestPrice,
          max_savings_zar: Math.round((highestPrice - bestPrice) * 100) / 100,
          store_count: filteredOffers.length,
        };
      })
      .filter((v): v is ProductVariant => v !== null);
  }, [product.variants, selectedBrand]);

  useEffect(() => {
    if (visibleVariants.length === 0) return;
    if (!visibleVariants.some((v) => v.variant_id === selectedVariantId)) {
      const defaultIdx = visibleVariants.length >= 3 ? 1 : 0;
      setSelectedVariantId(visibleVariants[defaultIdx]?.variant_id ?? "");
    }
  }, [visibleVariants, selectedVariantId]);

  const activeVariant =
    visibleVariants.find((v) => v.variant_id === selectedVariantId) ??
    visibleVariants[0];

  if (!activeVariant) return null;

  return (
    <div key={product.product_id} className="detail-stage">
      <div className="container detail-container">
        <nav className="breadcrumb" aria-label="Breadcrumb">
          <button
            type="button"
            className="breadcrumb__link"
            onClick={onBack}
          >
            <span
              className="material-symbols-outlined"
              style={{ fontSize: 16 }}
            >
              arrow_back
            </span>
            {parentLabel}
          </button>
          <span
            className="material-symbols-outlined breadcrumb__sep"
            aria-hidden="true"
          >
            chevron_right
          </span>
          <button
            type="button"
            className={`breadcrumb__crumb${
              selectedBrand === "all" ? " is-current" : ""
            }`}
            onClick={() => setSelectedBrand("all")}
          >
            {product.title}
          </button>
          {selectedBrand !== "all" ? (
            <>
              <span
                className="material-symbols-outlined breadcrumb__sep"
                aria-hidden="true"
              >
                chevron_right
              </span>
              <span className="breadcrumb__crumb is-current">
                {selectedBrand}
              </span>
            </>
          ) : null}
        </nav>

        <header className="detail-header detail-glide" style={{ "--step": 0 } as React.CSSProperties}>
          <div className="detail-header__media">
            {(() => {
              const imgSrc = resolveProductImage(product);
              return imgSrc ? <img src={imgSrc} alt={product.title} /> : null;
            })()}
          </div>
          <div className="detail-header__info">
            <h1 className="detail-title">{product.title}</h1>
            <p className="detail-subtitle tabular">
              {activeVariant.pack_size_display} · {activeVariant.store_count}{" "}
              {activeVariant.store_count === 1 ? "option" : "options"}
              {activeVariant.max_savings_zar > 0
                ? ` · Save up to ${formatZar(activeVariant.max_savings_zar)}`
                : ""}
            </p>
          </div>
        </header>

        {availableBrands.length > 1 ? (
          <section
            className="detail-section detail-glide"
            style={{ "--step": 1 } as React.CSSProperties}
          >
            <p className="modal-variants__label">Choose brand</p>
            <div className="brand-tabs" role="tablist" aria-label="Choose brand">
              <button
                type="button"
                role="tab"
                aria-selected={selectedBrand === "all"}
                className={`category-tab${
                  selectedBrand === "all" ? " is-active" : ""
                }`}
                onClick={() => setSelectedBrand("all")}
              >
                All brands
              </button>
              {availableBrands.map((brand) => (
                <button
                  key={brand}
                  type="button"
                  role="tab"
                  aria-selected={selectedBrand === brand}
                  className={`category-tab${
                    selectedBrand === brand ? " is-active" : ""
                  }`}
                  onClick={() => setSelectedBrand(brand)}
                >
                  {brand}
                </button>
              ))}
            </div>
          </section>
        ) : null}

        {visibleVariants.length > 1 ? (
          <section
            key={`sizes-${selectedBrand}`}
            className="detail-section detail-glide"
            style={{ "--step": 2 } as React.CSSProperties}
          >
            <p className="modal-variants__label">Choose option</p>
            <div className="size-grid" role="group" aria-label="Choose option">
              {visibleVariants.map((variant) => {
                const isActive =
                  variant.variant_id === activeVariant.variant_id;
                return (
                  <button
                    key={variant.variant_id}
                    type="button"
                    className={`size-tile${isActive ? " is-active" : ""}`}
                    aria-pressed={isActive}
                    onClick={() => setSelectedVariantId(variant.variant_id)}
                  >
                    <span className="size-tile__label tabular">
                      {variant.pack_size_display}
                    </span>
                    <span className="size-tile__price tabular">
                      From {formatZar(variant.best_price_zar)}
                    </span>
                  </button>
                );
              })}
            </div>
          </section>
        ) : null}

        <section
          key={`offers-${selectedBrand}-${activeVariant.variant_id}`}
          className="detail-section"
        >
          <p className="modal-variants__label">Compare stores</p>
          <div className="offer-list">
            {activeVariant.offers.map((offer, idx) => {
              const itemId = `${product.product_id}:${activeVariant.variant_id}:${offer.store_id}:${(
                offer.brand ?? ""
              ).toLowerCase()}`;
              const isAdded = listItems.some((i) => i.id === itemId);

              return (
                <div
                  key={offer.offer_id}
                  className="offer-row detail-glide"
                  style={{ "--step": idx + 1 } as React.CSSProperties}
                >
                  <div className="offer-row__info">
                    <div className="offer-row__store-line">
                      <span className="offer-row__store">
                        {offer.store_name}
                      </span>
                      {selectedBrand === "all" && offer.brand ? (
                        <span className="offer-row__tag">{offer.brand}</span>
                      ) : null}
                      {idx === 0 && activeVariant.offers.length > 1 ? (
                        <span className="offer-row__tag offer-row__tag--lowest">
                          Lowest
                        </span>
                      ) : null}
                      {offer.loyalty_program ? (
                        <span className="offer-row__tag offer-row__tag--loyalty">
                          {formatLoyaltyLabel(offer.loyalty_program)}
                        </span>
                      ) : null}
                      {offer.is_verified_drop ? (
                        <span className="product-card__drop">
                          <span className="status-dot" aria-hidden="true" />
                          Verified drop
                        </span>
                      ) : null}
                    </div>

                    <div className="offer-row__price-line tabular">
                      <span className="offer-row__price">
                        {formatZar(offer.effective_price_zar)}
                      </span>
                      {offer.promo_price_zar !== null &&
                      offer.regular_price_zar > offer.effective_price_zar ? (
                        <span className="offer-row__regular">
                          {formatZar(offer.regular_price_zar)}
                        </span>
                      ) : null}
                      {offer.unit_price_label ? (
                        <span className="offer-row__unit">
                          {offer.unit_price_label}
                        </span>
                      ) : null}
                    </div>

                    {offer.promo_label ? (
                      <p className="offer-row__promo">{offer.promo_label}</p>
                    ) : null}

                    <a
                      href={offer.affiliate_url ?? offer.product_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="offer-row__link"
                    >
                      <span className="offer-row__link-text">
                        View at {offer.store_name}
                      </span>
                      <span
                        className="material-symbols-outlined"
                        style={{ fontSize: 15 }}
                      >
                        open_in_new
                      </span>
                    </a>
                  </div>

                  <div className="offer-row__cta">
                    {isAdded ? (
                      <div className="added-action">
                        <span className="added-note">
                          <span
                            className="material-symbols-outlined"
                            style={{ fontSize: 16 }}
                          >
                            check
                          </span>
                          Added to list
                        </span>
                        <button
                          type="button"
                          className="btn-secondary"
                          onClick={onViewList}
                        >
                          View list
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        className={idx === 0 ? "btn-primary" : "btn-secondary"}
                        onClick={() => onAddOffer(product, activeVariant, offer)}
                      >
                        <span className="material-symbols-outlined">add</span>
                        Add to list
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      </div>
    </div>
  );
}

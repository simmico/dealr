import { useEffect, useMemo, useState } from "react";
import type {
  CanonicalProduct,
  ProductVariant,
  ShoppingListItem,
  StoreOffer,
} from "../types";
import { formatZar } from "../lib/shoppingListExport";
import { resolveProductImage } from "../lib/productImages";
import { SUPPORT_EMAIL } from "../lib/config";

interface StapleDetailViewProps {
  product: CanonicalProduct;
  parentLabel: string;
  initialBrand: string | null;
  listItems: ShoppingListItem[];
  onBack: () => void;
  onAddOffer: (
    product: CanonicalProduct,
    variant: ProductVariant,
    offer: StoreOffer,
    mode?: "single" | "multibuy"
  ) => void;
  onViewList: () => void;
}

interface BrandSummary {
  brand: string;
  bestPriceZar: number;
  storeCount: number;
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
  const brandSummaries = useMemo<BrandSummary[]>(() => {
    const map = new Map<string, { stores: Set<string>; bestPrice: number }>();
    for (const v of product.variants) {
      for (const o of v.offers) {
        const label = o.brand || "Other";
        const current = map.get(label);
        if (!current) {
          map.set(label, {
            stores: new Set<string>([o.store_id]),
            bestPrice: o.effective_price_zar,
          });
        } else {
          current.stores.add(o.store_id);
          if (o.effective_price_zar < current.bestPrice) {
            current.bestPrice = o.effective_price_zar;
          }
        }
      }
    }
    return Array.from(map.entries())
      .sort((a, b) => {
        if (a[0] === "Other") return 1;
        if (b[0] === "Other") return -1;
        return b[1].stores.size - a[1].stores.size || a[0].localeCompare(b[0]);
      })
      .map(([brand, info]) => ({
        brand,
        bestPriceZar: info.bestPrice,
        storeCount: info.stores.size,
      }));
  }, [product]);

  const availableBrands = useMemo(
    () => brandSummaries.map((b) => b.brand),
    [brandSummaries]
  );

  const [selectedBrand, setSelectedBrand] = useState<string>("");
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
      setSelectedBrand(exact ?? availableBrands[0] ?? "");
    } else {
      setSelectedBrand(availableBrands[0] ?? "");
    }
  }, [product.product_id, initialBrand, availableBrands]);

  const visibleVariants = useMemo(() => {
    const activeBrand = selectedBrand || availableBrands[0] || "";
    return product.variants
      .map((variant) => {
        const filteredOffers = activeBrand
          ? variant.offers.filter((o) => (o.brand || "Other") === activeBrand)
          : variant.offers;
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
  }, [product.variants, selectedBrand, availableBrands]);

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

  const hasMultipleBrands = brandSummaries.length > 1;
  const showBrandInSubtitle =
    Boolean(selectedBrand) &&
    selectedBrand !== "Other" &&
    !product.title.toLowerCase().includes(selectedBrand.toLowerCase());

  return (
    <div key={product.product_id} className="detail-stage">
      <div className="container detail-container">
        <div className="detail-topbar">
          <nav className="breadcrumb" aria-label="Breadcrumb">
            <button type="button" className="breadcrumb__link" onClick={onBack}>
              {parentLabel}
            </button>
            <span
              className="material-symbols-outlined breadcrumb__sep"
              aria-hidden="true"
            >
              chevron_right
            </span>
            <span
              className={`breadcrumb__crumb${
                !selectedBrand ? " is-current" : ""
              }`}
            >
              {product.title}
            </span>
            {selectedBrand ? (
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
        </div>

        <header
          className="detail-header detail-glide"
          style={{ "--step": 0 } as React.CSSProperties}
        >
          <div className="detail-header__media">
            {(() => {
              const imgSrc = resolveProductImage(product);
              return imgSrc ? <img src={imgSrc} alt={product.title} /> : null;
            })()}
          </div>
          <div className="detail-header__info">
            <h1 className="detail-title">{product.title}</h1>
            <p className="detail-subtitle tabular">
              {showBrandInSubtitle ? `${selectedBrand} · ` : ""}
              {activeVariant.pack_size_display} · {activeVariant.store_count}{" "}
              {activeVariant.store_count === 1 ? "option" : "options"}
              {activeVariant.max_savings_zar > 0
                ? ` · Save up to ${formatZar(activeVariant.max_savings_zar)}`
                : ""}
            </p>
          </div>
        </header>

        <div className="detail-back-row">
          <button
            type="button"
            className="btn-secondary detail-back-desktop"
            onClick={onBack}
          >
            <span className="material-symbols-outlined">arrow_back</span>
            <span>Back</span>
          </button>
        </div>

        {hasMultipleBrands ? (
          <section
            className="detail-section detail-glide"
            style={{ "--step": 1 } as React.CSSProperties}
          >
            <div className="detail-section__header">
              <p className="modal-variants__label">Step 1 · Choose brand</p>
              <span className="detail-section__count tabular">
                {brandSummaries.length} brands
              </span>
            </div>
            <div
              className="brand-grid"
              role="group"
              aria-label="Choose brand"
            >
              {brandSummaries.map((item) => {
                const isActive = selectedBrand === item.brand;
                return (
                  <button
                    key={item.brand}
                    type="button"
                    aria-pressed={isActive}
                    className={`brand-tile${isActive ? " is-active" : ""}`}
                    onClick={() => setSelectedBrand(item.brand)}
                  >
                    <span className="brand-tile__name">{item.brand}</span>
                    <span className="brand-tile__meta tabular">
                      From {formatZar(item.bestPriceZar)}
                    </span>
                  </button>
                );
              })}
            </div>
          </section>
        ) : null}

        {visibleVariants.length >= 1 ? (
          <section
            key={`sizes-${selectedBrand}`}
            className="detail-section detail-glide"
            style={{ "--step": 2 } as React.CSSProperties}
          >
            <p className="modal-variants__label">
              {hasMultipleBrands ? "Step 2 · Choose option" : "Choose option"}
            </p>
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
              const baseId = `${product.product_id}:${activeVariant.variant_id}:${offer.store_id}:${(
                offer.brand ?? ""
              ).toLowerCase()}`;
              const hasMultibuy =
                Boolean(offer.multibuy_qty) &&
                Boolean(offer.multibuy_total_zar) &&
                Boolean(offer.multibuy_unit_zar);
              const singleId = `${baseId}:single`;
              const multibuyId = `${baseId}:multibuy`;
              const isSingleAdded = listItems.some(
                (i) => i.id === singleId || i.id === baseId
              );
              const isMultibuyAdded = listItems.some((i) => i.id === multibuyId);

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
                      {hasMultibuy ? (
                        <span className="offer-row__tag offer-row__tag--deal tabular">
                          Deal: {offer.multibuy_qty} for{" "}
                          {formatZar(offer.multibuy_total_zar!)} ·{" "}
                          {formatZar(offer.multibuy_unit_zar!)} each
                        </span>
                      ) : null}
                    </div>

                    <p className="offer-row__promo" style={{ marginBottom: 4 }}>
                      {offer.raw_title}
                    </p>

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
                    {hasMultibuy ? (
                      <div className="offer-row__cta-stack">
                        {isMultibuyAdded ? (
                          <button
                            type="button"
                            className="btn-secondary"
                            onClick={onViewList}
                          >
                            <span
                              className="material-symbols-outlined"
                              style={{ fontSize: 16 }}
                            >
                              check
                            </span>
                            Bundle in list
                          </button>
                        ) : (
                          <button
                            type="button"
                            className="btn-primary tabular"
                            onClick={() =>
                              onAddOffer(product, activeVariant, offer, "multibuy")
                            }
                          >
                            <span className="material-symbols-outlined">add</span>
                            Add {offer.multibuy_qty} for{" "}
                            {formatZar(offer.multibuy_total_zar!)}
                          </button>
                        )}
                        {isSingleAdded ? (
                          <button
                            type="button"
                            className="btn-secondary"
                            onClick={onViewList}
                          >
                            <span
                              className="material-symbols-outlined"
                              style={{ fontSize: 16 }}
                            >
                              check
                            </span>
                            1 in list
                          </button>
                        ) : (
                          <button
                            type="button"
                            className="btn-secondary tabular"
                            onClick={() =>
                              onAddOffer(product, activeVariant, offer, "single")
                            }
                          >
                            Add 1 ({formatZar(offer.effective_price_zar)})
                          </button>
                        )}
                      </div>
                    ) : isSingleAdded ? (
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
                        onClick={() =>
                          onAddOffer(product, activeVariant, offer, "single")
                        }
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
          <p className="detail-stores-note">
            We are actively adding more South African stores and direct retailer
            feeds.{" "}
            <a
              href={`mailto:${SUPPORT_EMAIL}?subject=Dealr%20store%20or%20brand%20request`}
              className="email-cta-link"
            >
              Request a store or brand
            </a>
            .
          </p>
        </section>
      </div>
    </div>
  );
}

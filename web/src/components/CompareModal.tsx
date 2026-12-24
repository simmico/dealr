import { useEffect, useState } from "react";
import type {
  CanonicalProduct,
  ProductVariant,
  ShoppingListItem,
  StoreOffer,
} from "../types";
import { formatZar } from "../lib/shoppingListExport";

interface CompareModalProps {
  product: CanonicalProduct | null;
  listItems: ShoppingListItem[];
  onClose: () => void;
  onAddOffer: (
    product: CanonicalProduct,
    variant: ProductVariant,
    offer: StoreOffer
  ) => void;
  onViewList: () => void;
}

export function CompareModal({
  product,
  listItems,
  onClose,
  onAddOffer,
  onViewList,
}: CompareModalProps) {
  const [selectedVariantId, setSelectedVariantId] = useState<string>("");

  useEffect(() => {
    if (!product) return;
    // Default to the most common middle variant (e.g. 2 L or 18 pack) if 3 sizes exist, else first.
    const defaultIdx = product.variants.length >= 3 ? 1 : 0;
    setSelectedVariantId(product.variants[defaultIdx]?.variant_id ?? "");
  }, [product]);

  useEffect(() => {
    if (!product) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
    };
  }, [product, onClose]);

  if (!product) return null;

  const activeVariant =
    product.variants.find((v) => v.variant_id === selectedVariantId) ??
    product.variants[0];

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="compare-modal-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="modal-panel">
        <div className="modal-header">
          <div>
            <h2 id="compare-modal-title" className="modal-title">
              {product.title}
            </h2>
            <p className="modal-subtitle tabular">
              {activeVariant.pack_size_display} · {activeVariant.store_count}{" "}
              {activeVariant.store_count === 1 ? "store" : "stores"}
              {activeVariant.max_savings_zar > 0
                ? ` · Save up to ${formatZar(activeVariant.max_savings_zar)}`
                : ""}
            </p>
          </div>
          <button
            type="button"
            className="icon-btn"
            aria-label="Close comparison"
            onClick={onClose}
          >
            <span className="material-symbols-outlined">close</span>
          </button>
        </div>

        {product.variants.length > 1 ? (
          <div className="modal-variants">
            <span className="modal-variants__label">Choose option</span>
            <div
              className="size-grid"
              role="group"
              aria-label="Select pack size"
            >
              {product.variants.map((variant) => {
                const isActive = variant.variant_id === activeVariant.variant_id;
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
          </div>
        ) : null}

        <div className="modal-body" data-lenis-prevent="">
          <div className="offer-list">
            {activeVariant.offers.map((offer, idx) => {
              const itemId = `${product.product_id}:${activeVariant.variant_id}:${offer.store_id}`;
              const isAdded = listItems.some((i) => i.id === itemId);

              return (
                <div key={offer.offer_id} className="offer-row">
                  <div className="offer-row__info">
                    <div className="offer-row__store-line">
                      <span className="offer-row__store">{offer.store_name}</span>
                      {idx === 0 && activeVariant.offers.length > 1 ? (
                        <span className="offer-row__tag offer-row__tag--lowest">
                          Lowest
                        </span>
                      ) : null}
                      {offer.loyalty_program ? (
                        <span className="offer-row__tag offer-row__tag--loyalty">
                          {offer.loyalty_program.toLowerCase().includes("card")
                            ? offer.loyalty_program
                            : `${offer.loyalty_program} card`}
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
        </div>

        <div className="modal-footer">
          <p className="modal-subtitle" style={{ margin: 0 }}>
            Edit quantities or remove items inside My list. Your list groups
            automatically by store.
          </p>
        </div>
      </div>
    </div>
  );
}

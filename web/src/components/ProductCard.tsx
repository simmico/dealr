import type { CanonicalProduct } from "../types";
import { formatZar } from "../lib/shoppingListExport";
import { resolveProductImage } from "../lib/productImages";

const CATEGORY_LABELS: Record<string, string> = {
  "dairy-eggs": "Dairy & eggs",
  pantry: "Pantry",
  beverages: "Beverages",
  household: "Household",
  bakery: "Bakery",
  frozen: "Frozen",
  "personal-care": "Personal care",
  seasonal: "Seasonal",
};

interface ProductCardProps {
  product: CanonicalProduct;
  index: number;
  inListCount: number;
  matchHint?: string | null;
  onSelect: (product: CanonicalProduct) => void;
}

export function ProductCard({
  product,
  index,
  inListCount,
  matchHint,
  onSelect,
}: ProductCardProps) {
  const firstVariant = product.variants[0];
  const sizeSummary =
    product.variant_count > 1
      ? product.variants.map((v) => v.pack_size_display).join(" · ")
      : `${firstVariant.pack_size_display}${
          firstVariant.offers[0]?.unit_price_label
            ? ` · ${firstVariant.offers[0].unit_price_label}`
            : ""
        }`;

  return (
    <button
      type="button"
      className="product-card"
      data-reveal=""
      style={{ "--i": index % 6 } as React.CSSProperties}
      onClick={() => onSelect(product)}
    >
      <div className="product-card__media">
        {(() => {
          const imgSrc = resolveProductImage(product);
          return imgSrc ? (
            <img
              src={imgSrc}
              alt={product.title}
              loading="lazy"
              decoding="async"
            />
          ) : null;
        })()}
      </div>

      <div className="product-card__body">
        <div className="product-card__kicker">
          <span>{CATEGORY_LABELS[product.category] ?? product.category}</span>
          {product.has_verified_drop ? (
            <span className="product-card__drop">
              <span className="status-dot" aria-hidden="true" />
              Verified drop
            </span>
          ) : null}
        </div>

        <h3 className="product-card__title">{product.title}</h3>
        <p className="product-card__pack tabular">{sizeSummary}</p>
        {matchHint ? (
          <p className="product-card__match">{matchHint}</p>
        ) : null}

        <div className="product-card__footer">
          <span className="product-card__price tabular">
            From {formatZar(product.best_price_zar)}
          </span>
          <span className="product-card__stores tabular">
            {inListCount > 0
              ? `${inListCount} in list · ${product.store_count} stores`
              : `${product.store_count} ${product.store_count === 1 ? "store" : "stores"}`}
          </span>
        </div>
      </div>
    </button>
  );
}

import type { CanonicalProduct } from "../types";
import { formatZar } from "../lib/shoppingListExport";
import { resolveProductImage } from "../lib/productImages";

const CATEGORY_LABELS: Record<string, string> = {
  "dairy-eggs": "Dairy & eggs",
  pantry: "Pantry",
  lunchbox: "Lunchbox",
  beverages: "Beverages",
  household: "Household",
  bakery: "Bakery",
  frozen: "Frozen",
  "personal-care": "Personal care",
  seasonal: "Seasonal",
};

interface ProductCardProps {
  product: CanonicalProduct;
  inListCount: number;
  matchHint?: string | null;
  isTransitionSource?: boolean;
  onSelect: (product: CanonicalProduct) => void;
}

export function ProductCard({
  product,
  inListCount,
  matchHint,
  isTransitionSource = false,
  onSelect,
}: ProductCardProps) {
  const uniqueSizes = Array.from(
    new Set(
      product.variants
        .map((v) => v.pack_size_display.trim())
        .filter((s) => s.length > 0)
    )
  );
  const maxVisibleSizes = 3;
  const sizeSummary =
    uniqueSizes.length > maxVisibleSizes
      ? `${uniqueSizes.slice(0, maxVisibleSizes).join(" · ")} · +${
          uniqueSizes.length - maxVisibleSizes
        } more`
      : uniqueSizes.join(" · ");

  return (
    <button
      type="button"
      className="product-card"
      onClick={() => onSelect(product)}
    >
      <div
        className="product-card__media"
        style={
          isTransitionSource
            ? ({ viewTransitionName: "active-staple-media" } as React.CSSProperties)
            : undefined
        }
      >
        {(() => {
          const imgSrc = resolveProductImage(product);
          if (!imgSrc) return null;
          const isStudio = imgSrc.startsWith("/images/products/");
          return (
            <img
              src={imgSrc}
              alt={product.title}
              className={isStudio ? undefined : "is-retailer-photo"}
              loading="lazy"
              decoding="async"
            />
          );
        })()}
      </div>

      <div className="product-card__body">
        <div className="product-card__kicker">
          <span>{CATEGORY_LABELS[product.category] ?? product.category}</span>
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

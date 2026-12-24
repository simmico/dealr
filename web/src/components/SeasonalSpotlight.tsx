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
  onSelectProduct: (product: CanonicalProduct) => void;
}

export function SeasonalSpotlight({
  spotlight,
  products,
  listItems,
  lastUpdatedLabel,
  onSelectProduct,
}: SeasonalSpotlightProps) {
  if (!spotlight) return null;

  return (
    <div>
      <section className="hero-band">
        <div className="container">
          <p className="hero-eyebrow">{spotlight.kicker}</p>
          <h1 className="hero-title">{spotlight.title}</h1>
          <p className="hero-lead">{spotlight.editorial_note}</p>

          <div className="hero-meta-row tabular">
            <span className="hero-meta-item">
              <span className="status-dot" aria-hidden="true" />
              {lastUpdatedLabel}
            </span>
          </div>
        </div>
      </section>

      <section className="catalog-section">
        <div className="container">
          {products.length === 0 ? (
            <p className="modal-subtitle">
              No seasonal items published yet for {spotlight.title}.
            </p>
          ) : (
            <div className="product-grid">
              {products.map((product, idx) => {
                const inListCount = listItems
                  .filter((item) => item.product_id === product.product_id)
                  .reduce((sum, item) => sum + item.quantity, 0);

                return (
                  <ProductCard
                    key={product.product_id}
                    product={product}
                    index={idx}
                    inListCount={inListCount}
                    onSelect={onSelectProduct}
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

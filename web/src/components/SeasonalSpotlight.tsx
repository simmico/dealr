import { useMemo, useState } from "react";
import type {
  ActiveSpotlight,
  CanonicalProduct,
  CategoryId,
  ShoppingListItem,
} from "../types";
import { ProductCard } from "./ProductCard";

const SPOTLIGHT_CATEGORY_LABELS: Record<CategoryId, string> = {
  seasonal: "Stationery & lunchboxes",
  pantry: "Lunchbox & snacks",
  beverages: "Drinks & juices",
  "dairy-eggs": "Dairy & yoghurt",
  household: "Household",
  bakery: "Bakery",
  frozen: "Frozen",
  "personal-care": "Personal care",
};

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
  const [selectedCategory, setSelectedCategory] = useState<"all" | CategoryId>(
    "all"
  );

  const categoryTabs = useMemo(() => {
    const present = new Set<CategoryId>(products.map((p) => p.category));
    const ordered: CategoryId[] = [
      "seasonal",
      "pantry",
      "beverages",
      "dairy-eggs",
      "bakery",
      "household",
      "frozen",
      "personal-care",
    ];
    return [
      { id: "all" as const, label: "All" },
      ...ordered
        .filter((id) => present.has(id))
        .map((id) => ({ id, label: SPOTLIGHT_CATEGORY_LABELS[id] })),
    ];
  }, [products]);

  const filteredProducts = useMemo(() => {
    if (selectedCategory === "all") return products;
    return products.filter((p) => p.category === selectedCategory);
  }, [products, selectedCategory]);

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

      {categoryTabs.length > 2 && (
        <section className="controls-band">
          <div className="container">
            <div
              className="category-tabs"
              role="tablist"
              aria-label={`${spotlight.title} categories`}
            >
              {categoryTabs.map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={selectedCategory === tab.id}
                  className={`category-tab${
                    selectedCategory === tab.id ? " is-active" : ""
                  }`}
                  onClick={() => setSelectedCategory(tab.id)}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>
        </section>
      )}

      <section className="catalog-section">
        <div className="container">
          {filteredProducts.length === 0 ? (
            <p className="modal-subtitle">
              No seasonal items published yet for {spotlight.title}.
            </p>
          ) : (
            <div className="product-grid">
              {filteredProducts.map((product, idx) => {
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

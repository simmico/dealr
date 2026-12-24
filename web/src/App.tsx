import { useEffect, useMemo, useState } from "react";
import { loadDealrCatalog } from "./lib/firebaseCatalog";
import { startScroll, scrollToTarget, setModalScrollLock } from "./lib/scrollEngine";
import { watchReveals } from "./lib/reveals";
import type {
  CanonicalProduct,
  CategoryId,
  DealrCatalog,
  ProductVariant,
  ShoppingListItem,
  StoreOffer,
} from "./types";
import { LandingPage } from "./components/LandingPage";
import { ProductCard } from "./components/ProductCard";
import { CompareModal } from "./components/CompareModal";
import { ShoppingListModal } from "./components/ShoppingListModal";
import { SeasonalSpotlight } from "./components/SeasonalSpotlight";

const LIST_STORAGE_KEY = "dealr.shopping_list.v2";

type ViewMode = "landing" | "groceries" | "spotlight";
type SortMode = "savings" | "price" | "unit";

const CATEGORY_LABELS: Record<CategoryId, string> = {
  "dairy-eggs": "Dairy & eggs",
  pantry: "Pantry",
  beverages: "Beverages",
  household: "Household",
  bakery: "Bakery",
  frozen: "Frozen",
  "personal-care": "Personal care",
  seasonal: "Seasonal",
};

function loadSavedList(): ShoppingListItem[] {
  try {
    const raw = window.localStorage.getItem(LIST_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function formatLastUpdated(isoString: string | undefined): string {
  if (!isoString) return "Last updated recently";
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) return "Last updated recently";
  const datePart = parsed.toLocaleDateString("en-ZA", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
  const timePart = parsed.toLocaleTimeString("en-ZA", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
  return `Last updated ${datePart} ${timePart}`;
}

export function App() {
  const [catalog, setCatalog] = useState<DealrCatalog | null>(null);
  const [view, setView] = useState<ViewMode>("landing");
  const [category, setCategory] = useState<"all" | CategoryId>("all");
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState<SortMode>("savings");
  const [verifiedOnly, setVerifiedOnly] = useState(false);

  const [selectedProduct, setSelectedProduct] = useState<CanonicalProduct | null>(
    null
  );
  const [listOpen, setListOpen] = useState(false);
  const [listItems, setListItems] = useState<ShoppingListItem[]>(loadSavedList);

  useEffect(() => {
    const stopScroll = startScroll();
    const stopReveals = watchReveals(document);
    return () => {
      stopReveals();
      stopScroll();
    };
  }, []);

  useEffect(() => {
    let active = true;
    loadDealrCatalog().then((data) => {
      if (!active) return;
      setCatalog(data);
    });
    return () => {
      active = false;
    };
  }, []);

  const anyModalOpen = selectedProduct !== null || listOpen;
  useEffect(() => {
    setModalScrollLock(anyModalOpen);
    return () => {
      if (anyModalOpen) setModalScrollLock(false);
    };
  }, [anyModalOpen]);

  useEffect(() => {
    try {
      window.localStorage.setItem(LIST_STORAGE_KEY, JSON.stringify(listItems));
    } catch {
      // Ignore storage quota errors in restricted browsing modes.
    }
  }, [listItems]);

  const handleAddOffer = (
    product: CanonicalProduct,
    variant: ProductVariant,
    offer: StoreOffer
  ) => {
    const id = `${product.product_id}:${variant.variant_id}:${offer.store_id}`;
    setListItems((prev) => {
      const existing = prev.find((item) => item.id === id);
      if (existing) return prev;
      return [
        ...prev,
        {
          id,
          product_id: product.product_id,
          variant_id: variant.variant_id,
          product_title: product.title,
          pack_size_display: variant.pack_size_display,
          store_id: offer.store_id,
          store_name: offer.store_name,
          offer_id: offer.offer_id,
          unit_price_zar: offer.effective_price_zar,
          loyalty_program: offer.loyalty_program,
          promo_label: offer.promo_label,
          product_url: offer.affiliate_url ?? offer.product_url,
          quantity: 1,
          checked: false,
        },
      ];
    });
  };

  const handleUpdateQty = (itemId: string, delta: number) => {
    setListItems((prev) =>
      prev
        .map((item) =>
          item.id === itemId
            ? { ...item, quantity: item.quantity + delta }
            : item
        )
        .filter((item) => item.quantity > 0)
    );
  };

  const handleToggleChecked = (itemId: string) => {
    setListItems((prev) =>
      prev.map((item) =>
        item.id === itemId ? { ...item, checked: !item.checked } : item
      )
    );
  };

  const handleRemoveItem = (itemId: string) => {
    setListItems((prev) => prev.filter((item) => item.id !== itemId));
  };

  const handleClearAll = () => {
    setListItems([]);
  };

  const categoryTabs = useMemo(() => {
    const present = new Set<CategoryId>();
    if (catalog) {
      for (const prod of catalog.products) {
        present.add(prod.category);
      }
    }
    const orderedIds = Array.from(present).sort((a, b) =>
      CATEGORY_LABELS[a].localeCompare(CATEGORY_LABELS[b])
    );
    return [
      { id: "all" as const, label: "All staples" },
      ...orderedIds.map((id) => ({ id, label: CATEGORY_LABELS[id] })),
    ];
  }, [catalog]);

  useEffect(() => {
    if (category !== "all" && !categoryTabs.some((t) => t.id === category)) {
      setCategory("all");
    }
  }, [category, categoryTabs]);

  const filteredProducts = useMemo(() => {
    if (!catalog) return [];
    const term = search.trim().toLowerCase();
    const list = catalog.products.filter((prod) => {
      if (category !== "all" && prod.category !== category) return false;
      if (verifiedOnly && !prod.has_verified_drop) return false;
      if (term) {
        const sizes = prod.variants.map((v) => v.pack_size_display).join(" ");
        const hay = `${prod.title} ${prod.brand ?? ""} ${sizes}`.toLowerCase();
        if (!hay.includes(term)) return false;
      }
      return true;
    });

    return [...list].sort((a, b) => {
      if (sortBy === "price") return a.best_price_zar - b.best_price_zar;
      if (sortBy === "unit") {
        const ua =
          a.variants[0]?.offers[0]?.unit_price_zar ?? Number.MAX_SAFE_INTEGER;
        const ub =
          b.variants[0]?.offers[0]?.unit_price_zar ?? Number.MAX_SAFE_INTEGER;
        return ua - ub;
      }
      return b.max_savings_zar - a.max_savings_zar;
    });
  }, [catalog, category, search, sortBy, verifiedOnly]);

  const totalListCount = listItems.reduce((sum, item) => sum + item.quantity, 0);
  const lastUpdatedLabel = formatLastUpdated(catalog?.meta.updated_at);
  const spotlightKicker = catalog?.spotlight?.kicker ?? "This time it's...";
  const spotlightTitle = catalog?.spotlight?.title ?? "Seasonal";
  const spotlightNavLabel = `${spotlightKicker} ${spotlightTitle}`;

  const switchView = (next: ViewMode) => {
    setView(next);
    scrollToTarget(0);
  };

  return (
    <div>
      <header className="site-header">
        <div className="site-header__inner">
          <button
            type="button"
            className="wordmark"
            onClick={() => switchView("landing")}
          >
            dealr
          </button>

          <nav className="nav-tabs" aria-label="Primary navigation">
            <button
              type="button"
              className={`nav-pill-btn${view === "groceries" ? " is-active" : ""}`}
              onClick={() => switchView("groceries")}
            >
              Daily essentials
            </button>
            <button
              type="button"
              className={`nav-pill-btn nav-spotlight-btn${
                view === "spotlight" ? " is-active" : ""
              }`}
              onClick={() => switchView("spotlight")}
            >
              <span className="status-dot" aria-hidden="true" />
              <span>{spotlightNavLabel}</span>
              <span
                className="material-symbols-outlined"
                style={{ fontSize: 16 }}
              >
                arrow_forward
              </span>
            </button>
          </nav>

          <button
            type="button"
            className="list-trigger"
            onClick={() => setListOpen(true)}
          >
            <span className="material-symbols-outlined">shopping_bag</span>
            <span>My list</span>
            <span className="list-trigger__count">({totalListCount})</span>
          </button>
        </div>
      </header>

      <main>
        {view === "landing" ? (
          <LandingPage
            spotlightTitle={spotlightTitle}
            lastUpdatedLabel={lastUpdatedLabel}
            onStartSaving={() => switchView("groceries")}
            onOpenSpotlight={() => switchView("spotlight")}
          />
        ) : view === "groceries" ? (
          <>
            <section className="hero-band">
              <div className="container">
                <p className="hero-eyebrow">Daily essentials</p>
                <h1 className="hero-title">
                  Weekly grocery prices, organised by store.
                </h1>
                <p className="hero-lead">
                  Tap any item to choose a size and compare prices.
                </p>

                <div className="hero-meta-row tabular">
                  <span className="hero-meta-item">
                    <span className="status-dot" aria-hidden="true" />
                    {lastUpdatedLabel}
                  </span>
                </div>
              </div>
            </section>

            <section className="controls-band">
              <div
                className="container"
                style={{ display: "flex", flexDirection: "column", gap: 18 }}
              >
                <div className="search-field search-field--prominent">
                  <span className="material-symbols-outlined search-field__icon">
                    search
                  </span>
                  <input
                    type="search"
                    className="search-field__input"
                    placeholder="Search milk, eggs, coffee, oil..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    aria-label="Search groceries"
                  />
                </div>

                <div className="controls-top">
                  <div
                    className="category-tabs"
                    role="tablist"
                    aria-label="Categories"
                  >
                    {categoryTabs.map((tab) => (
                      <button
                        key={tab.id}
                        type="button"
                        role="tab"
                        aria-selected={category === tab.id}
                        className={`category-tab${
                          category === tab.id ? " is-active" : ""
                        }`}
                        onClick={() => setCategory(tab.id)}
                      >
                        {tab.label}
                      </button>
                    ))}
                  </div>

                  <div className="controls-right">
                    <div
                      className="segmented"
                      role="group"
                      aria-label="Sort products"
                    >
                      <button
                        type="button"
                        className={`segmented__btn${
                          sortBy === "savings" ? " is-active" : ""
                        }`}
                        onClick={() => setSortBy("savings")}
                      >
                        Most savings
                      </button>
                      <button
                        type="button"
                        className={`segmented__btn${
                          sortBy === "price" ? " is-active" : ""
                        }`}
                        onClick={() => setSortBy("price")}
                      >
                        Lowest price
                      </button>
                      <button
                        type="button"
                        className={`segmented__btn${
                          sortBy === "unit" ? " is-active" : ""
                        }`}
                        onClick={() => setSortBy("unit")}
                      >
                        Unit price
                      </button>
                    </div>

                    <button
                      type="button"
                      role="switch"
                      aria-checked={verifiedOnly}
                      className={`switch-control${
                        verifiedOnly ? " is-active" : ""
                      }`}
                      onClick={() => setVerifiedOnly((v) => !v)}
                    >
                      <span className="switch-track" aria-hidden="true">
                        <span className="switch-thumb" />
                      </span>
                      <span>Verified drops</span>
                    </button>
                  </div>
                </div>
              </div>
            </section>

            <section className="catalog-section">
              <div className="container">
                {filteredProducts.length === 0 ? (
                  <p className="modal-subtitle">
                    No matching staples found. Try clearing your search or
                    category filter.
                  </p>
                ) : (
                  <div className="product-grid">
                    {filteredProducts.map((product, idx) => {
                      const inListCount = listItems
                        .filter(
                          (item) => item.product_id === product.product_id
                        )
                        .reduce((sum, item) => sum + item.quantity, 0);

                      return (
                        <ProductCard
                          key={product.product_id}
                          product={product}
                          index={idx}
                          inListCount={inListCount}
                          onSelect={setSelectedProduct}
                        />
                      );
                    })}
                  </div>
                )}
              </div>
            </section>
          </>
        ) : (
          <SeasonalSpotlight
            spotlight={catalog?.spotlight ?? null}
            products={catalog?.spotlight_products ?? []}
            listItems={listItems}
            lastUpdatedLabel={lastUpdatedLabel}
            onSelectProduct={setSelectedProduct}
          />
        )}
      </main>

      <footer className="site-footer">
        <div className="container site-footer__inner">
          <span>
            dealr · Free South African grocery comparison. {lastUpdatedLabel}.
          </span>
          <span>
            Store prices link directly to each retailer for confirmation.
          </span>
        </div>
      </footer>

      <CompareModal
        product={selectedProduct}
        listItems={listItems}
        onClose={() => setSelectedProduct(null)}
        onAddOffer={handleAddOffer}
        onViewList={() => {
          setSelectedProduct(null);
          setListOpen(true);
        }}
      />

      <ShoppingListModal
        isOpen={listOpen}
        items={listItems}
        onClose={() => setListOpen(false)}
        onContinueBrowsing={() => {
          setListOpen(false);
          switchView("groceries");
        }}
        onUpdateQty={handleUpdateQty}
        onToggleChecked={handleToggleChecked}
        onRemoveItem={handleRemoveItem}
        onClearAll={handleClearAll}
      />
    </div>
  );
}

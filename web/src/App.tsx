import { useEffect, useMemo, useRef, useState } from "react";
import { flushSync } from "react-dom";
import {
  getCachedDealrCatalog,
  loadDealrCatalog,
  type DealrRequestType,
} from "./lib/firebaseCatalog";
import { SUPPORT_EMAIL } from "./lib/config";
import { scrollToTarget, setModalScrollLock } from "./lib/scrollEngine";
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
import { StapleDetailView } from "./components/StapleDetailView";
import { ShoppingListModal } from "./components/ShoppingListModal";
import { SeasonalSpotlight } from "./components/SeasonalSpotlight";
import { RequestModal } from "./components/RequestModal";

const LIST_STORAGE_KEY = "dealr.shopping_list.v2";

function normalizeSearchText(value: string): string {
  return value.toLowerCase().replace(/[-_]+/g, " ").replace(/\s+/g, " ").trim();
}

const SEARCH_SYNONYMS: Record<string, string[]> = {
  "toilet-paper": ["toilet roll", "toilet rolls", "loo roll", "bog roll", "tp"],
  "fabric-softener": ["sta soft", "stasoft", "softener", "comfort"],
  "surface-cleaner": [
    "handy andy",
    "jif",
    "cif",
    "all purpose",
    "multi purpose",
    "cream cleaner",
    "floor cleaner",
  ],
  "laundry-liquid": [
    "omo liquid",
    "skip liquid",
    "ariel liquid",
    "sunlight liquid",
    "washing liquid",
    "laundry liquid",
    "auto liquid",
    "detergent liquid",
  ],
  "dishwashing-liquid": [
    "sunlight liquid refill",
    "sunlight refill",
    "dishwashing refill",
    "dish soap",
    "washing up liquid",
  ],
  "concentrated-juice": ["oros", "squash", "concentrate", "cordial"],
  "2-minute-noodles": ["2 min", "two minute", "instant noodles", "noodles"],
  "hot-chocolate-milo": ["milo", "hot choc", "hot chocolate", "cocoa"],
  maas: ["amasi", "maas", "sour milk"],
  polony: ["polony", "french polony", "chicken polony"],
  viennas: ["vienna", "viennas", "red viennas", "smoked viennas"],
  "washing-powder": ["omo powder", "washing powder", "soap powder"],
  "cooking-oil": ["oil", "sunflower oil", "canola oil"],
  toothpaste: ["tooth paste", "toothpaste", "colgate", "sensodyne"],
  "baked-beans": ["baked beans", "beans"],
};

function runWithViewTransition(update: () => void): void {
  const prefersReduced =
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const doc = document as Document & {
    startViewTransition?: (cb: () => void) => { finished: Promise<void> };
  };
  if (!prefersReduced && typeof doc.startViewTransition === "function") {
    doc.startViewTransition(() => {
      flushSync(update);
    });
  } else {
    update();
  }
}

type ViewMode = "groceries" | "spotlight" | "about";

const CATEGORY_LABELS: Record<CategoryId, string> = {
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

interface ParsedRoute {
  view: ViewMode;
  slug: string | null;
}

function parseRouteFromLocation(): ParsedRoute {
  const path = window.location.pathname.replace(/\/+$/, "") || "/";
  if (path === "/" || path === "/groceries") {
    return { view: "groceries", slug: null };
  }
  if (path.startsWith("/groceries/")) {
    return {
      view: "groceries",
      slug: decodeURIComponent(path.slice("/groceries/".length)),
    };
  }
  if (path === "/spotlight") return { view: "spotlight", slug: null };
  if (path.startsWith("/spotlight/")) {
    return {
      view: "spotlight",
      slug: decodeURIComponent(path.slice("/spotlight/".length)),
    };
  }
  if (path === "/about") return { view: "about", slug: null };
  return { view: "groceries", slug: null };
}

function buildRoutePath(view: ViewMode, slug: string | null): string {
  if (view === "about") return "/about";
  if (view === "groceries" && !slug) return "/";
  if (!slug) return `/${view}`;
  return `/${view}/${encodeURIComponent(slug)}`;
}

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
  const initialRoute = useMemo(() => parseRouteFromLocation(), []);
  const [catalog, setCatalog] = useState<DealrCatalog | null>(() =>
    getCachedDealrCatalog()
  );
  const [loadError, setLoadError] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [view, setView] = useState<ViewMode>(initialRoute.view);
  const [category, setCategory] = useState<"all" | CategoryId>("all");
  const [search, setSearch] = useState("");
  const [pendingSlug, setPendingSlug] = useState<string | null>(
    initialRoute.slug
  );

  const [selectedProduct, setSelectedProduct] = useState<CanonicalProduct | null>(
    null
  );
  const [selectedOrigin, setSelectedOrigin] = useState<"groceries" | "spotlight">(
    initialRoute.view === "spotlight" ? "spotlight" : "groceries"
  );
  const [initialBrand, setInitialBrand] = useState<string | null>(null);
  const [listOpen, setListOpen] = useState(false);
  const [requestOpen, setRequestOpen] = useState(false);
  const [requestType, setRequestType] = useState<DealrRequestType>("store");
  const [listItems, setListItems] = useState<ShoppingListItem[]>(loadSavedList);
  const [listPulsing, setListPulsing] = useState(false);
  const [transitionSlug, setTransitionSlug] = useState<string | null>(null);
  const pulseTimerRef = useRef<number | null>(null);
  const savedScrollRef = useRef<Record<"groceries" | "spotlight", number>>({
    groceries: 0,
    spotlight: 0,
  });
  const controlsAnchorRef = useRef<HTMLDivElement | null>(null);

  const scrollToCatalogStart = () => {
    const anchor = controlsAnchorRef.current;
    if (!anchor) return;
    const headerHeight = window.innerWidth <= 767 ? 52 : 64;
    const targetY = Math.max(0, anchor.offsetTop - headerHeight);
    if (window.scrollY > targetY) {
      window.scrollTo({ top: targetY, behavior: "auto" });
    }
  };

  useEffect(() => {
    let active = true;
    setLoadError(false);
    loadDealrCatalog()
      .then((data) => {
        if (!active) return;
        setCatalog(data);
        setLoadError(false);
      })
      .catch(() => {
        if (!active) return;
        setLoadError(true);
      });
    return () => {
      active = false;
    };
  }, [loadAttempt]);

  useEffect(() => {
    if (!catalog) return;
    if (!pendingSlug) {
      setSelectedProduct(null);
      return;
    }
    const sourceList =
      view === "spotlight" ? catalog.spotlight_products : catalog.products;
    const found =
      sourceList.find((p) => p.slug === pendingSlug) ??
      catalog.products.find((p) => p.slug === pendingSlug) ??
      catalog.spotlight_products.find((p) => p.slug === pendingSlug) ??
      null;
    setSelectedProduct(found);
    setSelectedOrigin(view === "spotlight" ? "spotlight" : "groceries");
  }, [catalog, pendingSlug, view]);

  useEffect(() => {
    const onPopState = () => {
      const next = parseRouteFromLocation();
      setView(next.view);
      setPendingSlug(next.slug);
      setInitialBrand(null);
      if (!next.slug) {
        setSelectedProduct(null);
        if (next.view === "groceries" || next.view === "spotlight") {
          const y = savedScrollRef.current[next.view] ?? 0;
          requestAnimationFrame(() => {
            window.scrollTo({ top: y });
          });
        } else {
          scrollToTarget(0);
        }
      } else {
        scrollToTarget(0);
      }
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    const anyModalOpen = listOpen || requestOpen;
    setModalScrollLock(anyModalOpen);
    return () => {
      if (anyModalOpen) setModalScrollLock(false);
    };
  }, [listOpen, requestOpen]);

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
    offer: StoreOffer,
    mode: "single" | "multibuy" = "single"
  ) => {
    const isMultibuy =
      mode === "multibuy" &&
      Boolean(offer.multibuy_qty) &&
      Boolean(offer.multibuy_total_zar);
    const baseId = `${product.product_id}:${variant.variant_id}:${offer.store_id}:${(
      offer.brand ?? ""
    ).toLowerCase()}`;
    const id = `${baseId}:${isMultibuy ? "multibuy" : "single"}`;
    const displayTitle =
      offer.brand && !product.title.toLowerCase().includes(offer.brand.toLowerCase())
        ? `${offer.brand} ${product.title}`
        : product.title;
    setListItems((prev) => {
      const existing = prev.find(
        (item) => item.id === id || (!isMultibuy && item.id === baseId)
      );
      if (existing) return prev;
      return [
        ...prev,
        {
          id,
          product_id: product.product_id,
          variant_id: variant.variant_id,
          product_title: displayTitle,
          pack_size_display: variant.pack_size_display,
          store_id: offer.store_id,
          store_name: offer.store_name,
          offer_id: offer.offer_id,
          unit_price_zar: isMultibuy
            ? offer.multibuy_total_zar!
            : offer.effective_price_zar,
          loyalty_program: offer.loyalty_program,
          promo_label: isMultibuy
            ? `Deal: ${offer.multibuy_qty} for R${offer.multibuy_total_zar!.toFixed(2)}`
            : offer.promo_label,
          product_url: offer.affiliate_url ?? offer.product_url,
          quantity: 1,
          multibuy_qty: isMultibuy ? offer.multibuy_qty : null,
        },
      ];
    });
    if (pulseTimerRef.current !== null) {
      window.clearTimeout(pulseTimerRef.current);
    }
    setListPulsing(false);
    requestAnimationFrame(() => {
      setListPulsing(true);
      pulseTimerRef.current = window.setTimeout(() => {
        setListPulsing(false);
      }, 660);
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

  const filteredEntries = useMemo(() => {
    if (!catalog) return [];
    const term = normalizeSearchText(search);

    const pool = catalog.products.filter(
      (prod) => category === "all" || prod.category === category
    );

    if (!term) {
      return pool
        .map((product) => ({ product, matchedBrand: null as string | null }))
        .sort((a, b) => a.product.title.localeCompare(b.product.title));
    }

    const synonymHits = new Set<string>();
    for (const [slug, phrases] of Object.entries(SEARCH_SYNONYMS)) {
      if (
        phrases.some((phrase) => {
          const normPhrase = normalizeSearchText(phrase);
          return normPhrase.includes(term) || term.includes(normPhrase);
        })
      ) {
        synonymHits.add(slug);
      }
    }

    type RankedEntry = {
      product: CanonicalProduct;
      matchedBrand: string | null;
      tier: number;
    };

    const primaryMatches: RankedEntry[] = [];
    const fallbackMatches: RankedEntry[] = [];

    for (const prod of pool) {
      const titleLower = normalizeSearchText(prod.title);
      const catLabel = normalizeSearchText(CATEGORY_LABELS[prod.category] ?? "");
      const allBrands = Array.from(
        new Set(
          prod.variants
            .flatMap((v) => v.offers.map((o) => o.brand))
            .filter((b): b is string => Boolean(b))
        )
      );
      const brandHit = allBrands.find((b) =>
        normalizeSearchText(b).includes(term)
      );

      if (titleLower.includes(term)) {
        primaryMatches.push({
          product: prod,
          matchedBrand: null,
          tier: titleLower.startsWith(term) ? 0 : 1,
        });
      } else if (synonymHits.has(prod.slug)) {
        primaryMatches.push({
          product: prod,
          matchedBrand: brandHit ?? null,
          tier: 1,
        });
      } else if (brandHit) {
        primaryMatches.push({
          product: prod,
          matchedBrand: brandHit,
          tier: 2,
        });
      } else if (catLabel.includes(term)) {
        primaryMatches.push({
          product: prod,
          matchedBrand: null,
          tier: 3,
        });
      } else {
        const sizes = prod.variants.map((v) => v.pack_size_display).join(" ");
        const offerTitles = prod.variants
          .flatMap((v) => v.offers.map((o) => o.raw_title))
          .join(" ");
        if (normalizeSearchText(`${sizes} ${offerTitles}`).includes(term)) {
          fallbackMatches.push({
            product: prod,
            matchedBrand: null,
            tier: 4,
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
  }, [catalog, category, search]);

  const totalListCount = listItems.reduce((sum, item) => sum + item.quantity, 0);
  const lastUpdatedLabel = formatLastUpdated(catalog?.meta.updated_at);
  const spotlightKicker = catalog?.spotlight?.kicker ?? "This time it's...";
  const spotlightTitle = catalog?.spotlight?.title ?? "Seasonal";
  const spotlightNavLabel = `${spotlightKicker} ${spotlightTitle}`;

  const openRequestModal = (defaultType: DealrRequestType = "store") => {
    setRequestType(defaultType);
    setRequestOpen(true);
  };

  const navigateTo = (
    nextView: ViewMode,
    slug: string | null = null,
    restoreScrollY: number | null = null
  ) => {
    const nextPath = buildRoutePath(nextView, slug);
    if (window.location.pathname !== nextPath) {
      window.history.pushState({ view: nextView, slug }, "", nextPath);
    }
    setView(nextView);
    setPendingSlug(slug);
    if (restoreScrollY !== null) {
      requestAnimationFrame(() => {
        window.scrollTo({ top: restoreScrollY });
      });
    } else {
      scrollToTarget(0);
    }
  };

  const switchView = (next: ViewMode) => {
    setSelectedProduct(null);
    setInitialBrand(null);
    navigateTo(next, null);
  };

  const openStaple = (
    product: CanonicalProduct,
    origin: "groceries" | "spotlight",
    brandPreselect: string | null = null
  ) => {
    savedScrollRef.current[origin] = window.scrollY;
    setTransitionSlug(product.slug);
    runWithViewTransition(() => {
      setSelectedOrigin(origin);
      setInitialBrand(brandPreselect);
      setSelectedProduct(product);
      navigateTo(origin, product.slug);
    });
  };

  const handleBackFromDetail = () => {
    const restoreY = savedScrollRef.current[selectedOrigin] ?? 0;
    const prevSlug = selectedProduct?.slug ?? null;
    if (prevSlug) setTransitionSlug(prevSlug);
    runWithViewTransition(() => {
      setSelectedProduct(null);
      setInitialBrand(null);
      navigateTo(selectedOrigin, null, restoreY);
    });
  };

  return (
    <div className="app-shell">
      <header className="site-header">
        <div className="site-header__inner">
          <button
            type="button"
            className="wordmark"
            onClick={() => switchView("groceries")}
          >
            dealr
          </button>

          <div className="header-mobile-actions">
            <button
              type="button"
              className="header-about-mobile"
              onClick={() => openRequestModal("store")}
            >
              Request
            </button>
            <button
              type="button"
              className="header-about-mobile"
              onClick={() => switchView("about")}
            >
              How it works
            </button>
          </div>

          <nav className="nav-tabs" aria-label="Primary navigation">
            <button
              type="button"
              className={`nav-pill-btn${
                view === "groceries" && !selectedProduct ? " is-active" : ""
              }`}
              onClick={() => switchView("groceries")}
            >
              Daily essentials
            </button>
            <button
              type="button"
              className={`nav-pill-btn${
                view === "spotlight" && !selectedProduct ? " is-active" : ""
              }`}
              onClick={() => switchView("spotlight")}
            >
              <span>{spotlightNavLabel}</span>
              <span
                className="material-symbols-outlined"
                style={{ fontSize: 16 }}
              >
                arrow_forward
              </span>
            </button>
            <button
              type="button"
              className="nav-pill-btn"
              onClick={() => openRequestModal("store")}
            >
              Request
            </button>
          </nav>

          <button
            type="button"
            className={`list-trigger${listPulsing ? " is-pulsing" : ""}`}
            onClick={() => setListOpen(true)}
          >
            <span className="material-symbols-outlined">shopping_bag</span>
            <span>My list</span>
            <span className="list-trigger__count">({totalListCount})</span>
          </button>
        </div>
      </header>

      <main>
        {selectedProduct ? (
          <StapleDetailView
            product={selectedProduct}
            parentLabel={
              selectedOrigin === "spotlight"
                ? spotlightNavLabel
                : "Daily essentials"
            }
            initialBrand={initialBrand}
            listItems={listItems}
            onBack={handleBackFromDetail}
            onAddOffer={handleAddOffer}
            onViewList={() => setListOpen(true)}
            onOpenRequest={() => openRequestModal("store")}
          />
        ) : view === "about" ? (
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
                  Compare weekly prices across South African stores and build a
                  personalised shopping list you can share or download as a PDF.
                  Ad-free, no account needed.
                </p>

                <div className="hero-meta-row tabular">
                  <span className="hero-meta-item">{lastUpdatedLabel}</span>
                </div>
              </div>
            </section>

            {catalog?.spotlight ? (
              <section className="spotlight-banner-section">
                <div className="container">
                  <button
                    type="button"
                    className="spotlight-banner"
                    onClick={() => switchView("spotlight")}
                  >
                    <div className="spotlight-banner__content">
                      <p className="spotlight-banner__kicker">
                        {spotlightKicker}
                      </p>
                      <h2 className="spotlight-banner__title">
                        {spotlightTitle}
                      </h2>
                      <p className="spotlight-banner__meta">
                        {catalog.spotlight.editorial_note ||
                          "Compare seasonal specials across South African retailers to find the best deal."}
                      </p>
                    </div>
                    <span className="spotlight-banner__cta">
                      <span className="spotlight-banner__cta-label">
                        Compare deals
                      </span>
                      <span
                        className="material-symbols-outlined spotlight-banner__arrow"
                        aria-hidden="true"
                      >
                        arrow_forward
                      </span>
                    </span>
                  </button>
                </div>
              </section>
            ) : null}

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
                      placeholder="Search groceries..."
                      value={search}
                      onChange={(e) => {
                        setSearch(e.target.value);
                        scrollToCatalogStart();
                      }}
                      aria-label="Search groceries"
                    />
                  </div>

                  <div className="category-select-wrap">
                    <select
                      className="category-select"
                      value={category}
                      onChange={(e) => {
                        setCategory(e.target.value as "all" | CategoryId);
                        scrollToCatalogStart();
                      }}
                      aria-label="Filter by category"
                    >
                      {categoryTabs.map((tab) => (
                        <option key={tab.id} value={tab.id}>
                          {tab.label}
                        </option>
                      ))}
                    </select>
                    <span
                      className="material-symbols-outlined category-select__icon"
                      aria-hidden="true"
                    >
                      expand_more
                    </span>
                  </div>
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
                        onClick={() => {
                          setCategory(tab.id);
                          scrollToCatalogStart();
                        }}
                      >
                        {tab.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </section>

            <section className="catalog-section">
              <div className="container">
                {loadError && catalog === null ? (
                  <div className="empty-state">
                    <p className="modal-subtitle">
                      Could not load this week&apos;s prices. Please check your
                      connection and try again.
                    </p>
                    <button
                      type="button"
                      className="btn-primary"
                      style={{ marginTop: "1rem" }}
                      onClick={() => setLoadAttempt((n) => n + 1)}
                    >
                      Try again
                    </button>
                  </div>
                ) : catalog === null ? (
                  <p className="modal-subtitle">Loading weekly prices...</p>
                ) : filteredEntries.length === 0 ? (
                  <p className="modal-subtitle">
                    No matching staples found. Try clearing your search or
                    category filter. Want to see something specific?{" "}
                    <button
                      type="button"
                      className="email-cta-link footer-link-btn"
                      onClick={() => openRequestModal("product")}
                    >
                      Request it here
                    </button>
                    .
                  </p>
                ) : (
                  <div className="product-grid">
                    {filteredEntries.map(({ product, matchedBrand }) => {
                      const inListCount = listItems
                        .filter(
                          (item) => item.product_id === product.product_id
                        )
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
                          onSelect={(p) =>
                            openStaple(p, "groceries", matchedBrand)
                          }
                        />
                      );
                    })}
                  </div>
                )}
              </div>
            </section>
          </>
        ) : loadError && catalog === null ? (
          <section className="catalog-section">
            <div className="container">
              <p className="modal-subtitle">
                Could not load this week&apos;s prices. Please check your
                connection and try again.
              </p>
              <button
                type="button"
                className="btn-primary"
                style={{ marginTop: "1rem" }}
                onClick={() => setLoadAttempt((n) => n + 1)}
              >
                Try again
              </button>
            </div>
          </section>
        ) : (
          <SeasonalSpotlight
            spotlight={catalog?.spotlight ?? null}
            products={catalog?.spotlight_products ?? []}
            listItems={listItems}
            lastUpdatedLabel={lastUpdatedLabel}
            transitionSlug={transitionSlug}
            onSelectProduct={(p, brand) => openStaple(p, "spotlight", brand ?? null)}
            onOpenRequest={() => openRequestModal("product")}
          />
        )}
      </main>

      <footer className="site-footer">
        <div className="container site-footer__inner">
          <span>
            Dealr · Free South African grocery comparison. {lastUpdatedLabel}.
          </span>
          <div className="site-footer__links">
            <button
              type="button"
              className="btn-text-muted footer-link-btn"
              onClick={() => switchView("about")}
            >
              How Dealr works
            </button>
            <button
              type="button"
              className="email-cta-link footer-link-btn"
              onClick={() => openRequestModal("store")}
            >
              Request a store or brand
            </button>
            <a
              href={`mailto:${SUPPORT_EMAIL}`}
              className="btn-text-muted footer-link-btn"
            >
              {SUPPORT_EMAIL}
            </a>
            <span>
              Store prices link directly to each retailer for confirmation.
            </span>
          </div>
        </div>
      </footer>

      <nav className="mobile-bottom-bar" aria-label="Mobile navigation">
        {selectedProduct ? (
          <div className="mobile-bottom-bar--detail">
            <button
              type="button"
              className="btn-secondary mobile-bar-btn"
              onClick={handleBackFromDetail}
            >
              <span className="material-symbols-outlined">arrow_back</span>
              <span>Back</span>
            </button>
            <button
              type="button"
              className={`btn-primary mobile-bar-btn${
                listPulsing ? " is-pulsing" : ""
              }`}
              onClick={() => setListOpen(true)}
            >
              <span className="material-symbols-outlined">shopping_bag</span>
              <span className={`tabular${listPulsing ? " is-pulsing" : ""}`}>
                My list ({totalListCount})
              </span>
            </button>
          </div>
        ) : (
          <div className="mobile-bottom-bar__tabs">
            <button
              type="button"
              className={`mobile-tab${
                view === "groceries" ? " is-active" : ""
              }`}
              onClick={() => switchView("groceries")}
            >
              <span className="material-symbols-outlined">shopping_basket</span>
              <span>Essentials</span>
            </button>
            <button
              type="button"
              className={`mobile-tab${
                view === "spotlight" ? " is-active" : ""
              }`}
              onClick={() => switchView("spotlight")}
            >
              <span className="material-symbols-outlined">local_offer</span>
              <span>This time it&apos;s...</span>
            </button>
            <button
              type="button"
              className="mobile-tab"
              onClick={() => setListOpen(true)}
            >
              <span className="material-symbols-outlined">shopping_bag</span>
              <span className={`tabular${listPulsing ? " is-pulsing" : ""}`}>
                My list ({totalListCount})
              </span>
            </button>
          </div>
        )}
      </nav>

      <ShoppingListModal
        isOpen={listOpen}
        items={listItems}
        onClose={() => setListOpen(false)}
        onUpdateQty={handleUpdateQty}
        onRemoveItem={handleRemoveItem}
        onClearAll={handleClearAll}
      />

      <RequestModal
        open={requestOpen}
        defaultType={requestType}
        onClose={() => setRequestOpen(false)}
      />
    </div>
  );
}

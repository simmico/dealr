import { SUPPORT_EMAIL } from "../lib/config";

interface LandingPageProps {
  spotlightTitle: string;
  lastUpdatedLabel: string;
  onStartSaving: () => void;
  onOpenSpotlight: () => void;
}

const PREVIEW_OFFERS = [
  { store: "Woolworths", price: "R34.99", note: "WRewards card" },
  { store: "Checkers", price: "R36.99", note: "Xtra Savings" },
  { store: "Makro", price: "R37.99", note: "mCard" },
  { store: "Pick n Pay", price: "R43.99", note: "Regular price" },
];

const JOURNEY_STEPS = [
  {
    num: "01",
    title: "Pick your staples",
    body: "Browse everyday items like milk, eggs, rice, and oil. Open any staple to switch between sizes such as 1 L, 2 L, or a 6-pack.",
  },
  {
    num: "02",
    title: "Choose your own stores",
    body: "Compare Woolworths, Checkers, Pick n Pay, Makro, Amazon.co.za, and Walmart SA side by side, including loyalty card prices.",
  },
  {
    num: "03",
    title: "Walk in with one list",
    body: "Every item you add is grouped by store with subtotals. Copy for WhatsApp or download a printable PDF. No account required.",
  },
];

export function LandingPage({
  spotlightTitle,
  lastUpdatedLabel,
  onStartSaving,
  onOpenSpotlight,
}: LandingPageProps) {
  return (
    <div className="about-page">
      <section className="about-section about-section--hero">
        <div className="container landing-hero-grid">
          <div>
            <p className="hero-eyebrow">How dealr works</p>
            <h1 className="landing-title">
              Compare groceries before you shop.
            </h1>
            <p className="hero-lead">
              Compare weekly prices across supermarkets and online stores in one
              spot. Ad-free, no accounts, no hopping between apps.
            </p>
            <div className="landing-hero-actions">
              <button
                type="button"
                className="btn-primary"
                onClick={onStartSaving}
              >
                Browse daily essentials
                <span className="material-symbols-outlined">arrow_forward</span>
              </button>
              <span className="landing-updated tabular">
                {lastUpdatedLabel}
              </span>
            </div>
          </div>

          <div className="preview-card" aria-label="Sample price comparison">
            <div className="preview-card__head">
              <p className="preview-card__title tabular">
                Full Cream Milk · 2 L
              </p>
            </div>
            <div className="preview-card__rows">
              {PREVIEW_OFFERS.map((row) => (
                <div key={row.store} className="preview-row">
                  <div>
                    <p className="preview-row__store">{row.store}</p>
                    <p className="preview-row__note">{row.note}</p>
                  </div>
                  <span className="preview-row__price tabular">
                    {row.price}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="about-section">
        <div className="container route-layout">
          <div className="route-header">
            <div>
              <p className="hero-eyebrow">Three simple steps</p>
              <h2 className="route-title">Three steps to the till.</h2>
            </div>
          </div>

          <ol className="route-steps">
            {JOURNEY_STEPS.map((step) => (
              <li key={step.num} className="route-step">
                <span className="route-step__num tabular">{step.num}</span>
                <h3 className="route-step__title">{step.title}</h3>
                <p className="route-step__body">{step.body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="landing-closing">
        <div className="container landing-closing__inner">
          <p className="hero-eyebrow">Free to use · No account needed</p>
          <h2 className="landing-closing__title">
            Ready to build this week&apos;s shopping list?
          </h2>
          <p className="hero-lead" style={{ margin: "0 auto 28px" }}>
            Browse daily essentials, pick the stores that suit your trip, and
            download your organised checklist before you head out.
          </p>
          <div className="landing-closing__actions">
            <button
              type="button"
              className="btn-primary"
              onClick={onStartSaving}
            >
              Start saving
              <span className="material-symbols-outlined">arrow_forward</span>
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={onOpenSpotlight}
            >
              This time it&apos;s {spotlightTitle}
            </button>
          </div>
          <p className="email-cta-note">
            We are actively adding more South African stores and direct retailer
            feeds. Want to see a specific product or brand?{" "}
            <a
              href={`mailto:${SUPPORT_EMAIL}?subject=Dealr%20product%20or%20brand%20request`}
              className="email-cta-link"
            >
              Email {SUPPORT_EMAIL}
            </a>
          </p>
        </div>
      </section>
    </div>
  );
}

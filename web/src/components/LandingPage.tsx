import { useEffect, useRef, useState } from "react";
import { drive } from "../lib/scrollEngine";
import { clamp, easeOutCubic, range } from "../lib/scrollMath";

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
  const beat1Ref = useRef<HTMLElement | null>(null);
  const rowsRef = useRef<Array<HTMLDivElement | null>>([]);

  const beat2Ref = useRef<HTMLElement | null>(null);
  const legRefs = useRef<Array<SVGPathElement | null>>([]);
  const riderRef = useRef<SVGGElement | null>(null);
  const [activeStep, setActiveStep] = useState(0);

  // Beat 1: Unfolding price comparison preview driven by scroll progress.
  useEffect(() => {
    const stage = beat1Ref.current;
    if (!stage) return;
    if (window.matchMedia("(max-width: 767px)").matches) return;

    const stop = drive(stage, (p) => {
      PREVIEW_OFFERS.forEach((_, idx) => {
        const el = rowsRef.current[idx];
        if (!el) return;
        const start = 0.08 + idx * 0.16;
        const end = start + 0.24;
        const t = easeOutCubic(range(p, start, end));
        el.style.opacity = String(0.18 + t * 0.82);
        el.style.transform = `translate3d(0, ${(1 - t) * 18}px, 0)`;
      });
    });

    return () => {
      stop();
      rowsRef.current.forEach((el) => {
        if (!el) return;
        el.style.opacity = "";
        el.style.transform = "";
      });
    };
  }, []);

  // Beat 2: Scrolltide drawn hairline path (3 legs + rider dot + step readout).
  useEffect(() => {
    const stage = beat2Ref.current;
    if (!stage) return;
    if (window.matchMedia("(max-width: 767px)").matches) return;

    let currentIdx = 0;
    const stop = drive(stage, (p) => {
      const legs = legRefs.current.filter(
        (el): el is SVGPathElement => el !== null
      );
      if (legs.length === 0) return;

      const u = range(p, 0.06, 0.92) * legs.length;
      const active = clamp(Math.floor(u), 0, legs.length - 1);

      legs.forEach((path, i) => {
        const k = easeOutCubic(clamp(u - i));
        path.style.strokeDashoffset = String(1 - k);
        if (i === active && riderRef.current) {
          const pt = path.getPointAtLength(path.getTotalLength() * k);
          riderRef.current.setAttribute(
            "transform",
            `translate(${pt.x} ${pt.y})`
          );
        }
      });

      if (active !== currentIdx) {
        currentIdx = active;
        setActiveStep(active);
      }
    });

    return () => {
      stop();
    };
  }, []);

  return (
    <div className="landing">
      {/* Beat 1: Pinned unfolding price comparison */}
      <section ref={beat1Ref} className="landing-stage landing-stage--hero">
        <div className="landing-stage__pin">
          <div className="container landing-hero-grid">
            <div>
              <h1 className="landing-title">
                Compare groceries before you shop.
              </h1>
              <p className="hero-lead">
                Compare weekly prices across supermarkets and online stores in
                one spot. Ad-free, no accounts, no hopping between apps.
              </p>
              <div className="landing-hero-actions">
                <button
                  type="button"
                  className="btn-primary"
                  onClick={onStartSaving}
                >
                  Browse daily essentials
                  <span className="material-symbols-outlined">
                    arrow_forward
                  </span>
                </button>
                <span className="landing-updated tabular">
                  <span className="status-dot" aria-hidden="true" />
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
                {PREVIEW_OFFERS.map((row, idx) => (
                  <div
                    key={row.store}
                    ref={(el) => {
                      rowsRef.current[idx] = el;
                    }}
                    className="preview-row"
                  >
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
        </div>
      </section>

      {/* Beat 2: Scroll-drawn 3-step hairline path */}
      <section ref={beat2Ref} className="landing-stage landing-stage--route">
        <div className="landing-stage__pin">
          <div className="container route-layout">
            <div className="route-header">
              <div>
                <p className="hero-eyebrow">How dealr works</p>
                <h2 className="route-title">Three steps to the till.</h2>
              </div>
              <p className="route-readout tabular" aria-live="off">
                Step {JOURNEY_STEPS[activeStep].num} / 03
              </p>
            </div>

            <div className="route-svg-wrap" aria-hidden="true">
              <svg viewBox="0 0 960 120" className="route-svg">
                <g
                  fill="none"
                  stroke="#E4E0D8"
                  strokeWidth="1.5"
                  strokeDasharray="4 6"
                >
                  <path d="M 30 60 C 140 20, 220 20, 330 60" />
                  <path d="M 330 60 C 440 100, 520 100, 630 60" />
                  <path d="M 630 60 C 740 20, 820 20, 930 60" />
                </g>
                <g fill="none" stroke="#1A1918" strokeWidth="1.5">
                  <path
                    ref={(el) => {
                      legRefs.current[0] = el;
                    }}
                    pathLength={1}
                    strokeDasharray="1 1"
                    strokeDashoffset={1}
                    d="M 30 60 C 140 20, 220 20, 330 60"
                  />
                  <path
                    ref={(el) => {
                      legRefs.current[1] = el;
                    }}
                    pathLength={1}
                    strokeDasharray="1 1"
                    strokeDashoffset={1}
                    d="M 330 60 C 440 100, 520 100, 630 60"
                  />
                  <path
                    ref={(el) => {
                      legRefs.current[2] = el;
                    }}
                    pathLength={1}
                    strokeDasharray="1 1"
                    strokeDashoffset={1}
                    d="M 630 60 C 740 20, 820 20, 930 60"
                  />
                </g>
                <g ref={riderRef} transform="translate(30 60)">
                  <circle r="5" fill="#2E5E4E" />
                </g>
              </svg>
            </div>

            <ol className="route-steps">
              {JOURNEY_STEPS.map((step, idx) => (
                <li
                  key={step.num}
                  className={`route-step${
                    idx === activeStep ? " is-active" : ""
                  }`}
                >
                  <span className="route-step__num tabular">{step.num}</span>
                  <h3 className="route-step__title">{step.title}</h3>
                  <p className="route-step__body">{step.body}</p>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </section>

      {/* Beat 3: Closing editorial band + Start saving CTA */}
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
        </div>
      </section>
    </div>
  );
}

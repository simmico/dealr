# Dealr Project Handoff & Context Guide

Use this document to bring any new chat or collaborator up to speed immediately.

## 1. Key Links & Workspace
- **Local workspace:** `c:\Users\USER\Documents\Projects\dealr`
- **GitHub repository:** https://github.com/simmico/dealr (default branch `main`)
- **Live Firebase Hosting URL:** https://abe-beauty-sa.web.app (custom Cloudflare test domain to be attached next)
- **Firebase Console (Dealr):** https://console.firebase.google.com/project/abe-beauty-sa/overview
  - Project ID: `abe-beauty-sa` (100% isolated from the separate Abe Beauty project `abe-beauty-sa-6cc5a`)
  - Web App ID: `1:554349817608:web:a72b0154767e6c0d30c6bd` (`web/.env.local` configured locally, gitignored)
- **One-click Google Colab notebook:** https://colab.research.google.com/github/simmico/dealr/blob/main/colab/weekly_deal_pipeline.ipynb
- **Google Stitch visual design canvas:** https://stitch.google.com/projects/18384962966403296030
- **Locale & currency defaults:** South Africa (`ZAR`, `en-ZA`, weekly schedule in `SAST / UTC+2`)

## 2. Product Concept & Business Model
- **Free, ad-free, no-account South African grocery comparison and shopping list web app.**
- **Browsing flow:**
  1. **3-Beat Scrolltide Landing Page (`/`)**: Unfolding *Full Cream Milk · 2 L* comparison -> scroll-drawn 3-step hairline path -> `Start saving` CTA (plus one-click `Daily essentials` and `This time it's... Back to School` buttons always visible in the top nav).
  2. **Daily Essentials**: Pre-defined South African staples (`contracts/daily_essentials.json`) with prominent search bar (supports brand search like `doritos` -> auto-selects `Doritos` on the `Chips` page), dynamic categories, sort controls, and a `Verified drops` toggle switch.
  3. **Gliding Staple Detail Page (`StapleDetailView.tsx`)**: Live breadcrumb (`Daily essentials > Chips > Doritos`), brand tabs (`All brands`, `Doritos`, `Lay's`, `Simba`, `Woolworths`), option/size tiles (`1 L`, `2 L`, `6 x 1 L`), and store comparison rows right on the page (no compare popup).
  4. **Seasonal Spotlight (`This time it's... <Title>`)**: Admin-controlled via `contracts/active_spotlight.json` (currently `Back to School`, later `Januworry`, `Valentine's Day`, `Easter`, etc.) and populated by its own dedicated scraper (`scrapers/run_spotlight.py`). No public campaign switcher tabs.
  5. **Store-Grouped Shopping List (`ShoppingListModal.tsx`)**: The **only** popup in the app. Saved in `localStorage` (no accounts), automatically grouped by retailer with per-store subtotals, tick-off boxes, quantity steppers, delete, `+ Add more items` in the header, and `Clear list` + `Copy` + `Share` + `Download PDF` in the footer.
- **Monetisation & Purchase-Intent Tracker (`web/src/lib/intentTracker.ts`):**
  - Strictly privacy-safe and anonymous (zero user accounts, zero PII).
  - Fires **only** when a shopper clicks **Download PDF**, **Copy**, or **Share** in `My list` (high-intent signal, zero casual-browsing noise).
  - Writes a validated anonymous intent document to Cloud Firestore `/intent_events`:
    - `action` (`download_pdf` | `copy` | `share`), `stores`, `items[]` (product, size, store, quantity, ZAR price), `estimated_total_zar`, `created_at`
    - **Separate SAST time-slicing fields:** `date_sast` (`YYYY-MM-DD`), `year_month` (`YYYY-MM`), `hour_sast` (`0..23`), `day_of_week` (`Monday..Sunday`).
  - Public clients can only `create` (schema-validated); only Firebase Admin SDK (in Colab) can `read` `/intent_events`.
  - **Why we track separate date, month, and hour fields (B2B Monetisation Strategy):**
    1. **Brand onboarding & listing packages:** FMCG brands (e.g. Clover, Doritos, Simba, Nulaid, Sunlight) can pay to have their product ranges tracked and benchmarked across SA retailers.
    2. **Intent vs. actual till sales:** Brands can compare how many shoppers explicitly exported their product onto a shopping list against actual retail sales for that month (`year_month`).
    3. **Shopping-planning time & ad attribution:** Sorting by `hour_sast` and `day_of_week` reveals when South Africans actually plan their baskets (e.g. 20:00 / 8pm or Thursday payday evenings), letting brands correlate a TV/social ad aired at 8pm with a spike in price-checks and list-adds right afterwards.
    4. **Retailer share per brand:** Shows which store won the basket for a brand that week (e.g. 62% Pick n Pay vs 28% Woolworths) alongside the exact price difference.
    5. **Reporting:** Can be generated on demand in Google Colab (reading `/intent_events` via Admin SDK filtered by `year_month` or brand, exporting CSV/PDF/charts).

## 3. Strict Design System (`DESIGN_RULES.md`)
- **Ink & Warm Paper editorial palette** (built from Stitch Option 1 layout + Aesop/Monocle restraint):
  - Canvas `#F6F4EF`, Card `#FFFFFF`, Primary Ink & CTAs `#1A1918` (hover `#33302E`), Muted Ink `#5E5B55`, Hairline `#E4E0D8`.
  - Semantic accents only: `Lowest` / `Verified drop` in muted green (`#2E5E4E` / `#EBF2EE`), Loyalty cards (`WRewards`, `Xtra Savings`, `Smart Shopper`, `mCard`) in warm amber (`#8A5A19` / `#F7F0E3`).
- **Typography:** `Playfair Display` (editorial headings) + `Plus Jakarta Sans` (UI) + `tabular-nums` on all ZAR prices and counters.
- **Icons:** Google Material Symbols Outlined (weight `250-300`) exclusively.
- **Rules:** Flat `1px` hairlines, zero drop shadows, zero AI gradients or glassmorphism, UK/SA English (`organise`, `colour`, `centre`), zero em-dashes in UI copy or code comments.

## 4. Architecture & Repo Map
- `contracts/`:
  - `daily_essentials.json`: Curated SA staples & search queries (prevents niche deli clutter).
  - `active_spotlight.json`: Single active seasonal spotlight config (`kicker`, `title`, `queries`).
  - `python/models.py` & `ts/index.ts`: Single source of truth Pydantic v2 + TypeScript contracts.
- `scrapers/`:
  - `core/compliance.py`: `RobotsGuard` (`robots.txt` enforcement + polite delays).
  - `core/browser.py`: Playwright headless Chromium fetcher (`en-ZA`, SAST, automatic anti-bot/CAPTCHA skip).
  - `core/base.py` & `adapters/stores.py`: Store adapters + JSON-LD & DOM/attribute extractors.
  - `run_weekly.py`: Weekly CLI (`--browser --essentials contracts/daily_essentials.json`).
  - `run_spotlight.py`: Dedicated seasonal spotlight CLI (`--browser`).
  - `import_csv.py`: Manual/partner CSV specials importer into the exact `PriceSnapshot` contract.
  - `check_stores.py`: Diagnostic tool for `robots.txt` and HTTP reachability.
- `pipeline/`:
  - `matching.py`: Groups staple families, size variants, and multi-brand offers; excludes non-Woolworths house brands while keeping the **Woolworths house-brand exception**; strips expired promos (`promo_valid_until`).
  - `history.py`, `qa.py`, `publish_firestore.py`, `run_local.py`.
- `colab/weekly_deal_pipeline.ipynb`: One-click free-CPU Colab runner (pull from GitHub -> clean/match/QA -> publish to Cloud Firestore via Admin SDK).
- `firestore.rules`, `firestore.indexes.json`, `firebase.json`: Locked-down Firebase configuration.
- `.github/workflows/weekly-scrape.yml`: Automated Mondays `04:00 SAST` (`02:00 UTC`) Playwright run for predefined staples + active spotlight.
- `web/`: Vite + React + TypeScript + Lenis (`Scrolltide` engine) + Firebase SDK + `jsPDF`.

## 5. Live Store Scraping Status (Verified)
- **Woolworths (`woolworths.co.za`):** Working live via Playwright (`article[data-testid='product-card']` with `data-cnstrc-item-id` GTIN, title, price, direct `/prod/_/A-...` URL, studio photos). Collected 96 daily items + 48 Back to School items cleanly.
- **Pick n Pay (`pnp.co.za`):** Working live via Playwright (`ui-product-grid-item`, direct `/p/...` URLs, multi-buy promos, studio photos). Collected 144 daily items + 42 Back to School items cleanly.
- **Walmart SA (`walmart.co.za`):** App-first landing page (no web store yet); publishes official weekly specials PDF (`https://www.massmart.co.za/content/dam/massmart/documents/walmart-sa-stores/walmart-catalogue/leaflet.pdf`). Use `import_csv.py` after extracting specials.
- **Makro (`makro.co.za`):** Presents `"Are you a human?"` anti-bot check. Respected automatically; use `import_csv.py` or partner feed.
- **Checkers (`checkers.co.za`):** Disallows category crawling in `robots.txt`. Respected automatically; use `import_csv.py` or partner feed.
- **Amazon.co.za:** Returns HTTP `503` to non-API crawlers. Use official Amazon PA-API / Creators API or `import_csv.py`.

## 6. Common Local Commands (PowerShell)
```powershell
# Run Python unit tests
pytest -v

# Regenerate local frontend seed catalog from fixtures
python -m pipeline.run_local

# Run live Playwright scrape for predefined staples
python -m scrapers.run_weekly --browser --essentials contracts/daily_essentials.json --stores woolworths,picknpay

# Run live Playwright scrape for active seasonal spotlight (Back to School)
python -m scrapers.run_spotlight --browser --stores woolworths,picknpay

# Import manual/partner CSV specials
python -m scrapers.import_csv path\to\specials.csv

# Run web app locally (http://localhost:5173/)
cd web; npm run dev

# Build web app for production
cd web; npm run build
```

## 7. Firebase Blaze Status & Final Connection Steps
- **Done:**
  - `.firebaserc` linked to `abe-beauty-sa` (Dealr).
  - Firebase Web App created (`1:554349817608:web:a72b0154767e6c0d30c6bd`) and `web/.env.local` written locally.
  - Production frontend built and deployed live to https://abe-beauty-sa.web.app.
- **Remaining (quick Console clicks):**
  1. **Enable Cloud Firestore:** Open https://console.firebase.google.com/project/abe-beauty-sa/firestore -> Create database -> Location: **`africa-south1` (Johannesburg)** -> Production mode. Then run:
     `npx -y firebase-tools@latest deploy --only firestore --project abe-beauty-sa --non-interactive`
  2. **Link Blaze Billing & Budget Alerts:** Ensure `abe-beauty-sa` is linked to your Blaze billing account ($300 credit) with alerts at $5 / $15 / $50.
  3. **Enable Firebase App Check:** In Firebase Console -> App Check -> register `Dealr Web` with reCAPTCHA v3, add site key to `VITE_FIREBASE_APPCHECK_SITE_KEY` in `web/.env.local`, rebuild, and redeploy Hosting.
  4. **Connect Cloudflare Test Domain:** In Firebase Hosting -> Add custom domain -> enter your test domain -> add the 2 DNS records in Cloudflare DNS (set to **DNS only / grey cloud** so SSL verifies cleanly). Next year, add your final domain and 301-redirect the test domain.
  5. **Publish Live Data from Colab:** Download a Firebase Admin SDK service account JSON from Project Settings -> Service Accounts, upload to Colab as `/content/firebase-service-account.json`, and run `weekly_deal_pipeline.ipynb` with `PUBLISH_TO_FIRESTORE = True`.

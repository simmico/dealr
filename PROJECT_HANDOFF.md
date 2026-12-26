# Dealr Project Handoff & Context Guide

Use this document to bring any new chat or collaborator up to speed immediately.

## 1. Key Links & Workspace
- **Local workspace:** `c:\Users\USER\Documents\Projects\dealr`
- **GitHub repository:** https://github.com/simmico/dealr (default branch `main`)
- **Live site URL:** https://dealr.simmico.co.za (custom domain via Cloudflare DNS pointing to Firebase Hosting; fallback https://abe-beauty-sa.web.app)
- **Support email:** dealr@simmico.co.za
- **Firebase Console (Dealr):** https://console.firebase.google.com/project/abe-beauty-sa/overview
  - Project ID: `abe-beauty-sa` (100% isolated from the separate Abe Beauty project `abe-beauty-sa-6cc5a`)
  - Web App ID: `1:554349817608:web:a72b0154767e6c0d30c6bd` (`web/.env.local` configured locally, gitignored)
  - Cloud Firestore: **LIVE** in `africa-south1` (Johannesburg), Production mode, with `firestore.rules` and `firestore.indexes.json` deployed.
  - Firebase Admin SDK key: stored locally outside the repo at `C:\Key\Dealr\abe-beauty-sa-firebase-adminsdk-fbsvc-8bebf1c566.json` (NEVER print, log, or commit) and encrypted in GitHub Actions secret `FIREBASE_SERVICE_ACCOUNT_JSON`.
- **Google Colab & Colab MCP:**
  - Notebook: https://colab.research.google.com/github/simmico/dealr/blob/main/colab/weekly_deal_pipeline.ipynb
  - Runbook: `colab/COLAB_RUNBOOK.md`
  - `colab-mcp` (`googlecolab/colab-mcp`) is installed globally in `C:\Users\USER\.gemini\config\mcp_config.json` via `uvx` so Antigravity can connect directly to the user's Google Colab account (~400 Compute Units).
- **Google Stitch visual design canvas:** https://stitch.google.com/projects/18384962966403296030
- **Locale & currency defaults:** South Africa (`ZAR`, `en-ZA`, `SAST / UTC+2`)

## 2. Product Concept, UX & Business Model
- **Free, ad-free, no-account South African grocery & seasonal stationery comparison + shopping list web app.**
- **Current Browsing Flow & UX Decisions (Locked In):**
  1. **Daily Essentials Home (`/`):** Opens straight into Daily Essentials (`69` curated staples across `8` categories: `Dairy & eggs`, `Bakery`, `Pantry`, `Beverages`, `Lunchbox`, `Frozen`, `Household`, `Personal care`, incl. `Laundry Liquid`, `Surface Cleaner`, `Polony`, `Viennas`, and expanded `White Sugar` across 3 stores and 3 sizes), with a compact editorial hero, sage `Last updated` pill, inverted deep-ink **`This time it's...`** feature card, high-contrast sticky search bar (`1.5px` ink border, explicit placeholder opacity, `Search groceries...`) with SA search synonyms (`toilet roll`, `sta soft`, `handy andy`, `omo liquid`, `oros`, etc.) and hyphen/space normalization, native mobile category dropdown and desktop horizontal tabs, alphabetical (`A -> Z`) ordering, compact 2-column mobile grid, and auto-scroll to filtered results. `/about` holds "How Dealr works".
  2. **Real Browser URL Routing (`web/src/App.tsx`):** Synced via `history.pushState` / `popstate` (`/`, `/groceries/:slug`, `/spotlight`, `/spotlight/:slug`, `/about`) with scroll position restoration on Back.
  3. **Fast Firestore REST Reads & Caching (`web/src/lib/firebaseCatalog.ts`):** Reads live catalog data directly via parallel Firestore REST API `fetch()` (`pageSize=100`, avoiding iOS Safari WebChannel streaming stalls), caches the last live response in `localStorage` for instant repeat renders, auto-retries transient failures, and lazy-loads `firebase/firestore` and `jspdf` strictly on demand (~`284 kB` initial JS bundle, `86 kB` gzip; `jspdf` preloaded when `My list` opens so mobile Share Sheet preserves user activation).
  4. **Gliding Staple Detail Page (`StapleDetailView.tsx`):** Prominent **`Step 1 · Choose brand`** bordered tiles (no `"All brands"` tab; defaults to top brand for apples-to-apples comparisons), consistent **`Step 2 · Choose option`** tiles (shown even for single-option brands), tied-lowest fairness (every store tied at the lowest price receives the `Lowest` badge and primary CTA), mutually exclusive multi-buy CTAs (picking either `Add 3 for R57.00` or `Add 1` disables the sibling and settles into `Promo added to list` or `Added to list` + `View list`), 4 purposeful micro-interactions (`440ms` View Transitions card-to-detail morph, `280ms` `+` -> `check` blur crossfade, `620ms` `My list` springy hop, staged modal focus with `prefers-reduced-motion` support), and desktop `Back to ...` buttons at both top-left and bottom of Compare Stores.
  5. **Seasonal Spotlight (`/spotlight` -> `This time it's... Back to School`):** Admin-controlled via `contracts/active_spotlight.json`. **29 standalone cards** across **5 live stores** (`Waltons`, `Pick n Pay`, `The Crazy Store`, `West Pack Lifestyle`, `Stationery Online`, plus `walmart_sa` enabled for January leaflets; `woolworths` excluded). **`School Stationery Packs`** is pinned first above the A-Z list and features Waltons' exact 3 official `/boxes/` packs (`Grade RR & R Pack` R516.87, `Grade 1-7 Pack` R616.28, `Grade 8-12 Pack` R470.97) with full included item lists and the official Waltons box photo.
  6. **Authentic Multi-Brand `#F6F4EF` Product Imagery (`web/src/lib/productImages.ts`):** All `69` Daily Essentials and `29` Back to School cards (`98` total) use real retailer product silos (up to 3 distinct SA brands side-by-side when available) composited cleanly onto seamless `#F6F4EF` `960x720` (4:3) progressive JPEGs using border-connected BFS flood-fill (preserving interior white packaging opaque on `#F6F4EF` and stripping floating retailer side badges) with zero AI label distortion.
  7. **Store-Grouped Shopping List (`ShoppingListModal.tsx`):** Saved in `localStorage` (no accounts), grouped by retailer with per-store subtotals, quantity steppers, delete, `Clear list` confirmation (`Cancel` / `Yes, clear list`), `Close` (top desktop, bottom mobile), and a balanced 2-button side-by-side export row on both PC and mobile: **`Copy`** (stays **`Copied`** until closed or edited) and **`Share / Download`** (attaches `dealr-shopping-list.pdf` to the native Share Sheet on mobile, or downloads directly on desktop). PDF and copied text follow Option A capitalisation (`Dealr shopping list`, `List created on ...`, no `(ZAR)`, including `https://dealr.simmico.co.za`).
  8. **Firestore-Backed Request Form (`RequestModal.tsx`):** Accessible from the desktop top bar, mobile header, Compare Stores note, empty search, and footer. Saves validated anonymous `store`, `product`, and `theme` requests to the private write-only `/requests` collection (Admin SDK read-only so optional emails are never exposed).
- **Monetisation & Purchase-Intent Tracker (`web/src/lib/intentTracker.ts`):**
  - Strictly privacy-safe and anonymous (zero user accounts, zero PII).
  - Fires **only** when a shopper clicks **Download PDF**, **Copy**, or **Share** in `My list`.
  - Writes validated anonymous intent documents to Cloud Firestore `/intent_events` with separate SAST time-slicing fields (`date_sast`, `year_month`, `hour_sast`, `day_of_week`) for B2B brand reporting in Colab.

## 3. Strict Design System (`DESIGN_RULES.md`)
- **Ink & Warm Paper editorial palette:**
  - Canvas `#F6F4EF`, Card `#FFFFFF`, Primary Ink & CTAs `#1A1918` (hover `#33302E`), Muted Ink `#5E5B55`, Hairline `#E4E0D8`.
  - Semantic accents only: `Lowest` in muted green (`#2E5E4E` / `#EBF2EE`), Loyalty cards (`WRewards`, `Xtra Savings`, `Smart Shopper`, `mCard`) in warm amber (`#8A5A19` / `#F7F0E3`).
- **Typography:** `Playfair Display` (editorial headings) + `Plus Jakarta Sans` (UI) + `tabular-nums` on all ZAR prices and counters.
- **Icons:** Google Material Symbols Outlined (weight `250-300`) exclusively.
- **Rules:** Flat `1px` hairlines, zero drop shadows, zero AI gradients or glassmorphism, UK/SA English (`organise`, `colour`, `centre`), zero em-dashes in UI copy or code comments.

## 4. Data Guardrails & Pipeline Architecture
- `contracts/daily_essentials.json` & `contracts/active_spotlight.json`: Strict rulebook schema enforcing `sources`, `allowed_brands` (canonical `name`, `aliases`, and `partner_feed` hook for future direct brand APIs/CSVs), `match_keywords`, `exclude_keywords`, `allowed_units`, and `min_qty_base` / `max_qty_base`. Any snapshot that cannot match an approved brand is rejected (eliminating `"Other"`).
- `contracts/SEASONAL_PLAYBOOK.md`: Repeatable checklist for launching any new `"This time it's..."` campaign (per-season store selection, proposed products/brands/sizes, partner brand requests, QA checks, and multi-buy rules).
- `scrapers/core/parsing.py`: Parses ZAR prices, weight/volume multipacks, multi-buy deals (`3 for R46`, `2 @ R50.00` via `parse_multibuy_deal`), and stationery sizes (`10/20/30/50 pocket`, `1-4 Quire (96-384 pg)`, `30 cm`, `12/24 pack`).
- `pipeline/normalize.py`: `canonicalize_brand` + `match_allowed_brand` (strict allowlist resolution with longest-alias-first matching), Woolworths house-brand exception, non-Woolworths house-brand exclusion.
- `pipeline/matching.py`: Enforces `in_stock`, `R3-R1500` bounds, 3x median outlier rejection, strict URL-to-store domain validation, per-product `sources` and `allowed_brands`, multi-buy extraction (`multibuy_qty`, `multibuy_total_zar`, `multibuy_unit_zar`), `curated_only`, and `prioritize_seasonal`.
- `pipeline/qa.py`: Flags price/URL anomalies and optional `check_strict_brands=True` checks rejecting missing or `"Other"` brands.
- **Live Web Analytics:** Dedicated Cloudflare Web Analytics site configured for `dealr.simmico.co.za` (cookie-free, zero consent banner needed).
- **Firestore Limits & Safety (`firestore.rules` + `pipeline/run_ci_publish.py`):** `/products` allows bounded `list` queries up to `100` (`MAX_PRODUCTS_LIMIT = 100`); `/requests` and `/intent_events` are strictly write-only for anonymous visitors (zero client reads).
- **Back to School sources** intentionally exclude `woolworths`: `["waltons", "westpack", "crazystore", "stationeryonline", "picknpay", "walmart_sa"]`.
- **Unit & regression tests:** **55 tests passing** (`pytest -v`).
- `pipeline/publish_firestore.py`: Batch writes `/products`, `/campaigns/active`, `/meta/latest`, and automatically deletes stale `/products` documents.
- `pipeline/run_ci_publish.py`: Includes outage guard (`--min-products`), non-template `data/manual/*.csv` auto-import (`data/manual/specials.csv`), and optional `MANUAL_SHEET_CSV_URL` remote Google Sheet sync.
- `.github/workflows/weekly-scrape.yml`: Switched to manual-backup-only (`workflow_dispatch`) per user preference for Colab-first review before publishing.

## 5. Compliant Retailer Coverage & Drive Leaflet Workflow
- **Auto-fetched in Colab (8 compliant retailers, 0 `robots.txt` violations, 0 CAPTCHA bypasses):**
  - **Grocery & Personal Care (4):** `woolworths` (expanded across all 8 Daily Essentials categories), `walmart_sa` (official Massmart `leaflet.pdf`), `spar` (decodes base64 EAN-13 barcodes from CDN image URLs via `SA_GTIN_BRAND_PREFIXES` and parses `Buy Any X for R Y` multi-buys), `dischem` (pure-HTTP Personal Care via clean `/shop-by-department/...` URLs, `Benefit` loyalty).
  - **Stationery / Back to School (4):** `waltons`, `westpack`, `crazystore`, `stationeryonline` (`woolworths` intentionally excluded).
- **Manual weekly Google Drive PDF leaflets (`My Drive/Dealr/leaflets/` via `scrapers/parse_drive_leaflets.py`):**
  - `checkers.pdf` (`Xtra Savings`), `picknpay.pdf` (`Smart Shopper`, also works locally from SA IPs), `makro.pdf` (`mCard`), `spar.pdf` (SPAR flyer includes brand logos stripped from HTML), `clicks.pdf` (`ClubCard`, strictly `personal-care`), `dischem.pdf` (`Benefit`, strictly `personal-care`).
  - Parsed with Gemini (`google-genai`, `gemini-helium` using Colab Secret `GEMINI_API_KEY`) structured JSON output + `pypdf` fallback, supporting `"3 for R46"` and `"3 for 2"` multi-buy deals, then filtered through the exact same `allowed_brands` + `sources` guardrails.
- **Live Cloud Firestore (`abe-beauty-sa`, run `2026-W52-fresh`) currently holds:** **69 Daily Essentials** (`281` sizes, `576` offers: `Pick n Pay: 339`, `Woolworths: 154`, `Dis-Chem: 42`, `Walmart SA: 38`, `SPAR: 3`) + **29 Back to School items** (`107` sizes, `212` offers: `Waltons: 117` incl. 3 official `/boxes/` packs, `Pick n Pay: 72`, `The Crazy Store: 10`, `West Pack Lifestyle: 8`, `Stationery Online: 5`), `Zero QA anomalies detected`.

## 6. Common Commands (PowerShell)
```powershell
# Run Python unit & regression tests (55 tests)
pytest -v

# Run web app locally (http://localhost:5173/)
cd web; npm run dev

# Build web app & deploy Firebase Hosting
cd web; npm run build; cd ..; npx -y firebase-tools@latest deploy --only hosting --project abe-beauty-sa --non-interactive
```

## 7. Remaining Optional Polish
1. Collect weekly Drive PDF leaflets (`checkers.pdf`, `makro.pdf`, `clicks.pdf`) into `My Drive/Dealr/leaflets/` or pursue official retailer/brand feeds from `dealr@simmico.co.za`.
2. Firebase Console optional items: Blaze budget alerts (`$5 / $15 / $50`) and re-enabling Firebase App Check (`reCAPTCHA v3`) once `dealr.simmico.co.za` is added to allowed domains.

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
  1. **3-Beat Scrolltide Landing Page (`/`):** Unfolding *Full Cream Milk · 2 L* comparison -> scroll-drawn 3-step hairline path -> `Start saving` CTA (plus `Daily essentials` and `This time it's... Back to School` buttons always visible in the top nav).
  2. **Real Browser URL Routing (`web/src/App.tsx`):** Synced via `history.pushState` / `popstate` (`/`, `/groceries`, `/groceries/:slug`, `/spotlight`, `/spotlight/:slug`) so PC and mobile browser Back/Forward buttons work natively and links are shareable.
  3. **Daily Essentials (`/groceries`):** 15 curated South African staples across 5 categories (`Dairy & eggs`, `Pantry`, `Lunchbox`, `Beverages`, `Household`). Prominent search bar (supports brand search like `doritos` -> auto-selects `Doritos` on `Chips`) + clean Category tabs only (`Verified drops` toggle, sort buttons, and `R/kg` unit prices were intentionally removed to keep the UI calm and uncluttered).
  4. **Gliding Staple Detail Page (`StapleDetailView.tsx`):** Live breadcrumb (`Daily essentials > Chips > Doritos`), **brand-first tabs** (no `"All brands"` tab; defaults straight to the top brand so every comparison is 100% apples-to-apples with zero duplicate store rows), option/size tiles (`1 L`, `2 L`, `6 x 1 L`, `20 pocket`, `2 Quire (192 pg)`), and store comparison rows showing each store's exact `raw_title` + direct product URL.
  5. **Seasonal Spotlight (`/spotlight` -> `This time it's... Back to School`):** Admin-controlled via `contracts/active_spotlight.json`. **100% school stationery & school gear** (lunchbox foods moved to Daily Essentials -> `Lunchbox`). Strictly **1 card = 1 exact product type** (17 standalone cards: Flip Files, A4 Counter Books, A4 Exam Pads, Colour Pencils, Wax Crayons, HB Pencils, Erasers, Sharpeners, Glue Sticks, Ballpoint Pens, Highlighters, 30 cm Rulers, School Scissors, Maths Geometry Sets, Book Covers, Pencil Cases, School Lunchboxes).
  6. **Cohesive Studio Product Imagery (`web/src/lib/productImages.ts`):** 13 unbranded Ink & Warm Paper (`#F6F4EF`) studio product photos live in `web/public/images/products/` (with fallback to retailer image for the remaining 9 items until generated: Instant Coffee, Cooking Oil, Parboiled Rice, Toilet Paper, A4 Counter Books, Erasers, Sharpeners, Glue Sticks, Lunchbox Biscuits, Lunchbox Yoghurt).
  7. **Store-Grouped Shopping List (`ShoppingListModal.tsx`):** The **only** popup in the app. Saved in `localStorage` (no accounts), grouped by retailer with per-store subtotals, tick-off boxes, quantity steppers, delete, `+ Add more items`, `Clear list`, `Copy`, `Share`, and `Download PDF`.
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
- Back to School sources intentionally exclude `woolworths`: `["waltons", "westpack", "crazystore", "stationeryonline"]`.
- `pipeline/publish_firestore.py`: Batch writes `/products`, `/campaigns/active`, `/meta/latest`, and automatically deletes stale `/products` documents.
- `pipeline/run_ci_publish.py`: Includes outage guard (`--min-products`), non-template `data/manual/*.csv` auto-import (`data/manual/specials.csv`), and optional `MANUAL_SHEET_CSV_URL` remote Google Sheet sync.
- `.github/workflows/weekly-scrape.yml`: Switched to manual-backup-only (`workflow_dispatch`) per user preference for Colab-first review before publishing.
- `tests/`: **44 unit & regression tests passing** (`pytest -v`).

## 5. Compliant Retailer Coverage & Drive Leaflet Workflow
- **Auto-fetched in Colab (8 compliant retailers, 0 `robots.txt` violations, 0 CAPTCHA bypasses):**
  - **Grocery & Personal Care (4):** `woolworths` (expanded across all 8 Daily Essentials categories), `walmart_sa` (official Massmart `leaflet.pdf`), `spar` (decodes base64 EAN-13 barcodes from CDN image URLs via `SA_GTIN_BRAND_PREFIXES` and parses `Buy Any X for R Y` multi-buys), `dischem` (pure-HTTP Personal Care via clean `/shop-by-department/...` URLs, `Benefit` loyalty).
  - **Stationery / Back to School (4):** `waltons`, `westpack`, `crazystore`, `stationeryonline` (`woolworths` intentionally excluded).
- **Manual weekly Google Drive PDF leaflets (`My Drive/Dealr/leaflets/` via `scrapers/parse_drive_leaflets.py`):**
  - `checkers.pdf` (`Xtra Savings`), `picknpay.pdf` (`Smart Shopper`, also works locally from SA IPs), `makro.pdf` (`mCard`), `spar.pdf` (SPAR flyer includes brand logos stripped from HTML), `clicks.pdf` (`ClubCard`, strictly `personal-care`), `dischem.pdf` (`Benefit`, strictly `personal-care`).
  - Parsed with Gemini (`google-genai`, `gemini-helium` using Colab Secret `GEMINI_API_KEY`) structured JSON output + `pypdf` fallback, supporting `"3 for R46"` and `"3 for 2"` multi-buy deals, then filtered through the exact same `allowed_brands` + `sources` guardrails.
- **Live Cloud Firestore (`abe-beauty-sa`) currently holds:** 41 Daily Essentials (133 sizes, 268 offers) + 16 Back to School stationery cards (47 sizes, 78 offers), `Zero QA anomalies detected`. (`Shampoo & Conditioner` added as staple #42 for the next pipeline run.)

## 6. Common Commands (PowerShell)
```powershell
# Run Python unit & regression tests (44 tests)
pytest -v

# Run web app locally (http://localhost:5173/)
cd web; npm run dev

# Build web app & deploy Firebase Hosting
cd web; npm run build; cd ..; npx -y firebase-tools@latest deploy --only hosting --project abe-beauty-sa --non-interactive
```

## 7. Remaining Optional Polish
1. Commit & push the latest Teamwork parsers/adapters/tests on `main` to `simmico/dealr`.
2. Generate the remaining 9 matching `#F6F4EF` studio product images (`instant-coffee`, `cooking-oil`, `parboiled-rice`, `toilet-paper`, `a4-counter-books`, `erasers`, `sharpeners`, `glue-sticks`, `lunchbox-biscuits`, `lunchbox-yoghurt`) and add them to `web/src/lib/productImages.ts`.
3. Firebase Console optional items: Blaze budget alerts (`$5 / $15 / $50`), Firebase App Check (`reCAPTCHA v3`), and Cloudflare custom test domain (`DNS only / grey cloud`).

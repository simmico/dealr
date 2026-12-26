# Dealr Google Colab Runbook

Use this guide whenever you run the Dealr scraping, cleaning, QA, and Cloud Firestore publishing pipeline in Google Colab (using Google's free cloud CPU/RAM instead of your local machine).

## 1. Direct Colab Link
- **Open the notebook in one click:**
  https://colab.research.google.com/github/simmico/dealr/blob/main/colab/weekly_deal_pipeline.ipynb
- **GitHub repo:** https://github.com/simmico/dealr (`main`)
- **Live web app:** https://dealr.simmico.co.za (fallback: https://abe-beauty-sa.web.app)
- **Firebase Console (`abe-beauty-sa`):** https://console.firebase.google.com/project/abe-beauty-sa/overview

---

## 2. One-Time Setup (Before Your First Live Publish)
1. **Enable Cloud Firestore** on `abe-beauty-sa`:
   - Open https://console.firebase.google.com/project/abe-beauty-sa/firestore
   - Click **Create database** -> Location: **`africa-south1` (Johannesburg)** -> **Production mode**.
   - Deploy the locked-down rules once from your local terminal:
     ```powershell
     npx -y firebase-tools@latest deploy --only firestore --project abe-beauty-sa --non-interactive
     ```
2. **Download your Firebase Admin SDK key** (only needed when publishing to Firestore):
   - Firebase Console -> **Project Settings** -> **Service Accounts** -> **Generate new private key**.
   - Keep this JSON file private (never commit it to GitHub).
   - When you want to publish from Colab, open the **Files** sidebar (folder icon on the left in Colab) and upload it as:
     `/content/firebase-service-account.json`

---

## 3. Do I Run Cells in Order or All at Once?
- **Cells depend on each other in order (`1 -> 2 -> 3 -> 4 -> 5 -> 6`)**, because Cell 1 sets the variables, Cell 2 clones the repo and installs dependencies, Cell 3 scrapes the data, Cell 4 cleans and runs QA, Cell 5 previews matches, and Cell 6 publishes to Firestore.
- **You can safely click `Runtime -> Run all` right from the start** as long as `PUBLISH_TO_FIRESTORE` is **unticked (`False`)** in Cell 1:
  - Cells 1 to 5 will run automatically in order.
  - Cell 6 will print `"Dry run complete. Toggle PUBLISH_TO_FIRESTORE = True to write to Cloud Firestore."` and will **not** write anything to your live database.
- **When you are happy with the QA output in Cells 4 and 5:**
  1. Upload `/content/firebase-service-account.json` to Colab's Files sidebar (if not already uploaded).
  2. Tick `PUBLISH_TO_FIRESTORE = True` in Cell 1 and **re-run Cell 1 only** (so the variable updates).
  3. **Run Cell 6 only** to publish straight to Cloud Firestore. (You do not need to re-run Cells 2-5.)

---

## 4. Cell 1 Settings Explained
| Setting | What it does | Recommended value |
| --- | --- | --- |
| `GITHUB_REPO_URL` | Repo Colab clones/pulls from | `https://github.com/simmico/dealr.git` |
| `RUN_ID` | Weekly run label (ISO week, e.g. `2026-W52`) | Current year + week |
| `RUN_LIVE_SCRAPE` | Installs Playwright Chromium on Colab and runs live scrapes | Tick `True` for live scrape |
| `SCRAPE_STORES` | Comma-separated stores for Playwright | `woolworths,picknpay` |
| `SCRAPE_DAILY_ESSENTIALS` | Scrapes `contracts/daily_essentials.json` | Tick `True` |
| `SCRAPE_ACTIVE_SPOTLIGHT` | Scrapes `contracts/active_spotlight.json` | Tick `True` |
| `MANUAL_CSV_PATH` | Optional path to uploaded CSV (Checkers, Makro, Walmart SA, Amazon.co.za) | Leave blank or `/content/specials.csv` |
| `USE_SAMPLE_FIXTURES` | Offline demo data (automatically ignored when `RUN_LIVE_SCRAPE` is ticked) | Leave `False` for live runs |
| `PUBLISH_TO_FIRESTORE` | Writes cleaned products + active spotlight to Cloud Firestore | Keep `False` until QA looks clean |
| `SERVICE_ACCOUNT_PATH` | Path to uploaded Firebase Admin SDK JSON in Colab | `/content/firebase-service-account.json` |

---

## 5. Google Drive Leaflet PDF Workflow (Non-Scraping Stores)
Because `Checkers`, `Makro`, `Clicks`, `Dis-Chem`, and overseas-blocked `Pick n Pay` cannot be scraped reliably from Colab:

1. Create a folder in your Google Drive at: **`My Drive/Dealr/leaflets/`**
2. Each week, drop any available retailer PDFs into that folder using these filenames (dated variants like `checkers_dec.pdf`, `pnp_specials.pdf`, or `dis-chem_flyer.pdf` are also matched automatically):
   - **`checkers.pdf`** (`Xtra Savings`)
   - **`picknpay.pdf`** (`Smart Shopper`) *(or run `picknpay` locally from SA)*
   - **`makro.pdf`** (`mCard`)
   - **`spar.pdf`** (SPAR flyer PDF includes brand logos missing from SPAR's HTML text)
   - **`clicks.pdf`** (`ClubCard`, strictly **Personal care**)
   - **`dischem.pdf`** (`Benefit`, strictly **Personal care**)
3. Add **`GEMINI_API_KEY`** in Colab's **Secrets** sidebar (key icon on the left) so graphic-heavy supermarket and pharmacy flyers are parsed accurately via `google-genai` (`gemini-helium`) structured JSON output. (Without a key, `scrapers/parse_drive_leaflets.py` falls back to `pypdf` text extraction.)
4. When Cell 3 runs, it mounts Google Drive, prints a clear checklist showing **auto-fetched stores** (`Woolworths`, `SPAR`, `Walmart SA leaflet`, `Dis-Chem` for Personal Care, `Waltons`, `West Pack Lifestyle`, `The Crazy Store`, `Stationery Online`), **`[FOUND]`** PDFs, and **`[MISSING]`** PDFs so you know exactly which flyers to grab.
5. Every parsed deal flows through our strict `allowed_brands`, `sources`, `exclude_keywords`, `"3 for R46"` / `"3 for 2"` multi-buy parser, and `check_strict_brands=True` QA gate before merging into Cloud Firestore.

*(Optional manual CSV override: you can still set `MANUAL_CSV_PATH` in Cell 1 using `data/manual/back_to_school_template.csv` as the column reference.)*

---

## 6. How to Launch a New `"This time it's..."` Seasonal Spotlight
Follow **`contracts/SEASONAL_PLAYBOOK.md`** for the full checklist (including per-season store selection, strict `allowed_brands` allowlists, future `partner_feed` hooks, and multi-buy deal rules).

When you want to switch from **Back to School** to a new seasonal theme (for example **Januworry**, **Valentine's Day**, **Easter**, **Winter Warmers**, **Heritage Day / Braai**, or **Black Friday**):

1. **Choose the stores and edit `contracts/active_spotlight.json`** in your repo (or directly on GitHub):
   - **`sources`**: Exact retailer IDs to scrape for this season (e.g. Back to School uses `["waltons", "westpack", "crazystore", "stationeryonline", "picknpay", "walmart_sa"]` with `woolworths` intentionally excluded; Waltons General Grade Packs `/grade-packs` pin first as `school-stationery-packs`).
   - **`slug`**: URL-safe identifier, e.g. `"easter"` or `"valentines-day"` (this also names the snapshot file `spotlight_<slug>.jsonl`).
   - **`kicker`**: Always `"This time it's..."` (shown in the top nav and hero).
   - **`title`**: Short display title, e.g. `"Easter"` or `"Valentine's Day"`.
   - **`subtitle`** and **`editorial_note`**: Short UK/SA English summary (no em-dashes).
   - **`queries`**: The exact search terms Playwright will type into Woolworths and Pick n Pay (aim for 10 to 15 focused South African product queries).
   - **`curated_families`**: The clean product cards shown on the spotlight page. Each entry has:
     - `slug`: unique id (e.g. `"hot-cross-buns"`)
     - `title`: clean card title (e.g. `"Hot Cross Buns"`)
     - `category`: use `"seasonal"` for hero seasonal items so they automatically appear **first at the top** of the page (and `"pantry"`, `"beverages"`, `"dairy-eggs"`, `"bakery"`, etc. for supporting food/drink items)
     - `match_keywords`: lowercase keywords that match retailer product titles into that card.
   - **`updated_at`**: Current SAST timestamp (e.g. `"2027-03-15T08:00:00+02:00"`).

   Example snippet for Easter:
   ```json
   {
     "slug": "easter",
     "kicker": "This time it's...",
     "title": "Easter",
     "subtitle": "Hot cross buns, Easter eggs, chocolate bunnies, and family lunch essentials compared across stores.",
     "editorial_note": "Easter eggs, hot cross buns, and long-weekend table favourites compared across South African retailers.",
     "queries": [
       "hot cross buns 6 pack",
       "beacon marshmallow easter eggs",
       "lindt gold bunny 100g",
       "cadbury hollow easter egg"
     ],
     "curated_families": [
       {
         "slug": "hot-cross-buns",
         "title": "Hot Cross Buns",
         "category": "seasonal",
         "match_keywords": ["hot cross bun"]
       },
       {
         "slug": "easter-eggs-bunnies",
         "title": "Easter Eggs & Bunnies",
         "category": "seasonal",
         "match_keywords": ["easter egg", "marshmallow egg", "gold bunny", "hollow egg"]
       }
     ],
     "updated_at": "2027-03-15T08:00:00+02:00"
   }
   ```

2. **Commit and push `contracts/active_spotlight.json` to `main` on `simmico/dealr`.**
3. **Run the Colab notebook:**
   - Cell 2 pulls your updated `active_spotlight.json`.
   - Cell 3 scrapes the new `queries` into `data/snapshots/spotlight_<slug>.jsonl`.
   - Cell 4 filters out unrelated search fallbacks, groups items into your `curated_families` with `"seasonal"` items first, and verifies all URLs are direct product pages.
   - Cell 6 publishes the new spotlight to Cloud Firestore (`/campaigns/active`).
4. **Live site updates automatically:** Once Firestore is active, https://dealr.simmico.co.za reads `/campaigns/active` directly via the Firestore REST API (up to `MAX_PRODUCTS_LIMIT = 100` for Daily Essentials), so the nav button (`This time it's... Easter`), hero heading, and cards update immediately without rebuilding or redeploying Hosting.

---

## 7. Quick QA Checklist Before Publishing (Cell 4 & Cell 5)
- **Zero anomalies & strict brands:** Check that Cell 4 prints `Zero anomalies detected.` (no >75% fake discounts, no R0/R1 glitches, no missing or `"Other"` brands, and no non-direct search URLs).
- **Both stores represented:** Confirm `Pick n Pay` and `Woolworths` both show offers in Cell 4. (If a store returned `0` offers due to a temporary Colab cloud-IP block, re-run Cell 3 once or run via GitHub Actions.)
- **Top spotlight cards look right:** Confirm Cell 5 shows your main seasonal items first and cross-store matches look accurate before running Cell 6.

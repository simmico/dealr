# Dealr Seasonal & Brand Guardrail Playbook

Use this playbook every time you launch a new `"This time it's..."` rotating spotlight or add/update products and brands in `contracts/daily_essentials.json` or `contracts/active_spotlight.json`.

The core rule is simple: **never scrape loosely and hope it matches.** Every product defines its exact `allowed_brands`, `allowed_units` / pack bounds, and `sources` before a single scrape runs.

---

## 1. Strict Rulebook Schema
Every entry in `contracts/daily_essentials.json` and `curated_families` inside `contracts/active_spotlight.json` follows the same structure:

```json
{
  "slug": "chips",
  "title": "Chips",
  "category": "pantry",
  "sources": ["woolworths", "walmart_sa", "spar", "picknpay", "checkers", "makro"],
  "allowed_brands": [
    { "name": "Simba", "aliases": ["simba", "nik naks", "niknaks"], "partner_feed": null },
    { "name": "Doritos", "aliases": ["doritos"], "partner_feed": null }
  ],
  "queries": ["simba chips 120g", "doritos 145g"],
  "match_keywords": ["simba", "doritos", "potato chips", "corn chips"],
  "exclude_keywords": ["frozen", "fries", "slap chips", "dip", "salsa"],
  "allowed_units": ["g"],
  "min_qty_base": 80,
  "max_qty_base": 300
}
```

### Guardrail Rules (Enforced in `pipeline/matching.py`)
1. **No `"Other"` bucket:** If a curated rule defines `allowed_brands`, any snapshot whose brand cannot be resolved to one of those exact entries (via `name` or `aliases`) is **rejected**.
2. **Per-product `sources`:** A snapshot is only accepted if `snap.store_id` is listed in that product's `sources`. This keeps non-fitting retailers out (for example, `woolworths` is excluded from Back to School).
3. **Assorted flavours roll up automatically:** Offers are keyed by `(store_id, canonical_brand)` within each `(product, pack_size)`. Flavours such as Simba Creamy Cheese and Simba Smoked Beef roll up cleanly under `Simba`.
4. **Future direct brand APIs (`partner_feed`):** Each brand entry includes `"partner_feed": null`. When a brand partner gives Dealr a direct API, RSS/JSON feed, or recurring CSV, populate `partner_feed` with the feed identifier without rewriting the matching pipeline.
5. **Single national price model:** Dealr compares standard national/online prices without a multi-region switcher. Retailers link out directly so shoppers confirm final in-store prices.

---

## 2. Launching a New `"This time it's..."` Season
When switching campaigns (for example **Valentine's Day**, **Easter**, **Winter Warmers**, **Heritage Day / Braai**, **Black Friday**, or **Back to School**):

1. **Choose the stores for this season**
   - Pick only the retailers that genuinely stock this campaign (e.g. Back to School uses `waltons`, `westpack`, `crazystore`, `stationeryonline`, `picknpay`, `walmart_sa`; `woolworths` is intentionally excluded from Back to School; Easter uses `woolworths`, `walmart_sa`, `spar`, `picknpay`, `checkers`, `makro`).
   - Record the chosen list in `active_spotlight.json` under top-level `"sources"` and on every item in `"curated_families"`.
2. **Propose the seasonal product list before editing**
   - List 10 to 20 focused standalone cards (`1 card = 1 exact product type`).
   - For each card, define:
     - Clean UK/SA English title (zero em-dashes)
     - Canonical South African `allowed_brands` (plus spelling aliases)
     - Expected `allowed_units` and size bounds (`min_qty_base` / `max_qty_base`)
     - Tight `match_keywords` and `exclude_keywords` (to block cross-category junk)
     - Focused retailer search `queries`
3. **Check partner brand requests**
   - Add any sponsored or requested brands (or their `partner_feed` keys) directly to the relevant product's `allowed_brands`.
4. **User approval gate**
   - Review and approve the proposed stores, items, and brands before writing `contracts/active_spotlight.json`.
5. **Scrape & run strict QA**
   - Update `SPOTLIGHT_STORES` in Colab (`colab/weekly_deal_pipeline.ipynb`) to match the campaign's `sources`.
   - Run `generate_qa_report(..., check_strict_brands=True)`. Refuse to publish if any offer has a missing brand, `"Other"`, invalid URL, or suspicious price anomaly.
6. **Publish**
   - Commit the updated `contracts/active_spotlight.json` to `main`, run the Colab notebook, and publish to Cloud Firestore (`/campaigns/active`). The live site updates automatically.

---

## 3. Multi-buy Specials (`3 for R46`, `2 for R50`, `3 for 2`)
Retailers frequently advertise assorted multi-buy bundles alongside single-unit prices (for example, `R22.99 each` or `3 for R46.00`, and pharmacy flyers like Clicks/Dis-Chem advertise `3 for 2`).

- **Parsing (`scrapers/core/parsing.py`):** `parse_multibuy_deal()` extracts `(multibuy_qty, multibuy_total_zar, multibuy_unit_zar)` from strings like `"3 for R46"`, `"Buy Any 2 for R 40.00"`, `"Buy 2 for R50.00"`, `"3 @ R46"`, and `"3 for 2"` (calculating `2 * single_price` when `single_price_zar` is provided).
- **SPAR barcode-prefix brand detection (`scrapers/adapters/stores.py`):** Because `spar.co.za/national-specials` omits brand names from card text, `SparAdapter` decodes the embedded 13-digit EAN-13 barcode from each card's CDN image URL, maps verified SA GS1 prefixes (`SA_GTIN_BRAND_PREFIXES`) to canonical brands (`Simba`, `Sunlight`, `Bakers`, `Parmalat`, `Liqui-Fruit`, `Stork`, etc.; `6001008` maps to `SPAR` so house-brand rules exclude it cleanly), and parses `Buy Any X for R Y` labels alongside normal single prices.
- **Pipeline rule (`pipeline/matching.py`):** Multi-buy fields are attached only when `multibuy_qty >= 2`, `multibuy_total_zar > 0`, and `multibuy_unit_zar < effective_price_zar`.
- **Manual weekly leaflet PDFs (`scrapers/parse_drive_leaflets.py`):** For anti-bot-gated stores, drop PDFs into Google Drive `My Drive/Dealr/leaflets/` (`checkers.pdf`, `picknpay.pdf`, `makro.pdf`, `clicks.pdf`, `dischem.pdf`). Clicks (`ClubCard`) and Dis-Chem (`Benefit`) are strictly scoped to `personal-care` items (`toothpaste`, `bath-soap`, `body-wash`, `body-lotion`, `deodorant-roll-on`, `shampoo`, `conditioner`, `sanitary-pads`, `tissues`, `nappies`, `wet-wipes`).
- **UI rule (Option B):**
  - The store row keeps the single-unit price visible (`R22.99`) and adds a clear deal tag (`Deal: 3 for R46.00 · R15.33 each`).
  - Shoppers choose between **`Add 1 (R22.99)`** (single-unit line in `My list`) and **`Add 3 for R46.00`** (bundle line in `My list`, where `+ / -` increments whole bundles so totals always stay accurate).

---

## 4. Onboarding a Requested Product or Brand
When a shopper or brand emails Dealr via the `"Want to see something specific?"` CTA:
1. Check whether the product already exists in `contracts/daily_essentials.json`.
2. If it exists, append the brand (`name`, `aliases`, `partner_feed`) and a targeted query to that item.
3. If it is a new staple, add a complete rulebook entry following Section 1, check image fallback (`web/src/lib/productImages.ts`), add any new brand aliases to `KNOWN_BRANDS` in `pipeline/normalize.py`, run `pytest -v`, and re-run the scrape + publish pipeline.

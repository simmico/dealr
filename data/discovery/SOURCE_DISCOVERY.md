# Dealr Compliant Source Discovery Report

- **Generated at (SAST):** 2026-12-25T02:47:48+02:00
- **User-Agent:** `DealrPriceBot/0.1 (+https://dealr.co.za/about)`
- **Retailers checked:** 18 (Included: 7, Skipped: 11)

## Summary Table

| Retailer | Group | Scope | Primary `robots.txt` | Decision | PDFs / Endpoints | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Checkers (`checkers`) | grocery | grocery | 403 (HTTP 403 (disallow_all fail-closed)) | **SKIPPED** | 0 PDFs, 0 endpoints | robots.txt fail-closed/disallow_all (HTTP 403 (disallow_all fail-closed)) |
| Shoprite (`shoprite`) | grocery | grocery | 403 (HTTP 403 (disallow_all fail-closed)) | **SKIPPED** | 0 PDFs, 0 endpoints | robots.txt fail-closed/disallow_all (HTTP 403 (disallow_all fail-closed)) |
| Makro (`makro`) | grocery | general_with_stationery | 200 (HTTP 200 OK) | **SKIPPED** | 0 PDFs, 0 endpoints | No allowed URL returned HTTP 200 |
| Game (`game`) | grocery | general_with_stationery | 200 (HTTP 200 OK) | **SKIPPED** | 0 PDFs, 0 endpoints | Anti-bot/CAPTCHA gate detected (redirect:/blocked) |
| Spar (`spar`) | grocery | grocery | 200 (HTTP 200 OK) | **INCLUDED** | 0 PDFs, 0 endpoints | Verified compliant web/JSON-LD/JSON product data |
| Woolworths (`woolworths`) | grocery | general_with_stationery | 200 (HTTP 200 OK) | **INCLUDED** | 0 PDFs, 0 endpoints | Verified compliant web/JSON-LD/JSON product data |
| Pick n Pay (`picknpay`) | grocery | general_with_stationery | 503 (HTTP 503 (disallow_all fail-closed)) | **SKIPPED** | 0 PDFs, 0 endpoints | robots.txt fail-closed/disallow_all (HTTP 503 (disallow_all fail-closed)) |
| Walmart SA (`walmart_sa`) | grocery | general_with_stationery | 200 (HTTP 200 OK) | **INCLUDED** | 3 PDFs, 0 endpoints | Verified 3 extractable PDF(s) + compliant web/JSON-LD/JSON product data |
| PNA (`pna`) | stationery | stationery | 403 (HTTP 403 (disallow_all fail-closed)) | **SKIPPED** | 0 PDFs, 0 endpoints | robots.txt fail-closed/disallow_all (HTTP 403 (disallow_all fail-closed)) |
| Waltons (`waltons`) | stationery | stationery | 200 (HTTP 200 OK) | **INCLUDED** | 0 PDFs, 10 endpoints | Verified compliant web/JSON-LD/JSON product data |
| CNA (`cna`) | stationery | stationery | None (TooManyRedirects: Exceeded maximum allowed redirects.) | **SKIPPED** | 0 PDFs, 0 endpoints | robots.txt fail-closed/disallow_all (TooManyRedirects: Exceeded maximum allowed redirects.) |
| Office National (`officenational`) | stationery | stationery | 403 (HTTP 403 (disallow_all fail-closed)) | **SKIPPED** | 0 PDFs, 0 endpoints | robots.txt fail-closed/disallow_all (HTTP 403 (disallow_all fail-closed)) |
| The Crazy Store (`crazystore`) | stationery | general_with_stationery | 200 (HTTP 200 OK) | **INCLUDED** | 0 PDFs, 10 endpoints | Verified compliant web/JSON-LD/JSON product data |
| West Pack Lifestyle (`westpack`) | stationery | general_with_stationery | 200 (HTTP 200 OK) | **INCLUDED** | 0 PDFs, 0 endpoints | Verified compliant web/JSON-LD/JSON product data |
| Bargain Books (`bargainbooks`) | stationery | general_with_stationery | 200 (HTTP 200 OK) | **SKIPPED** | 0 PDFs, 0 endpoints | HTTP error statuses from Colab: [403] |
| Stationery Online (`stationeryonline`) | stationery | stationery | 200 (HTTP 200 OK) | **INCLUDED** | 0 PDFs, 11 endpoints | Verified compliant web/JSON-LD/JSON product data |
| Takealot (`takealot`) | stationery | general_with_stationery | 200 (HTTP 200 OK) | **SKIPPED** | 0 PDFs, 0 endpoints | HTTP 200 reached on allowed pages, but no extractable ZAR product listings or PDFs found |
| Amazon.co.za (`amazon_za`) | stationery | general_with_stationery | 200 (HTTP 200 OK) | **SKIPPED** | 0 PDFs, 0 endpoints | HTTP error statuses from Colab: [503] |

## Retailer Probe Details

### Checkers (`checkers`) — SKIPPED
- **Group / Scope:** grocery / grocery
- **Origins:** https://www.checkers.co.za, https://www.sixty60.co.za
- **robots.txt (`https://www.checkers.co.za/robots.txt`):** status=403 | reason=HTTP 403 (disallow_all fail-closed) | sitemaps=0
- **robots.txt (`https://www.sixty60.co.za/robots.txt`):** status=403 | reason=HTTP 403 (disallow_all fail-closed) | sitemaps=0
- **Decision Reason:** robots.txt fail-closed/disallow_all (HTTP 403 (disallow_all fail-closed))
- **Probed URLs:**
  - `https://www.checkers.co.za/c-2256/All-Departments/Food/Milk-Butter-and-Eggs` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/specials` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/catalogues` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/catalogue` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/brochures` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/brochure` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/leaflets` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/promotions` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/stationery` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/back-to-school` -> status=None | robots_disallowed
  - `https://www.checkers.co.za/sitemap.xml` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/specials` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/catalogues` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/catalogue` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/brochures` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/brochure` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/leaflets` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/promotions` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/stationery` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/back-to-school` -> status=None | robots_disallowed
  - `https://www.sixty60.co.za/sitemap.xml` -> status=None | robots_disallowed

### Shoprite (`shoprite`) — SKIPPED
- **Group / Scope:** grocery / grocery
- **Origins:** https://www.shoprite.co.za
- **robots.txt (`https://www.shoprite.co.za/robots.txt`):** status=403 | reason=HTTP 403 (disallow_all fail-closed) | sitemaps=0
- **Decision Reason:** robots.txt fail-closed/disallow_all (HTTP 403 (disallow_all fail-closed))
- **Probed URLs:**
  - `https://www.shoprite.co.za/c-2256/All-Departments` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/specials` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/catalogues` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/catalogue` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/brochures` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/brochure` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/leaflets` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/promotions` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/stationery` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/back-to-school` -> status=None | robots_disallowed
  - `https://www.shoprite.co.za/sitemap.xml` -> status=None | robots_disallowed

### Makro (`makro`) — SKIPPED
- **Group / Scope:** grocery / general_with_stationery
- **Origins:** https://www.makro.co.za
- **robots.txt (`https://www.makro.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=31
- **Decision Reason:** No allowed URL returned HTTP 200
- **Probed URLs:**
  - `https://www.makro.co.za/food-beverages/c/f` -> status=404 | http_404
  - `https://www.makro.co.za/stationery-office/c/so` -> status=404 | http_404
  - `https://www.makro.co.za/` -> status=200 | redirect_disallowed, anti_bot=redirect:/blocked
  - `https://www.makro.co.za/specials` -> status=None | anti_bot=None
  - `https://www.makro.co.za/catalogues` -> status=None | anti_bot=None
  - `https://www.makro.co.za/catalogue` -> status=None | anti_bot=None
  - `https://www.makro.co.za/brochures` -> status=None | anti_bot=None
  - `https://www.makro.co.za/brochure` -> status=None | anti_bot=None
  - `https://www.makro.co.za/leaflets` -> status=None | anti_bot=None
  - `https://www.makro.co.za/promotions` -> status=None | anti_bot=None
  - `https://www.makro.co.za/stationery` -> status=None | anti_bot=None
  - `https://www.makro.co.za/back-to-school` -> status=None | anti_bot=None
  - `https://www.makro.co.za/sitemap.xml` -> status=None | anti_bot=None
  - `https://www.makro.co.za/sitemap_s_store-browse.xml.gz` -> status=None | anti_bot=None
  - `https://www.makro.co.za/sitemap_o_top_view-browse.xml.gz` -> status=None | anti_bot=None

### Game (`game`) — SKIPPED
- **Group / Scope:** grocery / general_with_stationery
- **Origins:** https://www.game.co.za
- **robots.txt (`https://www.game.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=16
- **Decision Reason:** Anti-bot/CAPTCHA gate detected (redirect:/blocked)
- **Probed URLs:**
  - `https://www.game.co.za/l/promotions` -> status=200 | anti_bot=redirect:/blocked
  - `https://www.game.co.za/` -> status=None | anti_bot=None
  - `https://www.game.co.za/specials` -> status=None | anti_bot=None
  - `https://www.game.co.za/catalogues` -> status=None | anti_bot=None
  - `https://www.game.co.za/catalogue` -> status=None | anti_bot=None
  - `https://www.game.co.za/brochures` -> status=None | anti_bot=None
  - `https://www.game.co.za/brochure` -> status=None | anti_bot=None
  - `https://www.game.co.za/leaflets` -> status=None | anti_bot=None
  - `https://www.game.co.za/promotions` -> status=None | anti_bot=None
  - `https://www.game.co.za/stationery` -> status=None | anti_bot=None
  - `https://www.game.co.za/back-to-school` -> status=None | anti_bot=None
  - `https://www.game.co.za/sitemap.xml` -> status=None | anti_bot=None
  - `https://www.game.co.za/game-automotive-sitemap.xml` -> status=None | anti_bot=None
  - `https://www.game.co.za/game-baby-sitemap.xml` -> status=None | anti_bot=None

### Spar (`spar`) — INCLUDED
- **Group / Scope:** grocery / grocery
- **Origins:** https://www.spar.co.za
- **robots.txt (`https://www.spar.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=1
- **Decision Reason:** Verified compliant web/JSON-LD/JSON product data
- **Probed URLs:**
  - `https://www.spar.co.za/national-specials` -> status=200 | zar_prices=21
  - `https://www.spar.co.za/region-and-national-specials` -> status=200 | zar_prices=21
  - `https://www.spar.co.za/regional-specials/NR` -> status=200 | zar_prices=21
  - `https://www.spar.co.za/` -> status=200 | zar_prices=22
  - `https://www.spar.co.za/specials` -> status=404 | http_404
  - `https://www.spar.co.za/catalogues` -> status=404 | http_404
  - `https://www.spar.co.za/catalogue` -> status=404 | http_404
  - `https://www.spar.co.za/brochures` -> status=404 | http_404
  - `https://www.spar.co.za/brochure` -> status=404 | http_404
  - `https://www.spar.co.za/leaflets` -> status=404 | http_404
  - `https://www.spar.co.za/promotions` -> status=404 | http_404
  - `https://www.spar.co.za/stationery` -> status=404 | http_404
  - `https://www.spar.co.za/back-to-school` -> status=404 | http_404
  - `https://www.spar.co.za/sitemap.xml` -> status=200 | sitemap_locs=2

### Woolworths (`woolworths`) — INCLUDED
- **Group / Scope:** grocery / general_with_stationery
- **Origins:** https://www.woolworths.co.za
- **robots.txt (`https://www.woolworths.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=1
- **Decision Reason:** Verified compliant web/JSON-LD/JSON product data
- **Coverage Signals:** butter
- **Probed URLs:**
  - `https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs/butter-margarine/butter-spreads` -> status=200 | browser=rendered_200(ld=0,dom=24,zar=24)
  - `https://www.woolworths.co.za/browse/food-south-africa/milk-dairy-eggs` -> status=200 | browser=rendered_200(ld=0,dom=24,zar=24)
  - `https://www.woolworths.co.za/browse/food-south-africa/pantry` -> status=200 | browser=rendered_200(ld=0,dom=24,zar=24)
  - `https://www.woolworths.co.za/browse/food-south-africa/beverages-juices` -> status=200 | html_bytes=1683838
  - `https://www.woolworths.co.za/browse/food-south-africa/household` -> status=200 | html_bytes=1681327
  - `https://www.woolworths.co.za/cat?Ntt=salted+butter` -> status=200 | redirect_disallowed
  - `https://www.woolworths.co.za/cat?Ntt=orange+juice` -> status=200 | redirect_disallowed
  - `https://www.woolworths.co.za/cat?Ntt=flip+file` -> status=200 | redirect_disallowed
  - `https://www.woolworths.co.za/cat?Ntt=30cm+ruler` -> status=200 | redirect_disallowed
  - `https://www.woolworths.co.za/` -> status=200 | html_bytes=1687876
  - `https://www.woolworths.co.za/specials` -> status=200 | html_bytes=1617534
  - `https://www.woolworths.co.za/catalogues` -> status=200 | html_bytes=1618422
  - `https://www.woolworths.co.za/catalogue` -> status=200 | html_bytes=1618424
  - `https://www.woolworths.co.za/brochures` -> status=200 | html_bytes=1617536
  - `https://www.woolworths.co.za/brochure` -> status=200 | html_bytes=1618423
  - `https://www.woolworths.co.za/leaflets` -> status=200 | html_bytes=1618422
  - `https://www.woolworths.co.za/promotions` -> status=200 | html_bytes=1618424
  - `https://www.woolworths.co.za/stationery` -> status=200 | html_bytes=1618424
  - `https://www.woolworths.co.za/back-to-school` -> status=200 | html_bytes=1618425
  - `https://www.woolworths.co.za/sitemap.xml` -> status=200 | xml_parse_error:ParseError
  - `https://content.woolworthsstatic.co.za/sitemap/index.xml` -> status=200 | sitemap_locs=26

### Pick n Pay (`picknpay`) — SKIPPED
- **Group / Scope:** grocery / general_with_stationery
- **Origins:** https://www.pnp.co.za
- **robots.txt (`https://www.pnp.co.za/robots.txt`):** status=503 | reason=HTTP 503 (disallow_all fail-closed) | sitemaps=0
- **Decision Reason:** robots.txt fail-closed/disallow_all (HTTP 503 (disallow_all fail-closed))
- **Probed URLs:**
  - `https://www.pnp.co.za/c/pnpbase?q=%3Arelevance%3Acategory%3Amilk-dairy-and-eggs` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/specials` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/catalogues` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/catalogue` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/brochures` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/brochure` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/leaflets` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/promotions` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/stationery` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/back-to-school` -> status=None | robots_disallowed
  - `https://www.pnp.co.za/sitemap.xml` -> status=None | robots_disallowed

### Walmart SA (`walmart_sa`) — INCLUDED
- **Group / Scope:** grocery / general_with_stationery
- **Origins:** https://www.walmart.co.za, https://www.massmart.co.za
- **robots.txt (`https://www.walmart.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=0
- **robots.txt (`https://www.massmart.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=1
- **Decision Reason:** Verified 3 extractable PDF(s) + compliant web/JSON-LD/JSON product data
- **Discovered Extractable PDFs:**
  - https://www.massmart.co.za/content/dam/massmart/documents/walmart-sa-stores/walmart-catalogue/leaflet.pdf (pages=8, zar_prices=161, hits=['butter'])
  - https://www.massmart.co.za/content/dam/massmart/documents/Masscash%20Returns%20Policy%202025_V5.pdf (pages=4, zar_prices=0, hits=[])
  - https://www.massmart.co.za/content/dam/massmart/documents/footer/GNFR-Purchase-Terms-and-Conditions.pdf (pages=6, zar_prices=0, hits=[])
- **Coverage Signals:** butter
- **Probed URLs:**
  - `https://www.massmart.co.za/content/dam/massmart/documents/walmart-sa-stores/walmart-catalogue/leaflet.pdf` -> status=200 | zar_prices=161
  - `https://www.massmart.co.za/walmart-sa` -> status=404 | http_404
  - `https://www.walmart.co.za/grocery` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=0)
  - `https://www.walmart.co.za/` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=0)
  - `https://www.walmart.co.za/specials` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=0)
  - `https://www.walmart.co.za/catalogues` -> status=200 | html_bytes=131347
  - `https://www.walmart.co.za/catalogue` -> status=200 | html_bytes=131350
  - `https://www.walmart.co.za/brochures` -> status=200 | html_bytes=131347
  - `https://www.walmart.co.za/brochure` -> status=200 | html_bytes=131347
  - `https://www.walmart.co.za/leaflets` -> status=200 | html_bytes=131348
  - `https://www.walmart.co.za/promotions` -> status=200 | html_bytes=131350
  - `https://www.walmart.co.za/stationery` -> status=200 | html_bytes=131348
  - `https://www.walmart.co.za/back-to-school` -> status=200 | html_bytes=131347
  - `https://www.walmart.co.za/sitemap.xml` -> status=200 | html_bytes=131347
  - `https://www.massmart.co.za/` -> status=200 | html_bytes=100015
  - `https://www.massmart.co.za/content/dam/massmart/documents/Masscash%20Returns%20Policy%202025_V5.pdf` -> status=200 | pdf_bytes=805030
  - `https://www.massmart.co.za/content/dam/massmart/documents/footer/GNFR-Purchase-Terms-and-Conditions.pdf` -> status=200 | pdf_bytes=86744
  - `https://www.massmart.co.za/specials` -> status=404 | http_404
  - `https://www.massmart.co.za/catalogues` -> status=404 | http_404
  - `https://www.massmart.co.za/catalogue` -> status=404 | http_404
  - `https://www.massmart.co.za/brochures` -> status=404 | http_404
  - `https://www.massmart.co.za/brochure` -> status=404 | http_404
  - `https://www.massmart.co.za/leaflets` -> status=404 | http_404
  - `https://www.massmart.co.za/promotions` -> status=404 | http_404
  - `https://www.massmart.co.za/stationery` -> status=404 | http_404
  - `https://www.massmart.co.za/back-to-school` -> status=404 | http_404
  - `https://www.massmart.co.za/sitemap.xml` -> status=200 | sitemap_locs=204
  - `https://www.massmart.co.za/content/dam/massmart/sitemap.xml` -> status=404 | http_404

### PNA (`pna`) — SKIPPED
- **Group / Scope:** stationery / stationery
- **Origins:** https://www.pna.co.za
- **robots.txt (`https://www.pna.co.za/robots.txt`):** status=403 | reason=HTTP 403 (disallow_all fail-closed) | sitemaps=0
- **Decision Reason:** robots.txt fail-closed/disallow_all (HTTP 403 (disallow_all fail-closed))
- **Probed URLs:**
  - `https://www.pna.co.za/products` -> status=None | robots_disallowed
  - `https://www.pna.co.za/collections/all` -> status=None | robots_disallowed
  - `https://www.pna.co.za/collections/stationery` -> status=None | robots_disallowed
  - `https://www.pna.co.za/` -> status=None | robots_disallowed
  - `https://www.pna.co.za/specials` -> status=None | robots_disallowed
  - `https://www.pna.co.za/catalogues` -> status=None | robots_disallowed
  - `https://www.pna.co.za/catalogue` -> status=None | robots_disallowed
  - `https://www.pna.co.za/brochures` -> status=None | robots_disallowed
  - `https://www.pna.co.za/brochure` -> status=None | robots_disallowed
  - `https://www.pna.co.za/leaflets` -> status=None | robots_disallowed
  - `https://www.pna.co.za/promotions` -> status=None | robots_disallowed
  - `https://www.pna.co.za/stationery` -> status=None | robots_disallowed
  - `https://www.pna.co.za/back-to-school` -> status=None | robots_disallowed
  - `https://www.pna.co.za/sitemap.xml` -> status=None | robots_disallowed

### Waltons (`waltons`) — INCLUDED
- **Group / Scope:** stationery / stationery
- **Origins:** https://www.waltons.co.za
- **robots.txt (`https://www.waltons.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=1
- **Decision Reason:** Verified compliant web/JSON-LD/JSON product data
- **Coverage Signals:** stationery
- **Probed URLs:**
  - `https://www.waltons.co.za/shop/stationery-school-crafts/writing-instruments/ballpoint-gel-pens-refills` -> status=200 | zar_prices=93
  - `https://cdn1.waltons.co.za/documents/bidvest-waltons-information-officer-details.pdf` -> status=None | robots_disallowed
  - `https://www.waltons.co.za/shop/stationery-school-crafts/writing-instruments/colouring-pencils-for-kids-adults` -> status=200 | zar_prices=80
  - `https://www.waltons.co.za/deals` -> status=404 | http_404
  - `https://www.waltons.co.za/school-stationery` -> status=404 | http_404
  - `https://www.waltons.co.za/` -> status=200 | zar_prices=8
  - `https://www.waltons.co.za/specials` -> status=200 | zar_prices=100
  - `https://www.waltons.co.za/catalogues` -> status=200 | zar_prices=2
  - `https://cdn1.waltons.co.za/documents/waltons-bene-brochure.pdf` -> status=None | robots_disallowed
  - `https://www.waltons.co.za/catalogue` -> status=404 | http_404
  - `https://www.waltons.co.za/brochures` -> status=404 | http_404
  - `https://www.waltons.co.za/brochure` -> status=404 | http_404
  - `https://www.waltons.co.za/leaflets` -> status=404 | http_404
  - `https://www.waltons.co.za/promotions` -> status=404 | http_404
  - `https://www.waltons.co.za/stationery` -> status=404 | http_404
  - `https://www.waltons.co.za/back-to-school` -> status=404 | http_404
  - `https://www.waltons.co.za/sitemap.xml` -> status=200 | sitemap_locs=7601

### CNA (`cna`) — SKIPPED
- **Group / Scope:** stationery / stationery
- **Origins:** https://www.cna.co.za
- **robots.txt (`https://www.cna.co.za/robots.txt`):** status=None | reason=TooManyRedirects: Exceeded maximum allowed redirects. | sitemaps=0
- **Decision Reason:** robots.txt fail-closed/disallow_all (TooManyRedirects: Exceeded maximum allowed redirects.)
- **Probed URLs:**
  - `https://www.cna.co.za/collections/stationery` -> status=None | robots_disallowed
  - `https://www.cna.co.za/collections/back-to-school` -> status=None | robots_disallowed
  - `https://www.cna.co.za/` -> status=None | robots_disallowed
  - `https://www.cna.co.za/specials` -> status=None | robots_disallowed
  - `https://www.cna.co.za/catalogues` -> status=None | robots_disallowed
  - `https://www.cna.co.za/catalogue` -> status=None | robots_disallowed
  - `https://www.cna.co.za/brochures` -> status=None | robots_disallowed
  - `https://www.cna.co.za/brochure` -> status=None | robots_disallowed
  - `https://www.cna.co.za/leaflets` -> status=None | robots_disallowed
  - `https://www.cna.co.za/promotions` -> status=None | robots_disallowed
  - `https://www.cna.co.za/stationery` -> status=None | robots_disallowed
  - `https://www.cna.co.za/back-to-school` -> status=None | robots_disallowed
  - `https://www.cna.co.za/sitemap.xml` -> status=None | robots_disallowed

### Office National (`officenational`) — SKIPPED
- **Group / Scope:** stationery / stationery
- **Origins:** https://www.officenational.co.za
- **robots.txt (`https://www.officenational.co.za/robots.txt`):** status=403 | reason=HTTP 403 (disallow_all fail-closed) | sitemaps=0
- **Decision Reason:** robots.txt fail-closed/disallow_all (HTTP 403 (disallow_all fail-closed))
- **Probed URLs:**
  - `https://www.officenational.co.za/stationery` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/specials` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/catalogues` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/catalogue` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/brochures` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/brochure` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/leaflets` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/promotions` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/back-to-school` -> status=None | robots_disallowed
  - `https://www.officenational.co.za/sitemap.xml` -> status=None | robots_disallowed

### The Crazy Store (`crazystore`) — INCLUDED
- **Group / Scope:** stationery / general_with_stationery
- **Origins:** https://www.crazystore.co.za
- **robots.txt (`https://www.crazystore.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=1
- **Decision Reason:** Verified compliant web/JSON-LD/JSON product data
- **Coverage Signals:** stationery
- **Probed URLs:**
  - `https://www.crazystore.co.za/products/stationery-arts-and-crafts/stationery/general-novelty-stationery/12-digit-calculator-19-x-14cm/071-002883/` -> status=200 | zar_prices=5
  - `https://www.crazystore.co.za/catalogue` -> status=404 | http_404
  - `https://www.crazystore.co.za/` -> status=200 | zar_prices=12
  - `https://www.crazystore.co.za/specials` -> status=404 | http_404
  - `https://www.crazystore.co.za/catalogues` -> status=404 | http_404
  - `https://www.crazystore.co.za/brochures` -> status=404 | http_404
  - `https://www.crazystore.co.za/brochure` -> status=404 | http_404
  - `https://www.crazystore.co.za/leaflets` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=0)
  - `https://www.crazystore.co.za/promotions` -> status=200 | zar_prices=12
  - `https://www.crazystore.co.za/stationery` -> status=404 | http_404
  - `https://www.crazystore.co.za/back-to-school` -> status=404 | http_404
  - `https://www.crazystore.co.za/sitemap.xml` -> status=200 | sitemap_locs=7807

### West Pack Lifestyle (`westpack`) — INCLUDED
- **Group / Scope:** stationery / general_with_stationery
- **Origins:** https://www.westpacklifestyle.co.za
- **robots.txt (`https://www.westpacklifestyle.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=0
- **Decision Reason:** Verified compliant web/JSON-LD/JSON product data
- **Probed URLs:**
  - `https://www.westpacklifestyle.co.za/collections/stationery` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=0)
  - `https://www.westpacklifestyle.co.za/products.json?limit=5` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=0)
  - `https://www.westpacklifestyle.co.za/` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=192)
  - `https://www.westpacklifestyle.co.za/specials` -> status=200 | html_bytes=42072
  - `https://www.westpacklifestyle.co.za/catalogues` -> status=200 | html_bytes=42072
  - `https://www.westpacklifestyle.co.za/catalogue` -> status=200 | html_bytes=42072
  - `https://www.westpacklifestyle.co.za/brochures` -> status=200 | html_bytes=42072
  - `https://www.westpacklifestyle.co.za/brochure` -> status=200 | html_bytes=42072
  - `https://www.westpacklifestyle.co.za/leaflets` -> status=200 | html_bytes=42072
  - `https://www.westpacklifestyle.co.za/promotions` -> status=200 | html_bytes=42072
  - `https://www.westpacklifestyle.co.za/stationery` -> status=200 | html_bytes=42072
  - `https://www.westpacklifestyle.co.za/back-to-school` -> status=200 | html_bytes=42072
  - `https://www.westpacklifestyle.co.za/sitemap.xml` -> status=404 | http_404

### Bargain Books (`bargainbooks`) — SKIPPED
- **Group / Scope:** stationery / general_with_stationery
- **Origins:** https://www.bargainbooks.co.za
- **robots.txt (`https://www.bargainbooks.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=1
- **Decision Reason:** HTTP error statuses from Colab: [403]
- **Probed URLs:**
  - `https://www.bargainbooks.co.za/product-category/stationery/` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/specials` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/catalogues` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/catalogue` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/brochures` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/brochure` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/leaflets` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/promotions` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/stationery` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/back-to-school` -> status=403 | http_403
  - `https://www.bargainbooks.co.za/sitemap.xml` -> status=403 | http_403
  - `https://bargainbooks.co.za/sitemap.xml` -> status=403 | http_403

### Stationery Online (`stationeryonline`) — INCLUDED
- **Group / Scope:** stationery / stationery
- **Origins:** https://www.stationeryonline.co.za
- **robots.txt (`https://www.stationeryonline.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=1
- **Decision Reason:** Verified compliant web/JSON-LD/JSON product data
- **Coverage Signals:** butter, stationery
- **Probed URLs:**
  - `https://www.stationeryonline.co.za/collections/all` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/products.json?limit=5` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/` -> status=200 | zar_prices=25
  - `https://www.stationeryonline.co.za/specials` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/catalogues` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/catalogue` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/brochures` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/brochure` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/leaflets` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/promotions` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/stationery` -> status=404 | http_404
  - `https://www.stationeryonline.co.za/back-to-school` -> status=200 | zar_prices=1
  - `https://www.stationeryonline.co.za/sitemap.xml` -> status=200 | sitemap_locs=1058
  - `https://www.stationeryonline.co.za/wp-json/wc/store/v1/products` -> status=403 | http_403

### Takealot (`takealot`) — SKIPPED
- **Group / Scope:** stationery / general_with_stationery
- **Origins:** https://www.takealot.com
- **robots.txt (`https://www.takealot.com/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=1
- **Decision Reason:** HTTP 200 reached on allowed pages, but no extractable ZAR product listings or PDFs found
- **Coverage Signals:** stationery
- **Probed URLs:**
  - `https://www.takealot.com/stationery` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=0)
  - `https://www.takealot.com/` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=0)
  - `https://www.takealot.com/specials` -> status=200 | browser=rendered_200(ld=0,dom=0,zar=0)
  - `https://www.takealot.com/catalogues` -> status=200 | html_bytes=18279
  - `https://www.takealot.com/catalogue` -> status=200 | html_bytes=18273
  - `https://www.takealot.com/brochures` -> status=200 | html_bytes=18273
  - `https://www.takealot.com/brochure` -> status=200 | html_bytes=18267
  - `https://www.takealot.com/leaflets` -> status=200 | html_bytes=18267
  - `https://www.takealot.com/promotions` -> status=200 | html_bytes=18279
  - `https://www.takealot.com/back-to-school` -> status=200 | html_bytes=18953
  - `https://www.takealot.com/sitemap.xml` -> status=200 | sitemap_locs=124

### Amazon.co.za (`amazon_za`) — SKIPPED
- **Group / Scope:** stationery / general_with_stationery
- **Origins:** https://www.amazon.co.za
- **robots.txt (`https://www.amazon.co.za/robots.txt`):** status=200 | reason=HTTP 200 OK | sitemaps=0
- **Decision Reason:** HTTP error statuses from Colab: [503]
- **Probed URLs:**
  - `https://www.amazon.co.za/gp/bestsellers/grocery` -> status=503 | http_503
  - `https://www.amazon.co.za/gp/bestsellers/office-products` -> status=503 | http_503
  - `https://www.amazon.co.za/` -> status=503 | http_503
  - `https://www.amazon.co.za/specials` -> status=503 | http_503
  - `https://www.amazon.co.za/catalogues` -> status=503 | http_503
  - `https://www.amazon.co.za/catalogue` -> status=503 | http_503
  - `https://www.amazon.co.za/brochures` -> status=503 | http_503
  - `https://www.amazon.co.za/brochure` -> status=503 | http_503
  - `https://www.amazon.co.za/leaflets` -> status=503 | http_503
  - `https://www.amazon.co.za/promotions` -> status=503 | http_503
  - `https://www.amazon.co.za/stationery` -> status=503 | http_503
  - `https://www.amazon.co.za/back-to-school` -> status=503 | http_503
  - `https://www.amazon.co.za/sitemap.xml` -> status=503 | http_503

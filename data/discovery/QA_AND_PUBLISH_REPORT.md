# Dealr QA & Live Firestore Publish Report (`2026-W52-colab`)

- **Run ID:** `2026-W52-colab`
- **Target Firebase Project:** `abe-beauty-sa`
- **Publish Timestamp (SAST):** `2026-12-25T03:34:03+02:00`
- **Session Snapshot Directory:** `data/snapshots/session_2026-W52-colab/` (strict `--session-dir` isolation; zero merging of legacy `data/snapshots/` or `data/manual/` files)

---

## 1. Session Input Provenance (Colab-Only Extraction)

All published items originate strictly from the verified Colab session outputs transferred into `data/snapshots/session_2026-W52-colab/`:

| File | Size (bytes) | Snapshot Count | Store Breakdown |
| --- | ---: | ---: | --- |
| `daily.jsonl` | 274,640 | 345 | `woolworths`: 323, `spar`: 22 |
| `brochures.jsonl` | 53,641 | 94 | `walmart_sa`: 94 |
| `spotlight.jsonl` | 720,719 | 1,024 | `waltons`: 664, `westpack`: 128, `crazystore`: 108, `stationeryonline`: 104, `woolworths`: 20 |
| **Total** | **1,049,000** | **1,463** | 7 compliant SA retailers |

---

## 2. Test Suite & QA Verification Results

### Unit & Publish-Safety Tests
- Command: `pytest -v`
- Result: **44 passed in 0.78s** (0 failures, 0 skipped) across `tests/test_gate2_regressions.py` (4), `tests/test_parsers_and_compliance.py` (25), `tests/test_pipeline.py` (4), and `tests/test_publish_safety.py` (11).

### Pipeline QA Dry-Run (`check_direct_urls=True`, `expected_slugs=()`)
- Command:
  ```powershell
  python -m pipeline.run_ci_publish --run-id "2026-W52-colab" --session-dir "data/snapshots/session_2026-W52-colab"
  ```
- **Daily Essentials (`contracts/daily_essentials.json`):**
  - **15 staples** (30 size variants, 49 offers)
  - Store offers breakdown: `Woolworths`: 32, `Walmart SA`: 14, `SPAR`: 2, `West Pack Lifestyle`: 1
  - Covered staples (15/15, zero uncovered staples): `100-orange-juice`, `baked-beans`, `chips`, `cooking-oil`, `full-cream-milk`, `instant-coffee`, `large-eggs`, `lunchbox-biscuits`, `lunchbox-juice-packs`, `lunchbox-yoghurt`, `parboiled-rice`, `peanut-butter`, `salted-butter`, `toilet-paper`, `washing-powder`
- **Active Spotlight (`contracts/active_spotlight.json` — `Back to School`):**
  - **17 items** (69 size variants, 148 offers)
  - Store offers breakdown: `Waltons`: 120, `Stationery Online`: 16, `West Pack Lifestyle`: 7, `The Crazy Store`: 4, `Woolworths`: 1
  - Covered spotlight families (17/17): `30-cm-rulers`, `a4-counter-books`, `a4-exam-pads`, `ballpoint-pens`, `book-covers`, `colour-pencils`, `erasers`, `flip-files`, `glue-sticks`, `hb-pencils`, `highlighters`, `maths-geometry-sets`, `pencil-cases`, `school-lunchboxes`, `school-scissors`, `sharpeners`, `wax-crayons`
- **QA Anomalies:** **0 anomalies** (`Zero QA anomalies detected.`)
- **Publish Guardrails Passed:**
  - `len(products) == 15` (within `min_products=8` and Firestore rule `isBoundedQuery(50)` upper bound `<= 50`)
  - `len(spotlight_products) == 17` (`> 0`)
  - `/campaigns/active` serialized payload size: **124,022 bytes** (well below the 900,000-byte safety limit and Firestore 1 MiB document cap)

---

## 3. Live Cloud Firestore Publish & Read-Only Verification

### Publish Execution
- Command:
  ```powershell
  python -m pipeline.run_ci_publish `
    --run-id "2026-W52-colab" `
    --session-dir "data/snapshots/session_2026-W52-colab" `
    --service-account "C:\Key\Dealr\abe-beauty-sa-firebase-adminsdk-fbsvc-8bebf1c566.json"
  ```
- Reported Publish Counts:
  - `products`: **15**
  - `deleted_stale_products`: **0**
  - `spotlight_products`: **17**

### Post-Publish Read-Only Verification (`firebase_admin`)
Verified directly against live Cloud Firestore (`abe-beauty-sa`) using the Admin SDK:

| Firestore Path | Verified State |
| --- | --- |
| `/meta/latest` | `run_id = "2026-W52-colab"`, `product_count = 15`, `spotlight_slug = "back-to-school"`, `currency = "ZAR"`, `locale = "en-ZA"`, `updated_at = "2026-12-25T03:34:03+02:00"` |
| `/products/*` | **15** documents matching the 15 daily essential slugs above (`<= 50`, zero stale documents) |
| `/campaigns/active` | `slug = "back-to-school"`, **17** `products` (69 clean variants, 148 offers) matching all 17 Back-to-School families, zero corrupted `4 pocket` / `4–7 cm` variants, preserved decimal `cm` variants (`17.4 cm`, `19.6 cm`, `21.6 cm`, `24.5 cm`; `13.4 cm` bucketed with `13 cm` under 5% tolerance and `20 pages` bucketed with `20 pocket` in `flip-files`), compact serialized size **124,022 bytes** (`< 900,000`) |

### Credential Hygiene
- Firebase Admin SDK credentials were supplied only by local file path to `credentials.Certificate(...)`. Zero credential contents were read, printed, logged, uploaded, or committed.

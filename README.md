# Dealr

South African weekly grocery and daily essentials price comparison, seasonal spotlight, and store-grouped shopping list.

## Architecture
- `contracts/`: Shared JSON Schema, Pydantic v2 models, TypeScript interfaces, and South African seasonal campaign calendar (`campaigns.json`).
- `scrapers/`: Weekly automated Python collectors with `robots.txt` checks, polite rate limiting, and ZAR/pack-size parsing.
- `pipeline/`: Pure Python cleaning, brand matching (with the Woolworths house-brand exception), 30-day median drop verification, campaign tagging, QA checks, and Firestore publishing.
- `colab/`: One-click `weekly_deal_pipeline.ipynb` notebook importing `pipeline/` to validate and publish weekly snapshots to Cloud Firestore.
- `web/`: Editorial Vite + React + TypeScript frontend (Scrolltide scroll mechanics, Material Symbols icons, store-grouped shopping list with Copy/Share/PDF export) deployed on Firebase Hosting.
- `.github/workflows/weekly-scrape.yml`: Automated weekly SAST (UTC+2) collector run.

## Local Development
```powershell
# Python tests (contracts, scrapers, pipeline)
pip install -e ".[dev]"
pytest

# Web app
cd web
npm install
npm run dev
```

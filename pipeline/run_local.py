"""Local CLI runner to execute the cleaning pipeline and export seed JSON for web dev."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from pipeline.matching import build_canonical_products
from pipeline.qa import generate_qa_report
from scrapers.core.storage import read_snapshots_jsonl
from scrapers.run_spotlight import (
    filter_snapshots_for_spotlight,
    is_off_topic_snapshot,
    load_active_spotlight,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Dealr cleaning pipeline locally.")
    parser.add_argument("--current", default="data/fixtures/raw_snapshots_sample.jsonl")
    parser.add_argument("--extra-current", default=None, help="Optional extra snapshot JSONL merged into daily essentials.")
    parser.add_argument("--curated-only", action="store_true", help="Keep only curated daily essential staple families.")
    parser.add_argument("--history", default="data/fixtures/history_snapshots_sample.jsonl")
    parser.add_argument("--spotlight-config", default="contracts/active_spotlight.json")
    parser.add_argument("--spotlight-snapshots", default=None)
    parser.add_argument("--out", default="web/src/data/seedCatalog.json")
    args = parser.parse_args()

    current = read_snapshots_jsonl(Path(args.current))
    if args.extra_current:
        current = current + read_snapshots_jsonl(Path(args.extra_current))
    history = read_snapshots_jsonl(Path(args.history))
    spotlight_cfg = load_active_spotlight(Path(args.spotlight_config))

    products, excluded = build_canonical_products(
        current,
        history,
        curated_only=args.curated_only,
    )
    qa = generate_qa_report(products, excluded)

    if args.spotlight_snapshots:
        spot_snaps = [
            s
            for s in read_snapshots_jsonl(Path(args.spotlight_snapshots))
            if not is_off_topic_snapshot(s)
        ]
    else:
        spot_snaps = filter_snapshots_for_spotlight(current, spotlight_cfg)

    spotlight_families = spotlight_cfg.curated_families or None
    spotlight_products, _ = build_canonical_products(
        spot_snaps,
        history,
        curated_staples=spotlight_families,
        curated_only=bool(spotlight_families),
        prioritize_seasonal=True,
    )

    latest_updated = max((p.updated_at for p in products), default=spotlight_cfg.updated_at)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "meta": {
            "run_id": current[0].run_id if current else "local",
            "currency": "ZAR",
            "locale": "en-ZA",
            "product_count": qa.total_products,
            "variant_count": qa.total_variants,
            "offer_count": qa.total_offers,
            "verified_drops": qa.verified_drops,
            "updated_at": latest_updated,
        },
        "spotlight": spotlight_cfg.model_dump(),
        "spotlight_products": [p.model_dump() for p in spotlight_products],
        "products": [p.model_dump() for p in products],
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(
        f"Wrote {qa.total_products} staples ({qa.total_variants} sizes, {qa.total_offers} offers) "
        f"+ {len(spotlight_products)} spotlight items to {out_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

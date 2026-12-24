"""CI runner: import non-template manual CSVs, clean/match, run QA, and publish to Firestore."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from pipeline.matching import build_canonical_products
from pipeline.publish_firestore import publish_to_firestore
from pipeline.qa import generate_qa_report
from scrapers.core.storage import read_snapshots_jsonl
from scrapers.import_csv import import_csv_to_snapshots
from scrapers.run_spotlight import (
    filter_snapshots_for_spotlight,
    is_off_topic_snapshot,
    load_active_spotlight,
)


def load_manual_csv_snapshots(manual_dir: Path, run_id: str) -> list:
    """Import all non-template CSV files in data/manual/."""
    if not manual_dir.exists():
        return []
    imported = []
    for csv_path in sorted(manual_dir.glob("*.csv")):
        if csv_path.stem.endswith("_template"):
            continue
        snaps = import_csv_to_snapshots(csv_path, run_id=run_id)
        print(f"Imported {len(snaps)} manual snapshots from {csv_path}")
        imported.extend(snaps)
    return imported


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean, QA, and publish Dealr snapshots to Cloud Firestore.")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--daily", required=True, help="Path to weekly daily essentials JSONL.")
    parser.add_argument("--spotlight", default=None, help="Path to active spotlight JSONL.")
    parser.add_argument("--manual-dir", default="data/manual")
    parser.add_argument("--spotlight-config", default="contracts/active_spotlight.json")
    parser.add_argument("--service-account", default=os.environ.get("FIREBASE_SERVICE_ACCOUNT_PATH", ""))
    args = parser.parse_args()

    spotlight_cfg = load_active_spotlight(Path(args.spotlight_config))
    daily_snaps = read_snapshots_jsonl(Path(args.daily))
    manual_snaps = load_manual_csv_snapshots(Path(args.manual_dir), run_id=args.run_id)

    spotlight_path = Path(args.spotlight) if args.spotlight else Path(f"data/snapshots/spotlight_{spotlight_cfg.slug}.jsonl")
    raw_spot_snaps = read_snapshots_jsonl(spotlight_path) if spotlight_path.exists() else []
    spot_snaps = [s for s in raw_spot_snaps if not is_off_topic_snapshot(s)]

    # Include matching manual CSV rows in spotlight when their category matches the active spotlight title
    spotlight_title_lower = spotlight_cfg.title.lower()
    manual_spot_snaps = [
        s for s in manual_snaps
        if spotlight_title_lower in (s.category_raw or "").lower()
    ]
    if spot_snaps or manual_spot_snaps:
        combined_spot_snaps = spot_snaps + manual_spot_snaps
    else:
        combined_spot_snaps = filter_snapshots_for_spotlight(daily_snaps + manual_snaps, spotlight_cfg)

    all_daily_snaps = daily_snaps + manual_snaps + spot_snaps
    products, excluded = build_canonical_products(
        all_daily_snaps,
        curated_only=True,
    )

    spotlight_families = spotlight_cfg.curated_families or None
    spotlight_products, spot_excluded = build_canonical_products(
        combined_spot_snaps,
        curated_staples=spotlight_families,
        curated_only=bool(spotlight_families),
        prioritize_seasonal=True,
    )

    qa = generate_qa_report(products, excluded, check_direct_urls=True)
    spot_qa = generate_qa_report(spotlight_products, spot_excluded, check_direct_urls=True)

    print(f"Daily essentials: {qa.total_products} staples ({qa.total_variants} sizes, {qa.total_offers} offers) | {qa.offers_per_store}")
    print(f"Spotlight '{spotlight_cfg.title}': {spot_qa.total_products} items ({spot_qa.total_variants} sizes, {spot_qa.total_offers} offers) | {spot_qa.offers_per_store}")
    anomalies = qa.anomalies + spot_qa.anomalies
    if anomalies:
        print(f"QA flagged {len(anomalies)} anomalies:")
        for item in anomalies[:20]:
            print(" -", item)
    else:
        print("Zero QA anomalies detected.")

    if not products:
        print("Skipping Firestore publish: 0 daily staples collected.")
        return 1

    if not args.service_account or not Path(args.service_account).exists():
        print("No Firebase service account file provided; dry run complete.")
        return 0

    counts = publish_to_firestore(
        products=products,
        spotlight=spotlight_cfg,
        spotlight_products=spotlight_products,
        service_account_path=args.service_account,
        run_id=args.run_id,
    )
    print("Published to Cloud Firestore:", counts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

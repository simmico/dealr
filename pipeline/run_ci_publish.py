"""CI runner: import session or manual snapshots, clean/match, run QA, and publish to Firestore."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path

import httpx

from pipeline.matching import build_canonical_products
from pipeline.publish_firestore import publish_to_firestore
from pipeline.qa import find_uncovered_staples, generate_qa_report
from scrapers.core.storage import read_snapshots_jsonl
from scrapers.import_csv import import_csv_to_snapshots
from scrapers.run_spotlight import (
    filter_snapshots_for_spotlight,
    is_off_topic_snapshot,
    load_active_spotlight,
)

MAX_PRODUCTS_LIMIT = 100
MAX_ACTIVE_CAMPAIGN_BYTES = 900_000


def load_manual_csv_snapshots(manual_dir: Path, run_id: str, sheet_csv_url: str = "") -> list:
    """Import all non-template CSV files in data/manual/ plus an optional Google Sheets CSV URL."""
    imported = []
    if manual_dir.exists():
        for csv_path in sorted(manual_dir.glob("*.csv")):
            if csv_path.stem.endswith("_template"):
                continue
            snaps = import_csv_to_snapshots(csv_path, run_id=run_id)
            print(f"Imported {len(snaps)} manual snapshots from {csv_path}")
            imported.extend(snaps)

    if sheet_csv_url.strip():
        try:
            resp = httpx.get(sheet_csv_url.strip(), follow_redirects=True, timeout=20.0)
            resp.raise_for_status()
            with tempfile.NamedTemporaryFile("wb", suffix=".csv", delete=False) as tmp:
                tmp.write(resp.content)
                tmp_path = Path(tmp.name)
            try:
                snaps = import_csv_to_snapshots(tmp_path, run_id=run_id)
                print(f"Imported {len(snaps)} snapshots from remote CSV sheet")
                imported.extend(snaps)
            finally:
                tmp_path.unlink(missing_ok=True)
        except Exception as exc:
            print(f"Warning: could not fetch MANUAL_SHEET_CSV_URL: {exc}")

    return imported


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean, QA, and publish Dealr snapshots to Cloud Firestore.")
    parser.add_argument("--run-id", required=True)
    parser.add_argument(
        "--session-dir",
        default=None,
        help="Read strictly from <session-dir>/{daily,walmart_leaflet,brochures,spotlight}.jsonl without legacy fallbacks.",
    )
    parser.add_argument("--daily", default=None, help="Path to weekly daily essentials JSONL.")
    parser.add_argument("--walmart", default="data/snapshots/walmart_leaflet.jsonl", help="Optional Walmart SA leaflet JSONL.")
    parser.add_argument("--brochures", default=None, help="Optional official brochure/catalogue JSONL.")
    parser.add_argument("--spotlight", default=None, help="Path to active spotlight JSONL.")
    parser.add_argument("--manual-dir", default="data/manual")
    parser.add_argument("--sheet-csv-url", default=os.environ.get("MANUAL_SHEET_CSV_URL", ""))
    parser.add_argument("--essentials-config", default="contracts/daily_essentials.json")
    parser.add_argument("--spotlight-config", default="contracts/active_spotlight.json")
    parser.add_argument("--min-products", type=int, default=8, help="Minimum staples required before publishing to Firestore.")
    parser.add_argument("--service-account", default=os.environ.get("FIREBASE_SERVICE_ACCOUNT_PATH", ""))
    args = parser.parse_args(argv)

    if not args.session_dir and not args.daily:
        parser.error("Either --session-dir or --daily must be provided.")

    spotlight_cfg = load_active_spotlight(Path(args.spotlight_config))

    if args.session_dir:
        session_dir = Path(args.session_dir)
        daily_path = session_dir / "daily.jsonl"
        walmart_path = session_dir / "walmart_leaflet.jsonl"
        brochures_path = Path(args.brochures) if args.brochures else (session_dir / "brochures.jsonl")
        drive_leaflets_path = session_dir / "drive_leaflets.jsonl"
        spotlight_path = session_dir / "spotlight.jsonl"

        daily_snaps = read_snapshots_jsonl(daily_path) if daily_path.exists() else []
        walmart_snaps = read_snapshots_jsonl(walmart_path) if walmart_path.exists() else []
        brochures_snaps = read_snapshots_jsonl(brochures_path) if brochures_path.exists() else []
        if drive_leaflets_path.exists():
            drive_snaps = read_snapshots_jsonl(drive_leaflets_path)
            brochures_snaps = brochures_snaps + drive_snaps
        manual_snaps = []
        raw_spot_snaps = read_snapshots_jsonl(spotlight_path) if spotlight_path.exists() else []
    else:
        daily_snaps = read_snapshots_jsonl(Path(args.daily))
        walmart_path = Path(args.walmart)
        walmart_snaps = read_snapshots_jsonl(walmart_path) if walmart_path.exists() else []
        brochures_snaps = (
            read_snapshots_jsonl(Path(args.brochures))
            if args.brochures and Path(args.brochures).exists()
            else []
        )
        manual_snaps = load_manual_csv_snapshots(
            Path(args.manual_dir),
            run_id=args.run_id,
            sheet_csv_url=args.sheet_csv_url,
        )
        spotlight_path = Path(args.spotlight) if args.spotlight else Path(f"data/snapshots/spotlight_{spotlight_cfg.slug}.jsonl")
        raw_spot_snaps = read_snapshots_jsonl(spotlight_path) if spotlight_path.exists() else []

    spot_snaps = [s for s in raw_spot_snaps if not is_off_topic_snapshot(s)]
    brochure_spot_snaps = [s for s in brochures_snaps if not is_off_topic_snapshot(s)]

    # Include matching manual CSV rows, Walmart SA leaflet, and brochure items in spotlight
    spotlight_title_lower = spotlight_cfg.title.lower()
    manual_spot_snaps = [
        s for s in manual_snaps
        if spotlight_title_lower in (s.category_raw or "").lower()
    ]
    if spot_snaps or manual_spot_snaps:
        combined_spot_snaps = spot_snaps + manual_spot_snaps + walmart_snaps + brochure_spot_snaps
    else:
        combined_spot_snaps = filter_snapshots_for_spotlight(
            daily_snaps + manual_snaps + walmart_snaps + brochure_spot_snaps,
            spotlight_cfg,
        )

    essentials_path = Path(args.essentials_config)
    curated_essentials = (
        json.loads(essentials_path.read_text(encoding="utf-8"))
        if essentials_path.exists()
        else None
    )

    all_daily_snaps = daily_snaps + walmart_snaps + brochures_snaps + manual_snaps + spot_snaps
    products, excluded = build_canonical_products(
        all_daily_snaps,
        curated_staples=curated_essentials,
        curated_only=True,
    )

    spotlight_families = spotlight_cfg.curated_families or None
    spotlight_products, spot_excluded = build_canonical_products(
        combined_spot_snaps,
        curated_staples=spotlight_families,
        curated_only=bool(spotlight_families),
        prioritize_seasonal=True,
    )

    qa = generate_qa_report(
        products,
        excluded,
        check_direct_urls=True,
        expected_slugs=(),
    )
    qa.uncovered_staples = find_uncovered_staples(products, Path(args.essentials_config))
    spot_qa = generate_qa_report(
        spotlight_products,
        spot_excluded,
        check_direct_urls=True,
        expected_slugs=(),
    )

    print(f"Daily essentials: {qa.total_products} staples ({qa.total_variants} sizes, {qa.total_offers} offers) | {qa.offers_per_store}")
    if qa.uncovered_staples:
        print(f"Uncovered daily essentials (informational): {', '.join(qa.uncovered_staples)}")
    print(f"Spotlight '{spotlight_cfg.title}': {spot_qa.total_products} items ({spot_qa.total_variants} sizes, {spot_qa.total_offers} offers) | {spot_qa.offers_per_store}")

    anomalies = qa.anomalies + spot_qa.anomalies
    if anomalies:
        print(f"Aborting before publish: QA flagged {len(anomalies)} anomalies:")
        for item in anomalies[:20]:
            print(" -", item)
        return 1
    print("Zero QA anomalies detected.")

    if len(products) == 0 or len(products) < args.min_products:
        print(
            f"Aborting before publish (minimum catalog guard): only {len(products)} daily staples collected "
            f"(minimum required: {max(1, args.min_products)})."
        )
        return 1

    if len(products) > MAX_PRODUCTS_LIMIT:
        print(
            f"Aborting before publish (bounded query guard): {len(products)} daily staples exceeds "
            f"Firestore rule limit of {MAX_PRODUCTS_LIMIT}."
        )
        return 1

    spotlight_configured = bool(spotlight_cfg.slug.strip())
    if spotlight_configured and len(spotlight_products) == 0:
        print(
            f"Aborting before publish (spotlight guard): active spotlight '{spotlight_cfg.slug}' "
            f"produced 0 products."
        )
        return 1

    active_campaign_payload = {
        **spotlight_cfg.model_dump(),
        "products": [p.model_dump() for p in spotlight_products],
        "updated_at": max((p.updated_at for p in spotlight_products), default=spotlight_cfg.updated_at),
    }
    active_campaign_bytes = len(
        json.dumps(active_campaign_payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    )
    if active_campaign_bytes >= MAX_ACTIVE_CAMPAIGN_BYTES:
        print(
            f"Aborting before publish (document size guard): /campaigns/active payload is "
            f"{active_campaign_bytes} bytes (limit: < {MAX_ACTIVE_CAMPAIGN_BYTES} bytes)."
        )
        return 1

    if not args.service_account:
        print("No Firebase service account file provided; dry run complete.")
        return 0

    if not Path(args.service_account).exists():
        print("Aborting before publish: Firebase service account path does not exist.")
        return 1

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

"""Import manual/partner CSV specials into validated append-only PriceSnapshot JSONL."""

from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

from contracts.python.models import PriceSnapshot
from scrapers.core.base import now_sast_iso
from scrapers.core.parsing import clean_product_url, parse_zar_price
from scrapers.core.storage import write_snapshots_jsonl
from scrapers.run_weekly import current_sast_run_id


def import_csv_to_snapshots(csv_path: Path, run_id: str) -> list[PriceSnapshot]:
    """Read a CSV with columns: store_id,raw_title,brand,category_raw,pack_size_raw,regular_price,promo_price,promo_label,promo_valid_until,loyalty_program,source_url,sku_or_gtin,image_url."""
    fetched_at = now_sast_iso()
    snapshots: list[PriceSnapshot] = []
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for idx, row in enumerate(reader, start=1):
            regular = parse_zar_price(row.get("regular_price"))
            if regular is None or regular <= 0:
                continue
            promo = parse_zar_price(row.get("promo_price"))
            url = clean_product_url(row.get("source_url") or "")
            title = (row.get("raw_title") or "").strip()
            store_id = (row.get("store_id") or "").strip()
            if not title or not store_id or not url:
                continue

            digest = hashlib.sha1(f"{run_id}:{store_id}:{idx}:{title}".encode("utf-8")).hexdigest()[:10]
            snapshots.append(
                PriceSnapshot(
                    snapshot_id=f"csv-{store_id}-{digest}",
                    run_id=run_id,
                    store_id=store_id,  # type: ignore[arg-type]
                    source_url=url,
                    sku_or_gtin=(row.get("sku_or_gtin") or "").strip() or None,
                    raw_title=title,
                    brand=(row.get("brand") or "").strip() or None,
                    category_raw=(row.get("category_raw") or "Groceries").strip(),
                    pack_size_raw=(row.get("pack_size_raw") or title).strip(),
                    currency="ZAR",
                    regular_price=regular,
                    promo_price=promo,
                    promo_label=(row.get("promo_label") or "").strip() or None,
                    promo_valid_until=(row.get("promo_valid_until") or "").strip() or None,
                    loyalty_program=(row.get("loyalty_program") or "").strip() or None,  # type: ignore[arg-type]
                    in_stock=True,
                    image_url=(row.get("image_url") or "").strip() or None,
                    fetched_at=fetched_at,
                )
            )
    return snapshots


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert a CSV specials sheet into Dealr PriceSnapshot JSONL.")
    parser.add_argument("csv_file", help="Path to input CSV file.")
    parser.add_argument("--out", default=None, help="Output JSONL path.")
    args = parser.parse_args()

    run_id = current_sast_run_id()
    out_path = Path(args.out) if args.out else Path("data/snapshots") / f"{run_id}.jsonl"
    snaps = import_csv_to_snapshots(Path(args.csv_file), run_id=run_id)
    written = write_snapshots_jsonl(snaps, out_path)
    print(f"Imported {written} validated snapshots to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Append-only JSONL storage helpers for weekly price snapshots."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from contracts.python.models import PriceSnapshot


def write_snapshots_jsonl(snapshots: Iterable[PriceSnapshot], path: Path) -> int:
    """Append validated PriceSnapshot records to a JSONL file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("a", encoding="utf-8") as handle:
        for snap in snapshots:
            handle.write(snap.model_dump_json() + "\n")
            count += 1
    return count


def read_snapshots_jsonl(path: Path) -> list[PriceSnapshot]:
    """Read and validate PriceSnapshot records from a JSONL file."""
    if not path.exists():
        return []
    records: list[PriceSnapshot] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if not stripped:
                continue
            records.append(PriceSnapshot.model_validate(json.loads(stripped)))
    return records

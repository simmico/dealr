"""Seasonal South African campaign loader and product tagger."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from contracts.python.models import CategoryId, SeasonalCampaign


def load_campaigns(path: Path = Path("contracts/campaigns.json")) -> list[SeasonalCampaign]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [SeasonalCampaign.model_validate(item) for item in raw]


def tag_campaigns(
    title: str,
    category: CategoryId,
    campaigns: Iterable[SeasonalCampaign],
) -> list[str]:
    haystack = title.lower()
    tags: list[str] = []
    for campaign in campaigns:
        keyword_hit = any(kw.lower() in haystack for kw in campaign.match_keywords)
        category_hit = category in campaign.match_categories
        if keyword_hit or (category == "seasonal" and category_hit):
            tags.append(campaign.slug)
    return sorted(set(tags))

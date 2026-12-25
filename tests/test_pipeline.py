"""Tests for shared contracts, ZAR/unit parsing, size variants, Woolworths exception, and spotlight."""

from pathlib import Path

from pipeline.matching import build_canonical_products
from pipeline.qa import generate_qa_report
from scrapers.core.parsing import (
    clean_product_url,
    compute_unit_price,
    parse_pack_size,
    parse_zar_price,
)
from scrapers.core.storage import read_snapshots_jsonl
from scrapers.run_spotlight import filter_snapshots_for_spotlight, load_active_spotlight


def test_zar_price_parsing() -> None:
    assert parse_zar_price("R 129.99") == 129.99
    assert parse_zar_price("R1 299,50") == 1299.50
    assert parse_zar_price("89.99") == 89.99
    assert parse_zar_price(42) == 42.0
    assert parse_zar_price("") is None


def test_pack_size_and_unit_price() -> None:
    qty, measure, display = parse_pack_size("Clover Full Cream Milk 2L")
    assert (qty, measure, display) == (2.0, "l", "2 L")
    unit_val, unit_label = compute_unit_price(36.0, qty, measure)
    assert unit_val == 18.0
    assert unit_label == "R18.00 / L"

    qty_m, measure_m, _ = parse_pack_size("Coca-Cola 6 x 330ml")
    assert measure_m == "l"
    assert abs(qty_m - 1.98) < 0.01

    qty_g, measure_g, display_g = parse_pack_size("Black Cat Peanut Butter 400g")
    assert (qty_g, measure_g, display_g) == (400.0, "g", "400 g")
    per_kg, kg_label = compute_unit_price(42.0, qty_g, measure_g)
    assert per_kg == 105.0
    assert kg_label == "R105.00 / kg"


def test_clean_product_url_strips_tracking() -> None:
    raw = "https://www.woolworths.co.za/prod/milk?utm_source=email&fbclid=123&sku=99"
    cleaned = clean_product_url(raw)
    assert cleaned == "https://www.woolworths.co.za/prod/milk?sku=99"


def test_pipeline_size_variants_woolworths_exception_and_spotlight() -> None:
    current = read_snapshots_jsonl(Path("data/fixtures/raw_snapshots_sample.jsonl"))
    history = read_snapshots_jsonl(Path("data/fixtures/history_snapshots_sample.jsonl"))
    spotlight = load_active_spotlight(Path("contracts/active_spotlight.json"))

    products, excluded = build_canonical_products(current, history, curated_only=True)
    qa = generate_qa_report(products, excluded)

    # Non-Woolworths house brand ("No Name Full Cream Milk 2L") must be excluded
    assert len(excluded) == 1
    assert excluded[0].brand == "No Name"

    # Full Cream Milk holds fresh milk variants (1 L, 2 L); 6 x 1 L UHT splits into Long-Life Milk
    milk = next(p for p in products if p.slug == "full-cream-milk")
    assert milk.variant_count == 2
    sizes = [v.pack_size_display for v in milk.variants]
    assert "1 L" in sizes
    assert "2 L" in sizes

    # 2 L variant matches Woolworths own-brand + Clover across stores
    milk_2l = next(v for v in milk.variants if v.pack_size_display == "2 L")
    ww_offer = next(o for o in milk_2l.offers if o.store_id == "woolworths")
    assert ww_offer.is_woolworths_house_brand is True
    assert ww_offer.loyalty_program == "WRewards"
    assert ww_offer.is_verified_drop is True
    assert ww_offer.median_30d_price_zar == 41.99

    # Long-Life Milk 6 x 1 L variant includes Makro and Walmart SA, and excludes amazon_za
    uht_milk = next(p for p in products if p.slug == "long-life-milk")
    milk_6pk = next(v for v in uht_milk.variants if "6 x 1" in v.pack_size_display)
    assert any(o.store_id == "makro" for o in milk_6pk.offers)
    assert any(o.store_id == "walmart_sa" for o in milk_6pk.offers)
    assert all(o.store_id != "amazon_za" for o in milk_6pk.offers)

    # Large Eggs should have 3 sizes: 6 pack, 18 pack, 30 pack
    eggs = next(p for p in products if "eggs" in p.title.lower())
    assert eggs.variant_count == 3
    assert [v.pack_size_display for v in eggs.variants] == ["6 pack", "18 pack", "30 pack"]

    # Peanut butter must be under pantry, never dairy-eggs
    pb = next(p for p in products if "peanut butter" in p.title.lower())
    assert pb.category == "pantry"

    # Chips should group Doritos, Simba, Lay's, and Woolworths under one staple
    chips = next(p for p in products if p.title.lower() == "chips")
    chip_brands = {o.brand for v in chips.variants for o in v.offers if o.brand}
    assert {"Doritos", "Simba", "Lay's", "Woolworths"}.issubset(chip_brands)

    # Active spotlight config carries curated stationery families and queries
    assert spotlight.slug == "back-to-school"
    assert len(spotlight.queries) >= 10
    assert len(spotlight.curated_families) >= 10

    # Stationery size parser handles pockets and quire/pages cleanly
    assert parse_pack_size("Croxley A4 20 Pocket Flip File")[2] == "20 pocket"
    assert parse_pack_size("Croxley A4 192 Page Counter Book")[2] == "2 Quire (192 pg)"
    assert parse_pack_size("A4 2 Quire Hard Cover Counter Book")[2] == "2 Quire (192 pg)"

    assert qa.total_products == 12
    assert qa.anomalies == []

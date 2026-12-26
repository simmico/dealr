"""Offline publish-safety and CI guardrail tests (mocked Firestore, zero network/credentials)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from contracts.python.models import (
    ActiveSpotlight,
    CanonicalProduct,
    PriceSnapshot,
    ProductVariant,
    StoreOffer,
)
from pipeline import publish_firestore as pf_mod
from pipeline import run_ci_publish as ci_mod
from scrapers.core.storage import write_snapshots_jsonl

REPO_ROOT = Path(__file__).resolve().parent.parent


def _make_offer(
    offer_id: str = "off-1",
    store_id: str = "woolworths",
    store_name: str = "Woolworths",
    url: str = "https://www.woolworths.co.za/prod/milk/_/A-1001",
    price: float = 34.99,
) -> StoreOffer:
    return StoreOffer(
        offer_id=offer_id,
        store_id=store_id,
        store_name=store_name,
        product_url=url,
        raw_title="Woolworths Full Cream Milk 2L",
        brand="Woolworths",
        is_woolworths_house_brand=(store_id == "woolworths"),
        regular_price_zar=round(price + 5.0, 2),
        promo_price_zar=price,
        effective_price_zar=price,
        unit_price_zar=round(price / 2.0, 2),
        unit_price_label=f"R{price / 2.0:.2f} / L",
        discount_pct=12.5,
        in_stock=True,
        last_verified_at="2026-12-25T08:00:00+02:00",
    )


def _make_product(
    idx: int = 1,
    slug: str | None = None,
    title: str | None = None,
    category: str = "dairy-eggs",
    url: str = "https://www.woolworths.co.za/prod/milk/_/A-1001",
    offers: list[StoreOffer] | None = None,
) -> CanonicalProduct:
    resolved_slug = slug or f"staple-{idx}"
    resolved_title = title or f"Staple {idx}"
    prod_offers = offers or [_make_offer(offer_id=f"off-{idx}", url=url)]
    best = min(o.effective_price_zar for o in prod_offers)
    high = max(o.effective_price_zar for o in prod_offers)
    return CanonicalProduct(
        product_id=f"prod-{resolved_slug}",
        slug=resolved_slug,
        title=resolved_title,
        brand="Woolworths",
        category=category,
        best_price_zar=best,
        highest_price_zar=high,
        max_savings_zar=round(high - best, 2),
        store_count=len({o.store_id for o in prod_offers}),
        variant_count=1,
        has_verified_drop=False,
        variants=[
            ProductVariant(
                variant_id="var-2-l",
                pack_size_display="2 L",
                unit_quantity=2.0,
                unit_measure="l",
                best_price_zar=best,
                highest_price_zar=high,
                max_savings_zar=round(high - best, 2),
                store_count=len(prod_offers),
                offers=prod_offers,
            )
        ],
        updated_at="2026-12-25T08:00:00+02:00",
    )


def _make_spotlight() -> ActiveSpotlight:
    return ActiveSpotlight(
        slug="back-to-school",
        kicker="This time it's...",
        title="Back to School",
        subtitle="School stationery compared across SA stores.",
        editorial_note="Curated Back to School essentials.",
        queries=["flip file 20 pocket"],
        curated_families=[],
        updated_at="2026-12-25T08:00:00+02:00",
    )


def _make_snapshot(
    snapshot_id: str,
    store_id: str,
    source_url: str,
    raw_title: str,
    brand: str,
    pack_size_raw: str,
    regular_price: float,
    promo_price: float | None = None,
    category_raw: str = "Dairy",
) -> PriceSnapshot:
    return PriceSnapshot(
        snapshot_id=snapshot_id,
        run_id="2026-W52",
        store_id=store_id,
        source_url=source_url,
        raw_title=raw_title,
        brand=brand,
        category_raw=category_raw,
        pack_size_raw=pack_size_raw,
        currency="ZAR",
        regular_price=regular_price,
        promo_price=promo_price,
        in_stock=True,
        fetched_at="2026-12-25T08:00:00+02:00",
    )


class FakeDocRef:
    def __init__(self, collection_name: str, doc_id: str, db: "FakeFirestoreClient") -> None:
        self.collection_name = collection_name
        self.id = doc_id
        self._db = db

    def set(self, data: dict) -> None:
        self._db.set_calls.append((self.collection_name, self.id))
        self._db.store.setdefault(self.collection_name, {})[self.id] = data


class FakeDocSnapshot:
    def __init__(self, doc_id: str, data: dict, reference: FakeDocRef) -> None:
        self.id = doc_id
        self._data = data
        self.reference = reference

    def to_dict(self) -> dict:
        return self._data


class FakeBatch:
    def __init__(self, db: "FakeFirestoreClient") -> None:
        self._db = db
        self._ops: list[tuple[str, FakeDocRef, dict | None]] = []

    def delete(self, ref: FakeDocRef) -> None:
        self._ops.append(("delete", ref, None))

    def set(self, ref: FakeDocRef, data: dict) -> None:
        self._ops.append(("set", ref, data))

    def commit(self) -> None:
        self._db.commit_calls += 1
        for kind, ref, data in self._ops:
            col = self._db.store.setdefault(ref.collection_name, {})
            if kind == "delete":
                self._db.delete_calls.append((ref.collection_name, ref.id))
                col.pop(ref.id, None)
            elif kind == "set" and data is not None:
                self._db.set_calls.append((ref.collection_name, ref.id))
                col[ref.id] = data


class FakeCollection:
    def __init__(self, name: str, db: "FakeFirestoreClient") -> None:
        self._name = name
        self._db = db

    def stream(self) -> list[FakeDocSnapshot]:
        self._db.stream_calls.append(self._name)
        docs = self._db.store.get(self._name, {})
        return [
            FakeDocSnapshot(doc_id, data, FakeDocRef(self._name, doc_id, self._db))
            for doc_id, data in list(docs.items())
        ]

    def document(self, doc_id: str) -> FakeDocRef:
        return FakeDocRef(self._name, doc_id, self._db)


class FakeFirestoreClient:
    def __init__(self, initial: dict[str, dict[str, dict]] | None = None) -> None:
        self.store: dict[str, dict[str, dict]] = {
            "products": dict((initial or {}).get("products", {})),
            "campaigns": dict((initial or {}).get("campaigns", {})),
            "meta": dict((initial or {}).get("meta", {})),
        }
        self.stream_calls: list[str] = []
        self.delete_calls: list[tuple[str, str]] = []
        self.set_calls: list[tuple[str, str]] = []
        self.commit_calls: int = 0

    def collection(self, name: str) -> FakeCollection:
        return FakeCollection(name, self)

    def batch(self) -> FakeBatch:
        return FakeBatch(self)


def _install_fake_firebase(monkeypatch: pytest.MonkeyPatch, fake_db: FakeFirestoreClient) -> None:
    fake_firebase_admin = SimpleNamespace(
        _apps=[],
        initialize_app=lambda cred: fake_firebase_admin._apps.append(cred),
        credentials=SimpleNamespace(Certificate=lambda path: {"cert_path": path}),
        firestore=SimpleNamespace(client=lambda: fake_db),
    )
    monkeypatch.setitem(sys.modules, "firebase_admin", fake_firebase_admin)
    monkeypatch.setitem(sys.modules, "firebase_admin.credentials", fake_firebase_admin.credentials)
    monkeypatch.setitem(sys.modules, "firebase_admin.firestore", fake_firebase_admin.firestore)


def test_publish_rejects_empty_products_before_streaming_or_deleting(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_db = FakeFirestoreClient(
        initial={"products": {"prod-live-1": {"title": "Milk"}, "prod-live-2": {"title": "Eggs"}}}
    )
    _install_fake_firebase(monkeypatch, fake_db)
    spotlight = _make_spotlight()
    spot_prod = _make_product(idx=99, slug="flip-files", title="Flip Files", category="seasonal")

    with pytest.raises(ValueError, match="empty"):
        pf_mod.publish_to_firestore([], spotlight, [spot_prod], "unused-sa.json", "2026-W52")

    with pytest.raises(ValueError, match="empty"):
        pf_mod.publish_to_firestore((p for p in ()), spotlight, [spot_prod], "unused-sa.json", "2026-W52")

    assert fake_db.stream_calls == []
    assert fake_db.delete_calls == []
    assert fake_db.commit_calls == 0
    assert set(fake_db.store["products"].keys()) == {"prod-live-1", "prod-live-2"}


def test_publish_deletes_stale_and_writes_catalog_and_meta(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_db = FakeFirestoreClient(
        initial={
            "products": {
                "prod-stale-1": {"title": "Old 1"},
                "prod-stale-2": {"title": "Old 2"},
                "prod-staple-1": {"title": "Existing"},
            }
        }
    )
    _install_fake_firebase(monkeypatch, fake_db)
    products = [_make_product(1), _make_product(2)]
    spotlight = _make_spotlight()
    spot_products = [_make_product(10, slug="flip-files", title="Flip Files", category="seasonal")]

    counts = pf_mod.publish_to_firestore(
        products=products,
        spotlight=spotlight,
        spotlight_products=spot_products,
        service_account_path="unused-sa.json",
        run_id="2026-W52",
    )

    assert counts == {
        "products": 2,
        "deleted_stale_products": 2,
        "spotlight_products": 1,
    }
    assert set(fake_db.store["products"].keys()) == {"prod-staple-1", "prod-staple-2"}
    assert ("products", "prod-stale-1") in fake_db.delete_calls
    assert ("products", "prod-stale-2") in fake_db.delete_calls
    assert "active" in fake_db.store["campaigns"]
    assert len(fake_db.store["campaigns"]["active"]["products"]) == 1
    assert fake_db.store["meta"]["latest"]["run_id"] == "2026-W52"
    assert fake_db.store["meta"]["latest"]["product_count"] == 2
    assert fake_db.store["meta"]["latest"]["spotlight_slug"] == "back-to-school"
    assert fake_db.store["meta"]["latest"]["currency"] == "ZAR"
    assert fake_db.store["meta"]["latest"]["locale"] == "en-ZA"


def test_publish_never_logs_or_prints_credential_contents(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret_marker = "PRIVATE_KEY_SECRET_DO_NOT_LOG_12345"
    sa_file = tmp_path / "sa.json"
    sa_file.write_text(json.dumps({"private_key": secret_marker}), encoding="utf-8")

    fake_db = FakeFirestoreClient()
    _install_fake_firebase(monkeypatch, fake_db)

    pf_mod.publish_to_firestore(
        products=[_make_product(1)],
        spotlight=_make_spotlight(),
        spotlight_products=[_make_product(2, slug="flip-files", title="Flip Files", category="seasonal")],
        service_account_path=str(sa_file),
        run_id="2026-W52",
    )

    captured = capsys.readouterr()
    assert secret_marker not in captured.out
    assert secret_marker not in captured.err
    assert secret_marker not in caplog.text


def test_run_ci_publish_aborts_on_qa_anomalies(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    session_dir = tmp_path / "session"
    session_dir.mkdir()
    sa_file = tmp_path / "sa.json"
    sa_file.write_text("{}", encoding="utf-8")

    # Non-direct search URL triggers check_direct_urls=True QA anomaly
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "s1",
                "woolworths",
                "https://www.woolworths.co.za/cat?Ntt=milk",
                "Woolworths Full Cream Milk 2L",
                "Woolworths",
                "2L",
                41.99,
            )
        ],
        session_dir / "daily.jsonl",
    )
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "sp1",
                "woolworths",
                "https://www.woolworths.co.za/prod/flip-file/_/A-2001",
                "A4 20 Pocket Flip File",
                "Croxley",
                "20 pocket",
                29.99,
                category_raw="Back to School",
            )
        ],
        session_dir / "spotlight.jsonl",
    )

    publish_calls: list[dict] = []
    monkeypatch.setattr(ci_mod, "publish_to_firestore", lambda **kw: publish_calls.append(kw) or {})

    rc = ci_mod.main(
        [
            "--run-id",
            "2026-W52",
            "--session-dir",
            str(session_dir),
            "--essentials-config",
            str(REPO_ROOT / "contracts/daily_essentials.json"),
            "--spotlight-config",
            str(REPO_ROOT / "contracts/active_spotlight.json"),
            "--min-products",
            "1",
            "--service-account",
            str(sa_file),
        ]
    )

    assert rc == 1
    assert publish_calls == []


def test_run_ci_publish_aborts_when_products_exceed_100(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    session_dir = tmp_path / "session"
    session_dir.mkdir()
    sa_file = tmp_path / "sa.json"
    sa_file.write_text("{}", encoding="utf-8")

    too_many = [_make_product(i, slug=f"staple-{i}", title=f"Staple {i}") for i in range(1, 102)]
    spot = [_make_product(100, slug="flip-files", title="Flip Files", category="seasonal")]

    def fake_build(snaps, **kwargs):
        if kwargs.get("prioritize_seasonal"):
            return spot, []
        return too_many, []

    publish_calls: list[dict] = []
    monkeypatch.setattr(ci_mod, "build_canonical_products", fake_build)
    monkeypatch.setattr(ci_mod, "publish_to_firestore", lambda **kw: publish_calls.append(kw) or {})

    rc = ci_mod.main(
        [
            "--run-id",
            "2026-W52",
            "--session-dir",
            str(session_dir),
            "--essentials-config",
            str(REPO_ROOT / "contracts/daily_essentials.json"),
            "--spotlight-config",
            str(REPO_ROOT / "contracts/active_spotlight.json"),
            "--min-products",
            "1",
            "--service-account",
            str(sa_file),
        ]
    )

    assert rc == 1
    assert publish_calls == []


def test_run_ci_publish_aborts_when_products_empty_or_below_min(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    session_dir = tmp_path / "session"
    session_dir.mkdir()
    sa_file = tmp_path / "sa.json"
    sa_file.write_text("{}", encoding="utf-8")

    write_snapshots_jsonl(
        [
            _make_snapshot(
                "sp1",
                "woolworths",
                "https://www.woolworths.co.za/prod/flip-file/_/A-2001",
                "A4 20 Pocket Flip File",
                "Croxley",
                "20 pocket",
                29.99,
                category_raw="Back to School",
            )
        ],
        session_dir / "spotlight.jsonl",
    )

    publish_calls: list[dict] = []
    monkeypatch.setattr(ci_mod, "publish_to_firestore", lambda **kw: publish_calls.append(kw) or {})

    # Empty daily products, even with min-products=0
    rc_empty = ci_mod.main(
        [
            "--run-id",
            "2026-W52",
            "--session-dir",
            str(session_dir),
            "--essentials-config",
            str(REPO_ROOT / "contracts/daily_essentials.json"),
            "--spotlight-config",
            str(REPO_ROOT / "contracts/active_spotlight.json"),
            "--min-products",
            "0",
            "--service-account",
            str(sa_file),
        ]
    )
    assert rc_empty == 1
    assert publish_calls == []

    # 1 product collected when min-products=8
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "s1",
                "woolworths",
                "https://www.woolworths.co.za/prod/milk/_/A-1001",
                "Woolworths Full Cream Milk 2L",
                "Woolworths",
                "2L",
                41.99,
            )
        ],
        session_dir / "daily.jsonl",
    )
    rc_below = ci_mod.main(
        [
            "--run-id",
            "2026-W52",
            "--session-dir",
            str(session_dir),
            "--essentials-config",
            str(REPO_ROOT / "contracts/daily_essentials.json"),
            "--spotlight-config",
            str(REPO_ROOT / "contracts/active_spotlight.json"),
            "--min-products",
            "8",
            "--service-account",
            str(sa_file),
        ]
    )
    assert rc_below == 1
    assert publish_calls == []


def test_run_ci_publish_aborts_when_spotlight_products_empty(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    session_dir = tmp_path / "session"
    session_dir.mkdir()
    sa_file = tmp_path / "sa.json"
    sa_file.write_text("{}", encoding="utf-8")

    write_snapshots_jsonl(
        [
            _make_snapshot(
                "s1",
                "woolworths",
                "https://www.woolworths.co.za/prod/milk/_/A-1001",
                "Woolworths Full Cream Milk 2L",
                "Woolworths",
                "2L",
                41.99,
            )
        ],
        session_dir / "daily.jsonl",
    )
    # No spotlight.jsonl and no spotlight-matching items in daily.jsonl

    publish_calls: list[dict] = []
    monkeypatch.setattr(ci_mod, "publish_to_firestore", lambda **kw: publish_calls.append(kw) or {})

    rc = ci_mod.main(
        [
            "--run-id",
            "2026-W52",
            "--session-dir",
            str(session_dir),
            "--essentials-config",
            str(REPO_ROOT / "contracts/daily_essentials.json"),
            "--spotlight-config",
            str(REPO_ROOT / "contracts/active_spotlight.json"),
            "--min-products",
            "1",
            "--service-account",
            str(sa_file),
        ]
    )

    assert rc == 1
    assert publish_calls == []


def test_run_ci_publish_aborts_when_active_campaign_oversized(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    session_dir = tmp_path / "session"
    session_dir.mkdir()
    sa_file = tmp_path / "sa.json"
    sa_file.write_text("{}", encoding="utf-8")

    daily = [_make_product(1, slug="full-cream-milk", title="Full Cream Milk")]
    # Construct spotlight payload >= 900_000 bytes
    huge_title = "Flip File " + ("X" * 200_000)
    oversized_spot = [
        _make_product(
            i,
            slug=f"flip-files-{i}",
            title=huge_title,
            category="seasonal",
        )
        for i in range(1, 6)
    ]

    def fake_build(snaps, **kwargs):
        if kwargs.get("prioritize_seasonal"):
            return oversized_spot, []
        return daily, []

    publish_calls: list[dict] = []
    monkeypatch.setattr(ci_mod, "build_canonical_products", fake_build)
    monkeypatch.setattr(ci_mod, "publish_to_firestore", lambda **kw: publish_calls.append(kw) or {})

    rc = ci_mod.main(
        [
            "--run-id",
            "2026-W52",
            "--session-dir",
            str(session_dir),
            "--essentials-config",
            str(REPO_ROOT / "contracts/daily_essentials.json"),
            "--spotlight-config",
            str(REPO_ROOT / "contracts/active_spotlight.json"),
            "--min-products",
            "1",
            "--service-account",
            str(sa_file),
        ]
    )

    assert rc == 1
    assert publish_calls == []


def test_run_ci_publish_session_dir_isolates_from_legacy_snapshots_and_manual(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)

    # Legacy files that MUST be ignored when --session-dir is passed
    legacy_snap_dir = tmp_path / "data" / "snapshots"
    legacy_snap_dir.mkdir(parents=True)
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "legacy-wmt",
                "walmart_sa",
                "https://www.massmart.co.za/legacy/leaflet.pdf",
                "Omo Auto Washing Powder 2kg",
                "Omo",
                "2kg",
                89.99,
            )
        ],
        legacy_snap_dir / "walmart_leaflet.jsonl",
    )
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "legacy-spot",
                "woolworths",
                "https://www.woolworths.co.za/prod/pencil-case/_/A-9999",
                "Legacy School Pencil Case",
                "Croxley",
                "1 pack",
                79.99,
                category_raw="Back to School",
            )
        ],
        legacy_snap_dir / "spotlight_back-to-school.jsonl",
    )
    legacy_manual_dir = tmp_path / "data" / "manual"
    legacy_manual_dir.mkdir(parents=True)
    (legacy_manual_dir / "legacy.csv").write_text(
        "store_id,source_url,raw_title,brand,category_raw,pack_size_raw,regular_price,promo_price\n"
        "checkers,https://www.checkers.co.za/prod/beans,Koo Baked Beans 410g,Koo,Pantry,410g,19.99,14.99\n",
        encoding="utf-8",
    )

    # Fresh Colab session dir
    session_dir = tmp_path / "session_2026-W52"
    session_dir.mkdir()
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "ses-daily",
                "woolworths",
                "https://www.woolworths.co.za/prod/milk/_/A-1001",
                "Woolworths Full Cream Milk 2L",
                "Woolworths",
                "2L",
                41.99,
                promo_price=34.99,
            )
        ],
        session_dir / "daily.jsonl",
    )
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "ses-wmt",
                "walmart_sa",
                "https://www.massmart.co.za/2026/leaflet.pdf",
                "Tastic Long Grain Parboiled Rice 2kg",
                "Tastic",
                "2kg",
                59.99,
            )
        ],
        session_dir / "walmart_leaflet.jsonl",
    )
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "ses-brochure",
                "checkers",
                "https://www.checkers.co.za/brochures/weekly.pdf",
                "Sunfoil Pure Sunflower Oil 2L",
                "Sunfoil",
                "2L",
                69.99,
            )
        ],
        session_dir / "brochures.jsonl",
    )
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "ses-spot",
                "waltons",
                "https://www.waltons.co.za/prod/flip-file-20-pocket",
                "Croxley A4 20 Pocket Flip File",
                "Croxley",
                "20 pocket",
                29.99,
                category_raw="Back to School",
            )
        ],
        session_dir / "spotlight.jsonl",
    )

    sa_file = tmp_path / "sa.json"
    sa_file.write_text("{}", encoding="utf-8")

    captured_publish: list[dict] = []

    def fake_publish(**kw):
        captured_publish.append(kw)
        return {"products": len(kw["products"]), "deleted_stale_products": 0, "spotlight_products": len(kw["spotlight_products"])}

    monkeypatch.setattr(ci_mod, "publish_to_firestore", fake_publish)

    rc = ci_mod.main(
        [
            "--run-id",
            "2026-W52",
            "--session-dir",
            str(session_dir),
            "--essentials-config",
            str(REPO_ROOT / "contracts/daily_essentials.json"),
            "--spotlight-config",
            str(REPO_ROOT / "contracts/active_spotlight.json"),
            "--min-products",
            "3",
            "--service-account",
            str(sa_file),
        ]
    )

    assert rc == 0
    assert len(captured_publish) == 1
    pub_slugs = {p.slug for p in captured_publish[0]["products"]}
    spot_slugs = {p.slug for p in captured_publish[0]["spotlight_products"]}

    # Strictly from session_dir (daily + walmart_leaflet + brochures + spotlight)
    assert pub_slugs == {"full-cream-milk", "parboiled-rice", "cooking-oil"}
    assert spot_slugs == {"flip-files"}
    # Legacy snapshots & manual CSV were NOT merged
    assert "washing-powder" not in pub_slugs
    assert "baked-beans" not in pub_slugs
    assert "pencil-cases" not in spot_slugs

    out = capsys.readouterr().out
    assert "Uncovered daily essentials (informational):" in out


def test_run_ci_publish_legacy_flags_and_brochures_dry_run(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    daily_file = tmp_path / "daily.jsonl"
    brochure_file = tmp_path / "brochures.jsonl"
    spot_file = tmp_path / "spotlight.jsonl"

    write_snapshots_jsonl(
        [
            _make_snapshot(
                "d1",
                "woolworths",
                "https://www.woolworths.co.za/prod/milk/_/A-1001",
                "Woolworths Full Cream Milk 2L",
                "Woolworths",
                "2L",
                41.99,
            )
        ],
        daily_file,
    )
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "b1",
                "walmart_sa",
                "https://www.massmart.co.za/2026/brochure.pdf",
                "Sunfoil Pure Sunflower Oil 2L",
                "Sunfoil",
                "2L",
                69.99,
            )
        ],
        brochure_file,
    )
    write_snapshots_jsonl(
        [
            _make_snapshot(
                "sp1",
                "waltons",
                "https://www.waltons.co.za/prod/flip-file-20-pocket",
                "Croxley A4 20 Pocket Flip File",
                "Croxley",
                "20 pocket",
                29.99,
                category_raw="Back to School",
            )
        ],
        spot_file,
    )

    publish_calls: list[dict] = []
    monkeypatch.setattr(ci_mod, "publish_to_firestore", lambda **kw: publish_calls.append(kw) or {})

    rc = ci_mod.main(
        [
            "--run-id",
            "2026-W52",
            "--daily",
            str(daily_file),
            "--walmart",
            str(tmp_path / "nonexistent_walmart.jsonl"),
            "--brochures",
            str(brochure_file),
            "--spotlight",
            str(spot_file),
            "--manual-dir",
            str(tmp_path / "empty_manual"),
            "--essentials-config",
            str(REPO_ROOT / "contracts/daily_essentials.json"),
            "--spotlight-config",
            str(REPO_ROOT / "contracts/active_spotlight.json"),
            "--min-products",
            "2",
        ]
    )

    assert rc == 0
    assert publish_calls == []
    assert "dry run complete" in capsys.readouterr().out


def test_qa_flags_pack_unit_and_price_anomalies() -> None:
    from pipeline.qa import generate_qa_report

    bad_offer = StoreOffer(
        offer_id="off-bad",
        store_id="woolworths",
        store_name="Woolworths",
        product_url="https://www.woolworths.co.za/cat?foo=1&Ntt=milk",
        raw_title="Bad Milk 2L",
        brand="Woolworths",
        regular_price_zar=20.0,
        promo_price_zar=0.5,
        effective_price_zar=0.5,
        unit_price_zar=None,
        unit_price_label=None,
        discount_pct=85.0,
        in_stock=True,
        last_verified_at="2026-12-25T08:00:00+02:00",
    )
    prod = _make_product(1, slug="full-cream-milk", title="Full Cream Milk", offers=[bad_offer])
    report = generate_qa_report([prod], [], check_direct_urls=True, expected_slugs=())

    assert len(report.anomalies) == 4
    assert any("High discount" in a for a in report.anomalies)
    assert any("Suspicious low price" in a for a in report.anomalies)
    assert any("unit price" in a for a in report.anomalies)
    assert any("Non-direct search URL" in a for a in report.anomalies)

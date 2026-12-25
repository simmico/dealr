"""Batch publisher for writing cleaned Dealr catalogs and active spotlight into Cloud Firestore."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Iterable

from contracts.python.models import ActiveSpotlight, CanonicalProduct

SAST = timezone(timedelta(hours=2))


def publish_to_firestore(
    products: Iterable[CanonicalProduct],
    spotlight: ActiveSpotlight,
    spotlight_products: Iterable[CanonicalProduct],
    service_account_path: str,
    run_id: str,
) -> dict[str, int]:
    """Publish validated CanonicalProduct docs and active spotlight to Cloud Firestore."""
    product_list = list(products)
    if not product_list:
        raise ValueError("Refusing to publish empty products catalog; existing /products will not be modified.")
    spotlight_list = list(spotlight_products)

    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        cred = credentials.Certificate(service_account_path)
        firebase_admin.initialize_app(cred)

    db = firestore.client()
    now_iso = datetime.now(SAST).isoformat(timespec="seconds")

    new_ids = {prod.product_id for prod in product_list}
    existing_docs = list(db.collection("products").stream())
    stale_refs = [doc.reference for doc in existing_docs if doc.id not in new_ids]

    for start in range(0, len(stale_refs), 400):
        del_batch = db.batch()
        for ref in stale_refs[start : start + 400]:
            del_batch.delete(ref)
        del_batch.commit()

    for start in range(0, len(product_list), 400):
        batch = db.batch()
        for prod in product_list[start : start + 400]:
            ref = db.collection("products").document(prod.product_id)
            batch.set(ref, prod.model_dump())
        batch.commit()

    # Store the single active seasonal spotlight + its dedicated scraped items under /campaigns/active
    db.collection("campaigns").document("active").set(
        {
            **spotlight.model_dump(),
            "products": [p.model_dump() for p in spotlight_list],
            "updated_at": now_iso,
        }
    )

    db.collection("meta").document("latest").set(
        {
            "run_id": run_id,
            "product_count": len(product_list),
            "spotlight_slug": spotlight.slug,
            "updated_at": now_iso,
            "currency": "ZAR",
            "locale": "en-ZA",
        }
    )

    return {
        "products": len(product_list),
        "deleted_stale_products": len(stale_refs),
        "spotlight_products": len(spotlight_list),
    }

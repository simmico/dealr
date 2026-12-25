/**
 * Catalog loader: reads live weekly data from Cloud Firestore via the official
 * Firestore REST API (avoids iOS Safari WebChannel streaming stalls), caches
 * the last live response in localStorage for instant repeat renders, and uses
 * long-polling-enabled Firestore SDK for write-only Request submissions.
 */

import { initializeApp, getApps } from "firebase/app";
import {
  initializeFirestore,
  getFirestore,
  collection,
  addDoc,
  serverTimestamp,
  type Firestore,
} from "firebase/firestore";

import type {
  ActiveSpotlight,
  CanonicalProduct,
  CatalogMeta,
  DealrCatalog,
} from "../types";

const REQUEST_TIMEOUT_MS = 15000;
const RETRY_DELAY_MS = 600;
const CACHE_STORAGE_KEY = "dealr.catalog_cache.v1";

let cachedDb: Firestore | null = null;

function hasFirebaseConfig(): boolean {
  return Boolean(
    import.meta.env.VITE_FIREBASE_API_KEY &&
      import.meta.env.VITE_FIREBASE_PROJECT_ID
  );
}

function getFirebaseDb(): Firestore {
  if (cachedDb) return cachedDb;
  const app =
    getApps().length > 0
      ? getApps()[0]
      : initializeApp({
          apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
          authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
          projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
          storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
          messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
          appId: import.meta.env.VITE_FIREBASE_APP_ID,
        });

  try {
    cachedDb = initializeFirestore(app, {
      experimentalAutoDetectLongPolling: true,
    });
  } catch {
    cachedDb = getFirestore(app);
  }
  return cachedDb;
}

type FirestoreRestValue =
  | { nullValue: null }
  | { booleanValue: boolean }
  | { integerValue: string }
  | { doubleValue: number }
  | { timestampValue: string }
  | { stringValue: string }
  | { arrayValue: { values?: FirestoreRestValue[] } }
  | { mapValue: { fields?: Record<string, FirestoreRestValue> } };

function decodeFirestoreValue(val: FirestoreRestValue | undefined): unknown {
  if (!val || "nullValue" in val) return null;
  if ("stringValue" in val) return val.stringValue;
  if ("booleanValue" in val) return val.booleanValue;
  if ("integerValue" in val) return Number(val.integerValue);
  if ("doubleValue" in val) return Number(val.doubleValue);
  if ("timestampValue" in val) return val.timestampValue;
  if ("arrayValue" in val) {
    return (val.arrayValue.values ?? []).map((item) =>
      decodeFirestoreValue(item)
    );
  }
  if ("mapValue" in val) {
    return decodeFirestoreFields(val.mapValue.fields);
  }
  return null;
}

function decodeFirestoreFields(
  fields: Record<string, FirestoreRestValue> | undefined
): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  if (!fields) return out;
  for (const [key, value] of Object.entries(fields)) {
    out[key] = decodeFirestoreValue(value);
  }
  return out;
}

async function fetchJsonWithTimeout<T>(url: string, ms: number): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), ms);
  try {
    const res = await fetch(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      signal: controller.signal,
    });
    if (!res.ok) {
      throw new Error(`Firestore REST HTTP ${res.status}`);
    }
    return (await res.json()) as T;
  } finally {
    window.clearTimeout(timer);
  }
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

export function getCachedDealrCatalog(): DealrCatalog | null {
  try {
    const raw = window.localStorage.getItem(CACHE_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as DealrCatalog;
    if (
      parsed &&
      Array.isArray(parsed.products) &&
      parsed.products.length > 0
    ) {
      return parsed;
    }
    return null;
  } catch {
    return null;
  }
}

function saveCachedDealrCatalog(catalog: DealrCatalog): void {
  try {
    window.localStorage.setItem(CACHE_STORAGE_KEY, JSON.stringify(catalog));
  } catch {
    // Ignore storage quota errors in private browsing modes
  }
}

async function fetchCatalogOnce(): Promise<DealrCatalog> {
  if (!hasFirebaseConfig()) {
    throw new Error("Firebase web configuration is missing.");
  }

  const projectId = encodeURIComponent(import.meta.env.VITE_FIREBASE_PROJECT_ID);
  const apiKey = encodeURIComponent(import.meta.env.VITE_FIREBASE_API_KEY);
  const base = `https://firestore.googleapis.com/v1/projects/${projectId}/databases/(default)/documents`;

  const [productsJson, activeJson, metaJson] = await Promise.all([
    fetchJsonWithTimeout<{
      documents?: Array<{ fields?: Record<string, FirestoreRestValue> }>;
    }>(`${base}/products?pageSize=50&key=${apiKey}`, REQUEST_TIMEOUT_MS),
    fetchJsonWithTimeout<{
      fields?: Record<string, FirestoreRestValue>;
    }>(`${base}/campaigns/active?key=${apiKey}`, REQUEST_TIMEOUT_MS).catch(
      () => null
    ),
    fetchJsonWithTimeout<{
      fields?: Record<string, FirestoreRestValue>;
    }>(`${base}/meta/latest?key=${apiKey}`, REQUEST_TIMEOUT_MS).catch(
      () => null
    ),
  ]);

  const products = (productsJson.documents ?? [])
    .map((d) => decodeFirestoreFields(d.fields) as unknown as CanonicalProduct)
    .filter((p) => Boolean(p && p.product_id && p.title));

  if (products.length === 0) {
    throw new Error("Firestore returned zero products.");
  }

  const activeData = activeJson?.fields
    ? (decodeFirestoreFields(activeJson.fields) as unknown as ActiveSpotlight & {
        products?: CanonicalProduct[];
      })
    : null;

  const fallbackMeta: CatalogMeta = {
    run_id: "",
    updated_at: new Date().toISOString(),
    currency: "ZAR",
    locale: "en-ZA",
    product_count: products.length,
    variant_count: 0,
    offer_count: 0,
    verified_drops: 0,
  };

  const meta = metaJson?.fields
    ? (decodeFirestoreFields(metaJson.fields) as unknown as CatalogMeta)
    : fallbackMeta;

  const catalog: DealrCatalog = {
    meta,
    spotlight: activeData,
    spotlight_products: activeData?.products ?? [],
    products,
    source: "firestore",
  };

  saveCachedDealrCatalog(catalog);
  return catalog;
}

export async function loadDealrCatalog(): Promise<DealrCatalog> {
  let lastError: unknown = null;
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      return await fetchCatalogOnce();
    } catch (err) {
      lastError = err;
      console.warn(
        `[dealr] Firestore catalog load attempt ${attempt + 1} failed:`,
        err
      );
      if (attempt === 0) {
        await sleep(RETRY_DELAY_MS);
      }
    }
  }
  throw lastError instanceof Error
    ? lastError
    : new Error("Failed to load Dealr catalog.");
}

export type DealrRequestType = "store" | "product" | "theme";

export interface DealrRequestPayload {
  type: DealrRequestType;
  name: string;
  note: string;
  email: string;
  source_path: string;
}

export async function submitDealrRequest(
  payload: DealrRequestPayload
): Promise<void> {
  if (!hasFirebaseConfig()) {
    throw new Error("Firebase web configuration is missing.");
  }

  const db = getFirebaseDb();
  await addDoc(collection(db, "requests"), {
    type: payload.type,
    name: payload.name.trim().slice(0, 120),
    note: payload.note.trim().slice(0, 500),
    email: payload.email.trim().slice(0, 160),
    source_path: payload.source_path.slice(0, 120),
    created_at: serverTimestamp(),
  });
}

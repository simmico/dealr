/**
 * Catalog loader: reads bounded queries directly from Cloud Firestore.
 * Retries once on transient failures and surfaces an error state rather than
 * falling back to stale local seed data.
 */

import { initializeApp, getApps } from "firebase/app";
import {
  getFirestore,
  collection,
  getDocs,
  doc,
  getDoc,
  addDoc,
  serverTimestamp,
  query,
  limit,
} from "firebase/firestore";
import { initializeAppCheck, ReCaptchaV3Provider } from "firebase/app-check";

import type {
  ActiveSpotlight,
  CanonicalProduct,
  CatalogMeta,
  DealrCatalog,
} from "../types";

function hasFirebaseConfig(): boolean {
  return Boolean(
    import.meta.env.VITE_FIREBASE_API_KEY &&
      import.meta.env.VITE_FIREBASE_PROJECT_ID
  );
}

const FIRESTORE_TIMEOUT_MS = 12000;
const RETRY_DELAY_MS = 800;

let appCheckInitialized = false;

function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const timer = window.setTimeout(() => {
      reject(new Error("Firestore request timed out"));
    }, ms);
    promise
      .then((value) => {
        window.clearTimeout(timer);
        resolve(value);
      })
      .catch((err) => {
        window.clearTimeout(timer);
        reject(err);
      });
  });
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

async function fetchCatalogOnce(): Promise<DealrCatalog> {
  if (!hasFirebaseConfig()) {
    throw new Error("Firebase web configuration is missing.");
  }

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

  const appCheckKey = import.meta.env.VITE_FIREBASE_APPCHECK_SITE_KEY;
  if (appCheckKey && !appCheckInitialized) {
    try {
      initializeAppCheck(app, {
        provider: new ReCaptchaV3Provider(appCheckKey),
        isTokenAutoRefreshEnabled: true,
      });
      appCheckInitialized = true;
    } catch (err) {
      console.warn("[dealr] App Check initialisation skipped:", err);
    }
  }

  const db = getFirestore(app);
  const [productsSnap, activeSpotlightSnap, metaSnap] = await withTimeout(
    Promise.all([
      getDocs(query(collection(db, "products"), limit(100))),
      getDoc(doc(db, "campaigns", "active")),
      getDoc(doc(db, "meta", "latest")),
    ]),
    FIRESTORE_TIMEOUT_MS
  );

  const products = productsSnap.docs.map((d) => d.data() as CanonicalProduct);
  if (products.length === 0) {
    throw new Error("Firestore returned zero products.");
  }

  const activeData = activeSpotlightSnap.exists()
    ? (activeSpotlightSnap.data() as ActiveSpotlight & {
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

  return {
    meta: (metaSnap.exists() ? metaSnap.data() : fallbackMeta) as CatalogMeta,
    spotlight: activeData,
    spotlight_products: activeData?.products ?? [],
    products,
    source: "firestore",
  };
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

  const db = getFirestore(app);
  await withTimeout(
    addDoc(collection(db, "requests"), {
      type: payload.type,
      name: payload.name.trim().slice(0, 120),
      note: payload.note.trim().slice(0, 500),
      email: payload.email.trim().slice(0, 160),
      source_path: payload.source_path.slice(0, 120),
      created_at: serverTimestamp(),
    }),
    FIRESTORE_TIMEOUT_MS
  );
}

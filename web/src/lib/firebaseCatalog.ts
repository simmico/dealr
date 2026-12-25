/**
 * Catalog loader: reads bounded queries from Cloud Firestore when configured,
 * and falls back cleanly to the local pipeline seed catalog for dev and previews.
 */

import { initializeApp, getApps } from "firebase/app";
import {
  getFirestore,
  collection,
  getDocs,
  doc,
  getDoc,
  query,
  limit,
} from "firebase/firestore";
import { initializeAppCheck, ReCaptchaV3Provider } from "firebase/app-check";

import seedCatalog from "../data/seedCatalog.json";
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

function localFallback(): DealrCatalog {
  return {
    meta: seedCatalog.meta as CatalogMeta,
    spotlight: seedCatalog.spotlight as ActiveSpotlight,
    spotlight_products: seedCatalog.spotlight_products as CanonicalProduct[],
    products: seedCatalog.products as CanonicalProduct[],
    source: "local-seed",
  };
}

const FIRESTORE_TIMEOUT_MS = 12000;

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

export async function loadDealrCatalog(): Promise<DealrCatalog> {
  if (!hasFirebaseConfig()) {
    return localFallback();
  }

  try {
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
    if (appCheckKey) {
      initializeAppCheck(app, {
        provider: new ReCaptchaV3Provider(appCheckKey),
        isTokenAutoRefreshEnabled: true,
      });
    }

    const db = getFirestore(app);
    const [productsSnap, activeSpotlightSnap, metaSnap] = await withTimeout(
      Promise.all([
        getDocs(query(collection(db, "products"), limit(50))),
        getDoc(doc(db, "campaigns", "active")),
        getDoc(doc(db, "meta", "latest")),
      ]),
      FIRESTORE_TIMEOUT_MS
    );

    const products = productsSnap.docs.map((d) => d.data() as CanonicalProduct);
    if (products.length === 0) {
      return localFallback();
    }

    const fallback = localFallback();
    const activeData = activeSpotlightSnap.exists()
      ? (activeSpotlightSnap.data() as ActiveSpotlight & {
          products?: CanonicalProduct[];
        })
      : null;

    return {
      meta: (metaSnap.exists() ? metaSnap.data() : fallback.meta) as CatalogMeta,
      spotlight: activeData ?? fallback.spotlight,
      spotlight_products: activeData?.products ?? fallback.spotlight_products,
      products,
      source: "firestore",
    };
  } catch {
    return localFallback();
  }
}

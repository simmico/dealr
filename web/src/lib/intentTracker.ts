/**
 * Anonymous shopping-list export tracker.
 * Fires ONLY when a shopper explicitly Downloads PDF, Copies, or Shares their list.
 * Writes a strictly validated, PII-free intent event to Cloud Firestore (/intent_events)
 * for aggregated brand and retailer demand reporting in Google Colab.
 */

import type { ShoppingListItem } from "../types";

export type ExportAction = "download_pdf" | "copy" | "share";

function hasFirebaseConfig(): boolean {
  return Boolean(
    import.meta.env.VITE_FIREBASE_API_KEY &&
      import.meta.env.VITE_FIREBASE_PROJECT_ID
  );
}

function getSastTimeParts(now: Date): {
  date_sast: string;
  year_month: string;
  hour_sast: number;
  day_of_week: string;
} {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Africa/Johannesburg",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    hour12: false,
    weekday: "long",
  }).formatToParts(now);

  const get = (type: string) =>
    parts.find((p) => p.type === type)?.value ?? "";
  const year = get("year");
  const month = get("month");
  const day = get("day");
  const rawHour = Number.parseInt(get("hour"), 10);
  const hour_sast = Number.isNaN(rawHour) ? 0 : rawHour % 24;
  const day_of_week = get("weekday") || "Monday";

  return {
    date_sast: `${year}-${month}-${day}`,
    year_month: `${year}-${month}`,
    hour_sast,
    day_of_week,
  };
}

export async function trackShoppingListExport(
  action: ExportAction,
  items: ShoppingListItem[]
): Promise<void> {
  if (items.length === 0) return;

  const now = new Date();
  const sast = getSastTimeParts(now);
  const stores = Array.from(new Set(items.map((i) => i.store_id))).slice(0, 10);
  const itemCount = items.reduce((sum, i) => sum + i.quantity, 0);
  const estimatedTotal =
    Math.round(
      items.reduce((sum, i) => sum + i.unit_price_zar * i.quantity, 0) * 100
    ) / 100;

  const payload = {
    action,
    item_count: Math.min(200, Math.max(1, itemCount)),
    store_count: stores.length,
    estimated_total_zar: Math.min(100000, Math.max(0, estimatedTotal)),
    stores,
    items: items.slice(0, 100).map((item) => ({
      product_id: item.product_id,
      product_title: item.product_title,
      pack_size: item.pack_size_display,
      store_id: item.store_id,
      quantity: item.quantity,
      unit_price_zar: item.unit_price_zar,
    })),
    created_at: now.toISOString(),
    date_sast: sast.date_sast,
    year_month: sast.year_month,
    hour_sast: sast.hour_sast,
    day_of_week: sast.day_of_week,
  };

  if (!hasFirebaseConfig()) {
    return;
  }

  try {
    const [{ initializeApp, getApps }, { addDoc, collection, getFirestore }] =
      await Promise.all([
        import("firebase/app"),
        import("firebase/firestore"),
      ]);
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
    await addDoc(collection(db, "intent_events"), payload);
  } catch {
    // Tracking must never block or degrade the user's Copy, Share, or PDF export.
  }
}

/** Store-grouped shopping list formatting (Copy, Web Share, and Editorial PDF). */

import type { ShoppingListItem } from "../types";
import { SITE_URL } from "./config";

export interface StoreGroup {
  store_id: string;
  store_name: string;
  items: ShoppingListItem[];
  subtotal_zar: number;
}

export function formatZar(amount: number): string {
  return `R${amount.toFixed(2)}`;
}

export function groupItemsByStore(items: ShoppingListItem[]): StoreGroup[] {
  const map = new Map<string, StoreGroup>();
  for (const item of items) {
    const existing = map.get(item.store_id);
    const lineTotal = item.unit_price_zar * item.quantity;
    if (existing) {
      existing.items.push(item);
      existing.subtotal_zar = Math.round((existing.subtotal_zar + lineTotal) * 100) / 100;
    } else {
      map.set(item.store_id, {
        store_id: item.store_id,
        store_name: item.store_name,
        items: [item],
        subtotal_zar: Math.round(lineTotal * 100) / 100,
      });
    }
  }
  return Array.from(map.values()).sort((a, b) => a.store_name.localeCompare(b.store_name));
}

export function buildPlainTextList(items: ShoppingListItem[]): string {
  const groups = groupItemsByStore(items);
  const grandTotal = groups.reduce((acc, g) => acc + g.subtotal_zar, 0);
  const lines: string[] = [
    "DEALR SHOPPING LIST (ZAR)",
    `Total estimated basket: ${formatZar(grandTotal)}`,
    "",
  ];

  for (const group of groups) {
    lines.push(`${group.store_name.toUpperCase()} (${formatZar(group.subtotal_zar)})`);
    for (const item of group.items) {
      const loyalty = item.loyalty_program ? ` [${item.loyalty_program}]` : "";
      const dealNote = item.multibuy_qty
        ? ` - Deal: ${item.multibuy_qty} for ${formatZar(item.unit_price_zar)}`
        : "";
      const lineTotal = formatZar(item.unit_price_zar * item.quantity);
      lines.push(
        `- ${item.quantity}x ${item.product_title} (${item.pack_size_display})${dealNote} - ${lineTotal}${loyalty}`
      );
    }
    lines.push("");
  }

  lines.push(`Organised by store with dealr (${SITE_URL}).`);
  return lines.join("\n");
}

type JsPdfCtor = (typeof import("jspdf"))["jsPDF"];
let cachedJsPdfPromise: Promise<JsPdfCtor> | null = null;

export function preloadPdfLibrary(): Promise<JsPdfCtor> {
  if (!cachedJsPdfPromise) {
    cachedJsPdfPromise = import("jspdf").then((mod) => mod.jsPDF);
  }
  return cachedJsPdfPromise;
}

export function isMobileFileShareSupported(): boolean {
  if (typeof window === "undefined" || typeof navigator === "undefined") {
    return false;
  }
  const isCoarsePointer =
    typeof window.matchMedia === "function" &&
    window.matchMedia("(pointer: coarse)").matches;
  return isCoarsePointer && typeof navigator.canShare === "function" && typeof navigator.share === "function";
}

export function buildWhatsAppShareUrl(items: ShoppingListItem[]): string {
  return `https://wa.me/?text=${encodeURIComponent(buildPlainTextList(items))}`;
}

export async function buildShoppingListPdf(items: ShoppingListItem[]) {
  const jsPDF = await preloadPdfLibrary();
  const groups = groupItemsByStore(items);
  const grandTotal = groups.reduce((acc, g) => acc + g.subtotal_zar, 0);
  const pdf = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });

  let y = 20;
  const left = 18;
  const right = 192;

  pdf.setTextColor(43, 33, 35);
  pdf.setFont("times", "normal");
  pdf.setFontSize(22);
  pdf.text("dealr shopping list", left, y);

  pdf.setFont("helvetica", "normal");
  pdf.setFontSize(9.5);
  pdf.setTextColor(110, 90, 93);
  y += 6;
  const dateLabel = new Date().toLocaleDateString("en-ZA", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
  pdf.text(
    `Prepared ${dateLabel} (ZAR)   |   Estimated total: ${formatZar(grandTotal)}   |   ${SITE_URL}`,
    left,
    y
  );

  y += 4;
  pdf.setDrawColor(234, 220, 217);
  pdf.setLineWidth(0.3);
  pdf.line(left, y, right, y);
  y += 9;

  for (const group of groups) {
    if (y > 265) {
      pdf.addPage();
      y = 20;
    }

    pdf.setTextColor(43, 33, 35);
    pdf.setFont("helvetica", "bold");
    pdf.setFontSize(11);
    pdf.text(group.store_name, left, y);
    pdf.text(formatZar(group.subtotal_zar), right, y, { align: "right" });
    y += 2.5;
    pdf.setDrawColor(234, 220, 217);
    pdf.line(left, y, right, y);
    y += 6;

    pdf.setFont("helvetica", "normal");
    pdf.setFontSize(10);

    for (const item of group.items) {
      if (y > 274) {
        pdf.addPage();
        y = 20;
      }

      // Crisp 3.5mm tick box
      pdf.setDrawColor(110, 90, 93);
      pdf.rect(left, y - 3.2, 3.5, 3.5);

      pdf.setTextColor(43, 33, 35);
      const label = `${item.quantity}x ${item.product_title}`;
      pdf.text(label, left + 6, y);

      const lineTotal = formatZar(item.unit_price_zar * item.quantity);
      pdf.text(lineTotal, right, y, { align: "right" });
      y += 4.5;

      const metaParts = [item.pack_size_display];
      if (item.multibuy_qty) {
        metaParts.push(`Deal: ${item.multibuy_qty} for ${formatZar(item.unit_price_zar)}`);
      }
      if (item.loyalty_program) {
        metaParts.push(
          item.loyalty_program.toLowerCase().includes("card")
            ? item.loyalty_program
            : `${item.loyalty_program} card`
        );
      }
      if (item.promo_label) metaParts.push(item.promo_label);

      pdf.setFontSize(8.5);
      pdf.setTextColor(110, 90, 93);
      pdf.text(metaParts.join("  |  "), left + 6, y);
      pdf.setFontSize(10);
      y += 6.5;
    }

    y += 4;
  }

  return pdf;
}

export async function downloadShoppingListPdf(
  items: ShoppingListItem[]
): Promise<void> {
  const pdf = await buildShoppingListPdf(items);
  pdf.save("dealr-shopping-list.pdf");
}

export async function shareOrDownloadShoppingListPdf(
  items: ShoppingListItem[]
): Promise<"shared" | "downloaded" | "cancelled"> {
  const pdf = await buildShoppingListPdf(items);
  if (isMobileFileShareSupported()) {
    try {
      const blob = pdf.output("blob");
      const file = new File([blob], "dealr-shopping-list.pdf", {
        type: "application/pdf",
      });
      if (navigator.canShare({ files: [file] })) {
        await navigator.share({
          title: "Dealr shopping list",
          files: [file],
        });
        return "shared";
      }
    } catch (err) {
      if (err instanceof Error && err.name === "AbortError") {
        return "cancelled";
      }
    }
  }
  pdf.save("dealr-shopping-list.pdf");
  return "downloaded";
}

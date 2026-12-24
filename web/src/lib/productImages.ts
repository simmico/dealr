/**
 * Maps canonical Dealr product slugs to cohesive Ink & Warm Paper studio artwork
 * served from /images/products/, with clean fallback to retailer imagery for new items.
 */

import type { CanonicalProduct } from "../types";

const SLUG_IMAGE_MAP: Record<string, string> = {
  "full-cream-milk": "/images/products/full-cream-milk.jpg",
  "large-eggs": "/images/products/large-eggs.jpg",
  "salted-butter": "/images/products/salted-butter.jpg",
  "100-orange-juice": "/images/products/100-orange-juice.jpg",
  "lunchbox-juice-packs": "/images/products/100-orange-juice.jpg",
  "lunchbox-juice-fruit-blends": "/images/products/100-orange-juice.jpg",
  chips: "/images/products/chips.jpg",
  "lunchbox-snacks": "/images/products/chips.jpg",
  "lunchbox-snacks-bars": "/images/products/chips.jpg",
  "peanut-butter": "/images/products/peanut-butter.jpg",
  "baked-beans": "/images/products/baked-beans.jpg",
  "flip-files": "/images/products/flip-files.jpg",
  "colouring-pencils-crayons": "/images/products/colouring-pencils-crayons.jpg",
  "colour-pencils-crayons": "/images/products/colouring-pencils-crayons.jpg",
  "ballpoint-pens": "/images/products/ballpoint-pens.jpg",
  "ballpoint-pens-highlighters": "/images/products/ballpoint-pens.jpg",
  "rulers-scissors": "/images/products/rulers-scissors.jpg",
  "rulers-scissors-maths-sets": "/images/products/rulers-scissors.jpg",
  "book-covers-pencil-cases": "/images/products/book-covers-pencil-cases.jpg",
  "school-lunchboxes": "/images/products/school-lunchboxes.jpg",
};

export function resolveProductImage(product: CanonicalProduct): string | null {
  const direct = SLUG_IMAGE_MAP[product.slug];
  if (direct) return direct;
  return product.image_url ?? null;
}

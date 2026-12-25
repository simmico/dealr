/**
 * Maps canonical Dealr product slugs to cohesive Ink & Warm Paper studio artwork
 * served from /images/products/, with clean fallback to retailer imagery for new items.
 */

import type { CanonicalProduct } from "../types";

const SLUG_IMAGE_MAP: Record<string, string> = {
  "full-cream-milk": "/images/products/full-cream-milk.jpg",
  "long-life-milk": "/images/products/full-cream-milk.jpg",
  "large-eggs": "/images/products/large-eggs.jpg",
  "salted-butter": "/images/products/salted-butter.jpg",
  "cheddar-cheese": "/images/products/cheddar-cheese.jpg",
  margarine: "/images/products/margarine-spread.jpg",
  "margarine-spread": "/images/products/margarine-spread.jpg",
  bread: "/images/products/bread.jpg",
  "lunchbox-biscuits": "/images/products/lunchbox-biscuits.jpg",
  "lunchbox-yoghurt": "/images/products/lunchbox-yoghurt.jpg",
  "100-orange-juice": "/images/products/100-orange-juice.jpg",
  "lunchbox-juice-packs": "/images/products/100-orange-juice.jpg",
  "soft-drinks": "/images/products/soft-drinks.jpg",
  "instant-coffee": "/images/products/instant-coffee.jpg",
  chips: "/images/products/chips.jpg",
  "peanut-butter": "/images/products/peanut-butter.jpg",
  "baked-beans": "/images/products/baked-beans.jpg",
  "cooking-oil": "/images/products/cooking-oil.jpg",
  "parboiled-rice": "/images/products/parboiled-rice.jpg",
  "maize-meal": "/images/products/maize-meal.jpg",
  "white-sugar": "/images/products/white-sugar.jpg",
  pasta: "/images/products/pasta.jpg",
  "2-minute-noodles": "/images/products/two-minute-noodles.jpg",
  "two-minute-noodles": "/images/products/two-minute-noodles.jpg",
  "breakfast-cereal-oats": "/images/products/breakfast-cereal-oats.jpg",
  "breakfast-cereal": "/images/products/breakfast-cereal-oats.jpg",
  oats: "/images/products/oats.jpg",
  mayonnaise: "/images/products/mayonnaise.jpg",
  "tomato-sauce": "/images/products/tomato-sauce.jpg",
  flour: "/images/products/flour.jpg",
  "canned-pilchards": "/images/products/canned-pilchards.jpg",
  "canned-tuna": "/images/products/canned-tuna.jpg",
  "toilet-paper": "/images/products/toilet-paper.jpg",
  "flip-files": "/images/products/flip-files.jpg",
  "ring-binders": "/images/products/flip-files.jpg",
  "ring-binders-arch-files": "/images/products/flip-files.jpg",
  "a4-counter-books": "/images/products/a4-counter-books.jpg",
  "a4-exercise-books": "/images/products/a4-counter-books.jpg",
  "a4-exam-pads": "/images/products/a4-exam-pads.jpg",
  "colour-pencils": "/images/products/colouring-pencils-crayons.jpg",
  "wax-crayons": "/images/products/colouring-pencils-crayons.jpg",
  "hb-pencils": "/images/products/colouring-pencils-crayons.jpg",
  "ballpoint-pens": "/images/products/ballpoint-pens.jpg",
  highlighters: "/images/products/ballpoint-pens.jpg",
  rulers: "/images/products/rulers-scissors.jpg",
  "30-cm-rulers": "/images/products/rulers-scissors.jpg",
  scissors: "/images/products/rulers-scissors.jpg",
  "school-scissors": "/images/products/rulers-scissors.jpg",
  "maths-sets": "/images/products/rulers-scissors.jpg",
  "maths-geometry-sets": "/images/products/rulers-scissors.jpg",
  "book-covers": "/images/products/book-covers-pencil-cases.jpg",
  "pencil-cases": "/images/products/book-covers-pencil-cases.jpg",
  "school-lunchboxes": "/images/products/school-lunchboxes.jpg",
};

export function resolveProductImage(product: CanonicalProduct): string | null {
  const direct = SLUG_IMAGE_MAP[product.slug];
  if (direct) return direct;
  return product.image_url ?? null;
}

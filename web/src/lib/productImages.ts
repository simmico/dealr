/**
 * Maps canonical Dealr product slugs to cohesive Option A multi-brand real-product
 * #F6F4EF 960x720 (4:3) composites served from /images/products/, with fallback to
 * retailer imagery for any newly added item not yet composited.
 */

import type { CanonicalProduct } from "../types";

const SLUG_IMAGE_MAP: Record<string, string> = {
  // Dairy & eggs
  "full-cream-milk": "/images/products/full-cream-milk.jpg",
  "long-life-milk": "/images/products/long-life-milk.jpg",
  "large-eggs": "/images/products/large-eggs.jpg",
  "salted-butter": "/images/products/salted-butter.jpg",
  "cheddar-cheese": "/images/products/cheddar-cheese.jpg",
  margarine: "/images/products/margarine.jpg",
  "margarine-spread": "/images/products/margarine.jpg",
  maas: "/images/products/maas.jpg",

  // Bakery
  bread: "/images/products/bread.jpg",

  // Pantry
  chips: "/images/products/chips.jpg",
  "peanut-butter": "/images/products/peanut-butter.jpg",
  "cooking-oil": "/images/products/cooking-oil.jpg",
  "parboiled-rice": "/images/products/parboiled-rice.jpg",
  "baked-beans": "/images/products/baked-beans.jpg",
  "maize-meal": "/images/products/maize-meal.jpg",
  "white-sugar": "/images/products/white-sugar.jpg",
  pasta: "/images/products/pasta.jpg",
  "2-minute-noodles": "/images/products/2-minute-noodles.jpg",
  "two-minute-noodles": "/images/products/2-minute-noodles.jpg",
  "breakfast-cereal": "/images/products/breakfast-cereal.jpg",
  "breakfast-cereal-oats": "/images/products/breakfast-cereal.jpg",
  oats: "/images/products/oats.jpg",
  mayonnaise: "/images/products/mayonnaise.jpg",
  "tomato-sauce": "/images/products/tomato-sauce.jpg",
  flour: "/images/products/flour.jpg",
  "canned-pilchards": "/images/products/canned-pilchards.jpg",
  "canned-tuna": "/images/products/canned-tuna.jpg",
  jam: "/images/products/jam.jpg",
  chutney: "/images/products/chutney.jpg",
  "stock-cubes-soup": "/images/products/stock-cubes-soup.jpg",
  salt: "/images/products/salt.jpg",
  spices: "/images/products/spices.jpg",
  "pasta-sauce": "/images/products/pasta-sauce.jpg",
  "corned-meat": "/images/products/corned-meat.jpg",

  // Beverages
  "soft-drinks": "/images/products/soft-drinks.jpg",
  "concentrated-juice": "/images/products/concentrated-juice.jpg",
  "instant-coffee": "/images/products/instant-coffee.jpg",
  "hot-chocolate-milo": "/images/products/hot-chocolate-milo.jpg",
  "energy-drinks": "/images/products/energy-drinks.jpg",
  "100-orange-juice": "/images/products/100-orange-juice.jpg",
  "rooibos-tea": "/images/products/rooibos-tea.jpg",
  "black-tea": "/images/products/black-tea.jpg",
  "bottled-water": "/images/products/bottled-water.jpg",

  // Lunchbox
  "lunchbox-juice-packs": "/images/products/lunchbox-juice-packs.jpg",
  "lunchbox-biscuits": "/images/products/lunchbox-biscuits.jpg",
  "lunchbox-yoghurt": "/images/products/lunchbox-yoghurt.jpg",
  polony: "/images/products/polony.jpg",
  viennas: "/images/products/viennas.jpg",

  // Frozen
  "frozen-chicken-portions": "/images/products/frozen-chicken-portions.jpg",
  "frozen-oven-chips": "/images/products/frozen-oven-chips.jpg",
  "frozen-mixed-veg": "/images/products/frozen-mixed-veg.jpg",

  // Household
  "washing-powder": "/images/products/washing-powder.jpg",
  "laundry-liquid": "/images/products/laundry-liquid.jpg",
  "toilet-paper": "/images/products/toilet-paper.jpg",
  "paper-towel": "/images/products/paper-towel.jpg",
  "dishwashing-liquid": "/images/products/dishwashing-liquid.jpg",
  "surface-cleaner": "/images/products/surface-cleaner.jpg",
  bleach: "/images/products/bleach.jpg",
  "toilet-cleaner": "/images/products/toilet-cleaner.jpg",
  "fabric-softener": "/images/products/fabric-softener.jpg",
  "refuse-bags": "/images/products/refuse-bags.jpg",

  // Personal care
  toothpaste: "/images/products/toothpaste.jpg",
  "bath-soap": "/images/products/bath-soap.jpg",
  "body-wash": "/images/products/body-wash.jpg",
  "body-lotion": "/images/products/body-lotion.jpg",
  deodorant: "/images/products/deodorant.jpg",
  "deodorant-roll-on": "/images/products/deodorant.jpg",
  shampoo: "/images/products/shampoo.jpg",
  conditioner: "/images/products/conditioner.jpg",
  "sanitary-pads": "/images/products/sanitary-pads.jpg",
  tissues: "/images/products/tissues.jpg",
  nappies: "/images/products/nappies.jpg",
  "wet-wipes": "/images/products/wet-wipes.jpg",

  // Back to School spotlight
  "school-stationery-packs": "/images/products/school-stationery-packs.jpg",
  "flip-files": "/images/products/flip-files.jpg",
  "ring-binders": "/images/products/ring-binders-arch-files.jpg",
  "ring-binders-arch-files": "/images/products/ring-binders-arch-files.jpg",
  "a4-counter-books": "/images/products/a4-counter-books.jpg",
  "a4-exercise-books": "/images/products/a4-exercise-books.jpg",
  "a4-exam-pads": "/images/products/a4-exam-pads.jpg",
  "a4-copy-paper": "/images/products/a4-copy-paper.jpg",
  "plastic-sleeves-carry-folders": "/images/products/plastic-sleeves-carry-folders.jpg",
  "a4-whiteboards-dusters": "/images/products/a4-whiteboards-dusters.jpg",
  "prestik-mounting-putty": "/images/products/prestik-mounting-putty.jpg",
  "glue-sticks": "/images/products/glue-sticks.jpg",
  "whiteboard-markers": "/images/products/whiteboard-markers.jpg",
  "koki-fibre-tip-pens": "/images/products/koki-fibre-tip-pens.jpg",
  "book-labels": "/images/products/book-labels.jpg",
  erasers: "/images/products/erasers.jpg",
  sharpeners: "/images/products/sharpeners.jpg",
  calculators: "/images/products/calculators.jpg",
  "oil-pastels": "/images/products/oil-pastels.jpg",
  "colour-pencils": "/images/products/colour-pencils.jpg",
  "wax-crayons": "/images/products/wax-crayons.jpg",
  "hb-pencils": "/images/products/hb-pencils.jpg",
  "ballpoint-pens": "/images/products/ballpoint-pens.jpg",
  highlighters: "/images/products/highlighters.jpg",
  rulers: "/images/products/rulers.jpg",
  "30-cm-rulers": "/images/products/rulers.jpg",
  scissors: "/images/products/school-scissors.jpg",
  "school-scissors": "/images/products/school-scissors.jpg",
  "maths-sets": "/images/products/maths-geometry-sets.jpg",
  "maths-geometry-sets": "/images/products/maths-geometry-sets.jpg",
  "book-covers": "/images/products/book-covers.jpg",
  "pencil-cases": "/images/products/pencil-cases.jpg",
  "school-lunchboxes": "/images/products/school-lunchboxes.jpg",
};

export function resolveProductImage(product: CanonicalProduct): string | null {
  const direct = SLUG_IMAGE_MAP[product.slug];
  if (direct) return direct;
  return product.image_url ?? null;
}

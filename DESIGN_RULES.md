# Anti-AI Editorial Web Design Rules (Strict)

Build this website like a real studio / editorial product (Aesop, Airbnb, Fresha, Linear, Stripe) and never like a generic AI template. Follow every rule below strictly:

## 1. Surfaces, Borders & Depth
- **Flat hairlines, zero drop shadows:** Separate sections and cards with crisp `1px solid` warm/neutral hairlines instead of blurry box shadows or floating elevated cards.
- **Crisp, restrained radii:** Use `8px` for inputs/buttons, `10px` for cards, `12px` for large containers, and `16px` max for modals. Never use oversized `20px-24px` bubbly cards or pill-shaped buttons everywhere.
- **Zero "icon-in-a-pastel-circle" cards:** Never wrap feature icons in tinted circular/squircle blobs or stack rainbow stat cards.
- **No chip walls:** Replace groups of rounded filter chips with clean underlined text tabs (`border-bottom: 1.5px solid`) or flat hairline segmented buttons.

## 2. Colour Restraint
- Tight, disciplined Ink & Warm Paper palette:
  - Canvas background: `#F6F4EF` (warm bone paper, not stark `#FFFFFF`)
  - Card surface: `#FFFFFF`
  - Primary ink & primary CTAs: `#1A1918` (deep charcoal, hover `#33302E`)
  - Muted ink: `#5E5B55`
  - Hairline border: `#E4E0D8`
  - Semantic lowest / verified drop: `#2E5E4E` (tint `#EBF2EE`)
  - Semantic loyalty card: `#8A5A19` (tint `#F7F0E3`)
- **Monochrome navigation & chrome:** Keep navbars, tabs, active pills, and utility icons in primary ink / muted ink. Reserve the brand accent colour strictly for primary CTAs and subtle status dots.
- **Zero generic AI gradients:** No purple/blue/neon glows, no mesh gradients behind hero text, no glassmorphism blur overlays.

## 3. Typography & Numbers
- Pair one editorial heading font (*Instrument Serif* or *Cormorant Garamond*) with one clean sans-serif UI font (*Plus Jakarta Sans* or *Inter*).
- Apply `font-variant-numeric: tabular-nums` to all prices, dates, times, counters, and tables so columns align cleanly.
- Keep font weights disciplined (`500`-`600` for UI labels, `600`-`700` for headings).
- **Brand capitalisation (Option A):** Keep lowercase `dealr` strictly for the Playfair Display top-left header logo wordmark; use capital `Dealr` in footer copy, shared text, and exported PDF headings (`Dealr shopping list`).

## 4. Icons & Photography
- **One unified thin icon set:** Use **Google Material Symbols Outlined** (weight `250`-`300`) exclusively across the entire site. Never mix icon packs and never use raw Unicode symbols or emojis in UI chrome.
- **Consistent multi-brand `#F6F4EF` product cutouts:** Use authentic retailer product silos (1 to 3 distinct real brands arranged side-by-side when available) composited cleanly onto seamless `#F6F4EF` `960x720` (4:3) progressive JPEGs using border-connected BFS flood-fill (preserving interior white packaging opaque against `#F6F4EF` and stripping floating retailer side badges or corner marks) with generous padding. Avoid AI-generated branded packaging that can distort logos, colours, or spelling.
- **Unobstructed photography:** Show photos cleanly (`4:3` aspect ratio) with metadata placed *below* the image, never plastered over the photo with dark gradient scrims or floating badges.

## 5. Interactive Controls & Responsive Layout
- **Desktop vs mobile parity:** Keep mobile clean down to `320px` width with zero horizontal overflow; on desktop (`>= 600px`), constrain reading/settings columns (`max-width: 760px` to `1140px`) and present pickers/forms in centred modals (`max-width: 480px`) rather than stretched full-width sheets.
- **Clear destructive/close dialogs:** Never use confusing "Cancel / OK" button pairs. Name buttons after the exact action (e.g. `Keep list` vs `Clear list`).
- **Purposeful micro-interactions:** Keep motion calm and responsive with full `prefers-reduced-motion` opt-out (`440ms` native View Transitions card-to-detail image morph, `280ms` `+` to `check` blur crossfade on `Add to list`, `620ms` springy hop on `My list` confirmation, and staged modal entrance choreography).

## 6. Human Copywriting (Zero AI Fluff)
- Write short, direct, concrete copy. Never use AI cliches.
- Use UK / South African English spelling consistently (`colour`, `centre`, `organise`, `cancelled`).
- Zero em-dashes anywhere in UI copy, headings, or comments.

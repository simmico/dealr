"""Normalization helpers: category mapping, house-brand rules, and staple key extraction."""

from __future__ import annotations

import re
from typing import Optional

from contracts.python.models import CategoryId, PriceSnapshot

NON_WOOLWORTHS_HOUSE_BRANDS = {
    "no name",
    "pnp",
    "pick n pay",
    "ritebrand",
    "housebrand",
    "house brand",
    "simple truth",
    "forage and feast",
    "forage & feast",
    "makro",
    "m-choice",
    "great value",
    "spar",
}

WOOLWORTHS_BRANDS = {"woolworths", "woolies", "ww"}

KNOWN_BRANDS: tuple[tuple[str, str], ...] = (
    ("lay's", "Lay's"),
    ("lays", "Lay's"),
    ("doritos", "Doritos"),
    ("fritos", "Fritos"),
    ("nik naks", "NikNaks"),
    ("niknaks", "NikNaks"),
    ("simba", "Simba"),
    ("pringles", "Pringles"),
    ("willards", "Willards"),
    ("clover", "Clover"),
    ("parmalat", "Parmalat"),
    ("first choice", "First Choice"),
    ("douglasdale", "Douglasdale"),
    ("lancewood", "Lancewood"),
    ("lurpak", "Lurpak"),
    ("kerrygold", "Kerrygold"),
    ("rama", "Rama"),
    ("stork", "Stork"),
    ("flora", "Flora"),
    ("blossom", "Blossom"),
    ("albany", "Albany"),
    ("sasko", "Sasko"),
    ("blue ribbon", "Blue Ribbon"),
    ("sunbake", "Sunbake"),
    ("danone", "Danone"),
    ("nutriday", "Danone"),
    ("nulaid", "Nulaid"),
    ("top lay", "Top Lay"),
    ("toplay", "Top Lay"),
    ("black cat", "Black Cat"),
    ("yum yum", "Yum Yum"),
    ("reese's", "Reese's"),
    ("koo", "Koo"),
    ("tastic", "Tastic"),
    ("spekko", "Spekko"),
    ("aunt caroline", "Aunt Caroline"),
    ("white star", "White Star"),
    ("iwisa", "Iwisa"),
    ("nyala", "Nyala"),
    ("selati", "Selati"),
    ("huletts", "Huletts"),
    ("illovo", "Illovo"),
    ("fatti's & moni's", "Fatti's & Moni's"),
    ("fattis & monis", "Fatti's & Moni's"),
    ("fattis and monis", "Fatti's & Moni's"),
    ("polana", "Polana"),
    ("kellogg's", "Kellogg's"),
    ("kelloggs", "Kellogg's"),
    ("coco pops", "Kellogg's"),
    ("rice krispies", "Kellogg's"),
    ("corn flakes", "Kellogg's"),
    ("weet-bix", "Weet-Bix"),
    ("weetbix", "Weet-Bix"),
    ("jungle oats", "Jungle Oats"),
    ("bokomo", "Bokomo"),
    ("pronutro", "Bokomo"),
    ("crosse & blackwell", "Crosse & Blackwell"),
    ("crosse and blackwell", "Crosse & Blackwell"),
    ("nola", "Nola"),
    ("hellmann's", "Hellmann's"),
    ("hellmanns", "Hellmann's"),
    ("all gold", "All Gold"),
    ("wellington's", "Wellington's"),
    ("wellingtons", "Wellington's"),
    ("heinz", "Heinz"),
    ("snowflake", "Snowflake"),
    ("golden cloud", "Golden Cloud"),
    ("lucky star", "Lucky Star"),
    ("john west", "John West"),
    ("glenryck", "Glenryck"),
    ("saldanha", "Saldanha"),
    ("sunfoil", "Sunfoil"),
    ("excella", "Excella"),
    ("b-well", "B-Well"),
    ("bwell", "B-Well"),
    ("coca-cola", "Coca-Cola"),
    ("coca cola", "Coca-Cola"),
    ("coke", "Coca-Cola"),
    ("pepsi", "Pepsi"),
    ("fanta", "Fanta"),
    ("sprite", "Sprite"),
    ("stoney", "Stoney"),
    ("sparletta", "Sparletta"),
    ("schweppes", "Schweppes"),
    ("jacobs", "Jacobs Krönung"),
    ("nescafe", "Nescafe"),
    ("nescafé", "Nescafe"),
    ("douwe egberts", "Douwe Egberts"),
    ("ricoffy", "Ricoffy"),
    ("frisco", "Frisco"),
    ("freshpak", "Freshpak"),
    ("laager", "Laager"),
    ("five roses", "Five Roses"),
    ("joko", "Joko"),
    ("glen", "Glen"),
    ("valpré", "Valpré"),
    ("valpre", "Valpré"),
    ("bonaqua", "Bonaqua"),
    ("aquellé", "aQuellé"),
    ("aquelle", "aQuellé"),
    ("thirsti", "Thirsti"),
    ("thirsty", "Thirsti"),
    ("liqui-fruit", "Liqui-Fruit"),
    ("liquifruit", "Liqui-Fruit"),
    ("rhodes", "Rhodes"),
    ("ceres", "Ceres"),
    ("bakers", "Bakers"),
    ("mini cheddars", "Bakers"),
    ("mini tennis", "Bakers"),
    ("mini marie", "Bakers"),
    ("blue label marie", "Bakers"),
    ("tennis biscuits", "Bakers"),
    ("eet sum mor", "Bakers"),
    ("eet-sum-mor", "Bakers"),
    ("romany creams", "Bakers"),
    ("choc-kits", "Bakers"),
    ("rainbow", "Rainbow"),
    ("country fair", "Country Fair"),
    ("goldi", "Goldi"),
    ("farmer brown", "Farmer Brown"),
    ("mccain", "McCain"),
    ("nature's garden", "Nature's Garden"),
    ("natures garden", "Nature's Garden"),
    ("omo", "OMO"),
    ("ariel", "Ariel"),
    ("sunlight", "Sunlight"),
    ("maq", "MAQ"),
    ("surf", "Surf"),
    ("baby soft", "Baby Soft"),
    ("twinsaver", "Twinsaver"),
    ("domestos", "Domestos"),
    ("jik", "Jik"),
    ("harpic", "Harpic"),
    ("duck", "Duck"),
    ("handy andy", "Handy Andy"),
    ("ajax", "Ajax"),
    ("mr muscle", "Mr Muscle"),
    ("sta-soft", "Sta-Soft"),
    ("stasoft", "Sta-Soft"),
    ("comfort", "Comfort"),
    ("tuffy", "Tuffy"),
    ("glad", "Glad"),
    ("colgate", "Colgate"),
    ("aquafresh", "Aquafresh"),
    ("sensodyne", "Sensodyne"),
    ("close-up", "Close-Up"),
    ("closeup", "Close-Up"),
    ("dettol", "Dettol"),
    ("protex", "Protex"),
    ("lifebuoy", "Lifebuoy"),
    ("dove", "Dove"),
    ("lux", "Lux"),
    ("nivea", "Nivea"),
    ("shield", "Shield"),
    ("rexona", "Rexona"),
    ("pantene", "Pantene"),
    ("head & shoulders", "Head & Shoulders"),
    ("head and shoulders", "Head & Shoulders"),
    ("tresemmé", "Tresemmé"),
    ("tresemme", "Tresemmé"),
    ("sunsilk", "Sunsilk"),
    ("futurelife", "Futurelife"),
    ("future life", "Futurelife"),
    ("oreo", "Oreo"),
    ("baumann's", "Baumann's"),
    ("baumanns", "Baumann's"),
    ("pyotts", "Pyotts"),
    ("pyott's", "Pyotts"),
    ("tuc", "TUC"),
    ("skip", "Skip"),
    ("palmolive", "Palmolive"),
    ("radox", "Radox"),
    ("maggi", "Maggi"),
    ("indomie", "Indomie"),
    ("knorr", "Knorr"),
    ("always", "Always"),
    ("lil-lets", "Lil-Lets"),
    ("lillets", "Lil-Lets"),
    ("lil lets", "Lil-Lets"),
    ("kotex", "Kotex"),
    ("stayfree", "Stayfree"),
    ("pampers", "Pampers"),
    ("huggies", "Huggies"),
    ("cuddlers", "Cuddlers"),
    ("ace", "Ace"),
    ("jungle", "Jungle"),
    ("pritt", "Pritt"),
    ("bostik", "Bostik"),
    ("staedtler", "Staedtler"),
    ("faber-castell", "Faber-Castell"),
    ("croxley", "Croxley"),
    ("bic", "BIC"),
    ("maped", "Maped"),
    ("butterfly", "Butterfly"),
    ("treeline", "Treeline"),
    ("freedom stat", "Freedom Stat"),
    ("teddy", "Teddy"),
    ("addis", "Addis"),
    ("sistema", "Sistema"),
    ("west pack", "West Pack"),
    ("westpack", "West Pack"),
    ("miss molly", "Miss Molly"),
    ("lumoss", "Lumoss"),
    ("primeline", "Primeline"),
    ("penflex", "Penflex"),
    ("pilot", "Pilot"),
    ("stabilo", "Stabilo"),
    ("marlin", "Marlin"),
    ("pentel", "Pentel"),
    ("oxford", "Oxford"),
    ("helix", "Helix"),
    ("carioca", "Carioca"),
    ("redfern", "Redfern"),
    ("casio", "Casio"),
    ("sharp", "Sharp"),
    ("monami", "Monami"),
    ("mondi rotatrim", "Mondi Rotatrim"),
    ("rotatrim", "Mondi Rotatrim"),
    ("typek", "Typek"),
    ("hugo's", "Hugo's"),
    ("hugos", "Hugo's"),
    ("mrs ball's", "Mrs Ball's"),
    ("mrs balls", "Mrs Ball's"),
    ("royco", "Royco"),
    ("cerebos", "Cerebos"),
    ("marina", "Marina"),
    ("robertsons", "Robertsons"),
    ("rajah", "Rajah"),
    ("six gun grill", "Six Gun Grill"),
    ("barilla", "Barilla"),
    ("bull brand", "Bull Brand"),
    ("enterprise", "Enterprise"),
    ("eskort", "Eskort"),
    ("oros", "Oros"),
    ("brookes", "Brookes"),
    ("roses", "Roses"),
    ("halls", "Halls"),
    ("milo", "Milo"),
    ("cadbury", "Cadbury"),
    ("nomu", "Nomu"),
    ("horlicks", "Horlicks"),
    ("red bull", "Red Bull"),
    ("monster", "Monster"),
    ("score", "Score"),
    ("switch", "Switch"),
    ("play energy", "Play"),
    ("dragon energy", "Dragon"),
    ("reboost", "Reboost"),
    ("fair cape", "Fair Cape"),
    ("inkomazi", "Inkomazi"),
    ("vaseline", "Vaseline"),
    ("dawn", "Dawn"),
    ("ingram's", "Ingram's"),
    ("ingrams", "Ingram's"),
    ("epi-max", "Epi-Max"),
    ("epimax", "Epi-Max"),
    ("kleenex", "Kleenex"),
    ("johnson's", "Johnson's"),
    ("johnsons", "Johnson's"),
    ("artline", "Artline"),
    ("deli", "Deli"),
)


def canonicalize_brand(raw_title: str, brand: Optional[str], store_id: str) -> Optional[str]:
    """Infer and normalise canonical brand names (fixes Lay'S, missing PnP brands, and Woolworths national brands)."""
    title_norm = raw_title.replace("’", "'").lower()
    for token, canonical in KNOWN_BRANDS:
        if re.search(rf"\b{re.escape(token)}\b", title_norm):
            return canonical

    if brand:
        cleaned = brand.replace("’", "'").strip()
        cleaned = re.sub(r"'S\b", "'s", cleaned)
        lowered = cleaned.lower()
        for token, canonical in KNOWN_BRANDS:
            if lowered == token:
                return canonical
        return cleaned

    if store_id == "woolworths":
        return "Woolworths"
    return None


def match_allowed_brand(
    raw_title: str,
    brand: Optional[str],
    store_id: str,
    allowed_brands: list[dict | str],
) -> Optional[str]:
    """Strictly resolve a snapshot brand against a curated product's allowed_brands list."""
    if not allowed_brands:
        return canonicalize_brand(raw_title, brand, store_id)

    title_norm = raw_title.replace("’", "'").lower()
    brand_norm = (brand or "").replace("’", "'").strip().lower()

    entries: list[tuple[str, list[str]]] = []
    for entry in allowed_brands:
        if isinstance(entry, dict):
            name = str(entry.get("name", "")).strip()
            aliases = [str(a).replace("’", "'").strip().lower() for a in entry.get("aliases", []) if str(a).strip()]
            if name:
                if name.lower() not in aliases:
                    aliases.insert(0, name.lower())
                entries.append((name, aliases))
        elif isinstance(entry, str) and entry.strip():
            name = entry.strip()
            entries.append((name, [name.lower()]))

    # 1. Prefer explicit non-Woolworths brand match (Woolworths stamps 'Woolworths' on third-party brands too)
    is_ww_brand_tag = brand_norm in WOOLWORTHS_BRANDS
    if brand_norm and not is_ww_brand_tag:
        for name, aliases in entries:
            if brand_norm == name.lower() or brand_norm in aliases:
                return name

    # 2. Match alias/brand token inside raw_title (longest tokens first so specific brands win over store tags)
    scored_tokens: list[tuple[int, str, str]] = []
    for name, aliases in entries:
        for alias in aliases:
            if alias in WOOLWORTHS_BRANDS:
                continue
            scored_tokens.append((len(alias), alias, name))
    scored_tokens.sort(key=lambda t: t[0], reverse=True)
    for _, alias, name in scored_tokens:
        if re.search(rf"\b{re.escape(alias)}\b", title_norm):
            return name

    # 3. Fall back to store brand only when explicitly listed in allowed_brands and no national brand matched
    if store_id == "woolworths" or is_ww_brand_tag:
        for name, _ in entries:
            if name.lower() == "woolworths":
                return name
    if store_id == "crazystore":
        for name, _ in entries:
            if name.lower() == "the crazy store":
                return name

    return None


def is_woolworths_house_brand(snapshot: PriceSnapshot) -> bool:
    if snapshot.store_id != "woolworths":
        return False
    inferred = canonicalize_brand(snapshot.raw_title, snapshot.brand, snapshot.store_id)
    if inferred and inferred.lower() not in WOOLWORTHS_BRANDS:
        return False
    brand = (snapshot.brand or "").strip().lower()
    title_lower = snapshot.raw_title.lower()
    return brand in WOOLWORTHS_BRANDS or title_lower.startswith("woolworths ") or inferred == "Woolworths"


def should_exclude_house_brand(snapshot: PriceSnapshot) -> bool:
    """Skip generic store house brands, except Woolworths own-brand staples."""
    if snapshot.store_id == "woolworths":
        return False
    brand = (snapshot.brand or "").strip().lower()
    if brand in NON_WOOLWORTHS_HOUSE_BRANDS:
        return True
    title_lower = snapshot.raw_title.lower()
    return any(title_lower.startswith(f"{hb} ") for hb in NON_WOOLWORTHS_HOUSE_BRANDS)


def normalize_category(category_raw: str, title: str) -> CategoryId:
    haystack = f"{category_raw} {title}".lower()
    if "peanut butter" in haystack:
        return "pantry"
    if any(k in haystack for k in ("milk", "egg", "butter", "cheese", "yoghurt", "dairy", "cream")):
        return "dairy-eggs"
    if any(k in haystack for k in ("coffee", "tea", "rooibos", "juice", "cola", "soda", "water", "beverage", "drink")):
        return "beverages"
    if any(k in haystack for k in ("washing", "detergent", "toilet", "dish", "bleach", "household", "laundry")):
        return "household"
    if any(k in haystack for k in ("bread", "bun", "rusk", "bakery", "roll")):
        return "bakery"
    if any(k in haystack for k in ("frozen", "ice cream", "peas", "chips frozen")):
        return "frozen"
    if any(k in haystack for k in ("soap", "shampoo", "toothpaste", "nappies", "personal")):
        return "personal-care"
    if any(
        k in haystack
        for k in (
            "stationery",
            "counter book",
            "exercise book",
            "exam pad",
            "flip file",
            "display file",
            "display book",
            "pocket file",
            "pencil",
            "crayon",
            "glue stick",
            "pritt",
            "ballpoint",
            "highlighter",
            "ruler",
            "eraser",
            "sharpener",
            "scissors",
            "maths set",
            "geometry set",
            "book cover",
            "pencil case",
            "pencil bag",
            "lunchbox",
            "lunch box",
            "school bag",
            "easter",
            "charcoal",
            "braai",
        )
    ):
        return "seasonal"
    return "pantry"


def normalize_staple_stem(title: str, brand: Optional[str]) -> str:
    """Strip brand names, pack sizes, and filler words to build a clean staple comparison stem."""
    text = title.lower()
    if brand:
        text = re.sub(rf"\b{re.escape(brand.lower())}\b", " ", text)
    for noise in (
        "woolworths",
        "woolies",
        "clover",
        "parmalat",
        "nulaid",
        "sunfoil",
        "tastic",
        "jacobs",
        "black cat",
        "sunlight",
        "liqui-fruit",
        "baby soft",
        "free range",
        "fresh",
        "pure",
        "long grain",
        "parboiled",
        "100%",
    ):
        text = re.sub(rf"\b{re.escape(noise)}\b", " ", text)
    text = re.sub(r"\b\d+(?:[.,]\d+)?\s*(?:kg|g|ml|l|lt|pack|pk|s)\b", " ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = [t for t in text.split() if len(t) > 1]
    return " ".join(tokens)


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return cleaned or "product"

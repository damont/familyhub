"""Split an ingredient line like "1 1/2 cups flour, sifted" into parts.

Best effort. The original line is always kept in `raw`, so a line this cannot
parse still displays correctly.
"""

import re
from typing import Optional

from api.schemas.orm.recipe import Ingredient

_FRACTIONS = {
    "½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4",
    "⅕": "1/5", "⅖": "2/5", "⅗": "3/5", "⅘": "4/5", "⅙": "1/6", "⅚": "5/6",
    "⅛": "1/8", "⅜": "3/8", "⅝": "5/8", "⅞": "7/8",
}

_UNITS = {
    "cup", "cups", "c", "tbsp", "tbsps", "tablespoon", "tablespoons", "tbs", "tsp", "tsps",
    "teaspoon", "teaspoons", "oz", "ounce", "ounces", "lb", "lbs", "pound", "pounds",
    "g", "gram", "grams", "kg", "kilogram", "kilograms", "ml", "milliliter", "milliliters",
    "l", "liter", "liters", "litre", "litres", "pinch", "pinches", "dash", "dashes",
    "clove", "cloves", "can", "cans", "stick", "sticks", "slice", "slices", "package",
    "packages", "pkg", "quart", "quarts", "qt", "pint", "pints", "pt", "gallon", "gallons",
    "bunch", "bunches", "sprig", "sprigs", "head", "heads", "stalk", "stalks", "piece",
    "pieces", "handful", "handfuls", "jar", "jars", "bottle", "bottles", "bag", "bags",
    "box", "boxes", "fillet", "fillets", "sheet", "sheets",
}

_NUM = r"(?:\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?)"
_QTY_RE = re.compile(rf"^\s*(?P<qty>{_NUM}(?:\s*(?:-|–|—|to)\s*{_NUM})?)\s*(?P<rest>.*)$", re.IGNORECASE)
_PAREN_RE = re.compile(r"^\((?P<paren>[^)]*)\)\s*(?P<rest>.*)$")


def _normalize_fractions(text: str) -> str:
    # "1½" -> "1 1/2", "½" -> "1/2"
    def swap(match: re.Match) -> str:
        char = match.group(0)
        return f" {_FRACTIONS[char]}"

    out = re.sub("[" + "".join(_FRACTIONS) + "]", swap, text)
    return re.sub(r"\s+", " ", out).strip()


def parse_ingredient(raw: str, group: Optional[str] = None) -> Ingredient:
    """Parse one line. Never raises; falls back to name = the whole line."""
    line = re.sub(r"\s+", " ", raw or "").strip()
    text = _normalize_fractions(line)

    quantity: Optional[str] = None
    unit: Optional[str] = None
    notes: list[str] = []

    match = _QTY_RE.match(text)
    rest = text
    if match:
        quantity = match.group("qty").strip()
        rest = match.group("rest").strip()

    paren = _PAREN_RE.match(rest)
    if paren:
        notes.append(paren.group("paren").strip())
        rest = paren.group("rest").strip()

    if quantity is not None:
        first, _, after = rest.partition(" ")
        if first.rstrip(".").lower() in _UNITS:
            unit = first.rstrip(".").lower()
            rest = after.strip()
    if rest.lower().startswith("of "):
        rest = rest[3:].strip()

    name, _, tail = rest.partition(",")
    name = name.strip()
    if tail.strip():
        notes.append(tail.strip())
    # "chopped onion (about 2)" keeps the parenthesis in the note
    inline = re.search(r"\(([^)]*)\)", name)
    if inline:
        notes.append(inline.group(1).strip())
        name = (name[: inline.start()] + name[inline.end():]).strip()

    return Ingredient(
        raw=line,
        quantity=quantity,
        unit=unit,
        name=name or line or None,
        note="; ".join(n for n in notes if n) or None,
        group=group,
    )


def normalize(ingredient: Ingredient) -> Ingredient:
    """Fill in parsed parts when a caller sent only the raw line."""
    if ingredient.name or ingredient.quantity or ingredient.unit:
        ingredient.raw = ingredient.raw.strip()
        return ingredient
    parsed = parse_ingredient(ingredient.raw, ingredient.group)
    parsed.group = ingredient.group
    if ingredient.note:
        parsed.note = ingredient.note
    return parsed

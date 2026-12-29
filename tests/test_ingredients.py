import pytest

from api.services.ingredients import parse_ingredient


@pytest.mark.parametrize(
    "raw,quantity,unit,name,note",
    [
        ("2 cups all-purpose flour", "2", "cups", "all-purpose flour", None),
        ("1 1/2 tsp salt", "1 1/2", "tsp", "salt", None),
        ("½ cup sugar", "1/2", "cup", "sugar", None),
        ("1½ cups milk", "1 1/2", "cups", "milk", None),
        ("3 cloves garlic, minced", "3", "cloves", "garlic", "minced"),
        ("1 (14 ounce) can crushed tomatoes", "1", "can", "crushed tomatoes", "14 ounce"),
        ("2-3 tbsp olive oil", "2-3", "tbsp", "olive oil", None),
        ("Salt and pepper to taste", None, None, "Salt and pepper to taste", None),
        ("2 eggs", "2", None, "eggs", None),
        ("1 cup of water", "1", "cup", "water", None),
        ("1 tbsp. butter", "1", "tbsp", "butter", None),
    ],
)
def test_parse_ingredient(raw, quantity, unit, name, note):
    parsed = parse_ingredient(raw)
    assert (parsed.quantity, parsed.unit, parsed.name, parsed.note) == (quantity, unit, name, note)
    assert parsed.raw.replace("  ", " ") == " ".join(raw.split())


def test_parse_never_raises_on_odd_input():
    assert parse_ingredient("").raw == ""
    assert parse_ingredient("   ").name is None
    assert parse_ingredient("(((").name

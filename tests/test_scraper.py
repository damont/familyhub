import pytest

from api.services import scraper

PAGE = """<html><head>
<meta property="og:image" content="/pics/og.jpg">
<script type="application/ld+json">
{"@context":"https://schema.org","@graph":[
  {"@type":"WebSite","name":"Good Food"},
  {"@type":["Recipe"],"name":"Best Pancakes &amp; Syrup","description":"<p>Fluffy.</p>",
   "recipeIngredient":["1 1/2 cups flour","2 eggs","1 cup milk"],
   "recipeInstructions":[{"@type":"HowToSection","name":"Batter","itemListElement":[
        {"@type":"HowToStep","text":"Whisk it all."}]},
        {"@type":"HowToStep","text":"Cook on a hot pan."}],
   "prepTime":"PT10M","cookTime":"PT0H20M","totalTime":"PT30M",
   "recipeYield":["4","4 servings"],"keywords":"breakfast, Quick","recipeCategory":["Brunch"],
   "recipeCuisine":"American","author":{"@type":"Person","name":"Jo"},
   "image":{"@type":"ImageObject","url":"/pics/pancakes.jpg"}}
]}
</script></head><body></body></html>"""


def test_extracts_a_recipe_from_json_ld():
    r = scraper.extract_recipe(PAGE, "https://food.example.com/pancakes")
    assert r["title"] == "Best Pancakes & Syrup"
    assert r["description"] == "Fluffy."
    assert [i["raw"] for i in r["ingredients"]] == ["1 1/2 cups flour", "2 eggs", "1 cup milk"]
    assert r["steps"] == [{"text": "Whisk it all.", "group": "Batter"}, {"text": "Cook on a hot pan.", "group": None}]
    assert (r["prep_minutes"], r["cook_minutes"], r["total_minutes"]) == (10, 20, 30)
    assert r["servings"] == "4"
    assert r["tags"] == ["brunch", "american", "breakfast", "quick"]
    assert r["author"] == "Jo"
    assert r["image_url"] == "https://food.example.com/pics/pancakes.jpg"


def test_instructions_as_one_string_split_into_steps():
    html = '<script type="application/ld+json">{"@type":"Recipe","name":"X","recipeIngredient":["a"],"recipeInstructions":"Mix.\\nBake.<br>Eat."}</script>'
    r = scraper.extract_recipe(html, "https://x.example.com")
    assert [s["text"] for s in r["steps"]] == ["Mix.", "Bake.", "Eat."]


def test_pages_without_a_recipe_return_none():
    assert scraper.extract_recipe("<html><body>hello</body></html>", "https://x.example.com") is None
    assert scraper.extract_recipe('<script type="application/ld+json">{"@type":"Article"}</script>', "https://x") is None
    assert scraper.extract_recipe('<script type="application/ld+json">{broken</script>', "https://x") is None
    # a name with nothing to cook is not a recipe
    assert scraper.extract_recipe('<script type="application/ld+json">{"@type":"Recipe","name":"X"}</script>', "https://x") is None


@pytest.mark.parametrize("value,minutes", [("PT1H30M", 90), ("PT45M", 45), ("P0DT1H", 60), ("P1DT2H", 1560), ("nonsense", None), (None, None)])
def test_parse_duration(value, minutes):
    assert scraper.parse_duration(value) == minutes


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/x",
        "file:///etc/passwd",
        "http://localhost/x",
        "http://127.0.0.1/x",
        "http://10.0.0.5/x",
        "http://192.168.1.10:8080/x",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/x",
        "http://printer.local/x",
        "not a url",
    ],
)
async def test_private_addresses_are_refused(url):
    with pytest.raises(scraper.ScrapeError):
        await scraper.check_public_url(url)


async def test_a_public_ip_is_allowed():
    assert await scraper.check_public_url("http://93.184.216.34/recipe") == "http://93.184.216.34/recipe"

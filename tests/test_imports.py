import pytest

from api.services import scraper
from tests.conftest import JPEG, PNG
from tests.test_scraper import PAGE


@pytest.fixture
def web(monkeypatch):
    """A fake internet: pages by URL, one picture."""
    pages: dict[str, str] = {}

    async def check(url):
        if "private" in url:
            raise scraper.ScrapeError("That address is not a public website.")
        return url

    async def fetch_html(url):
        if url not in pages:
            raise scraper.ScrapeError("The website answered with an error (404).")
        return pages[url], url

    async def fetch_image(url, max_bytes):
        return JPEG, url

    monkeypatch.setattr(scraper, "check_public_url", check)
    monkeypatch.setattr(scraper, "fetch_html", fetch_html)
    monkeypatch.setattr(scraper, "fetch_image", fetch_image)
    return pages


URL = "https://food.example.com/pancakes"


async def test_url_import_creates_a_recipe(authenticated_client, web):
    web[URL] = PAGE
    res = await authenticated_client.post("/api/imports/url", json={"url": URL})
    assert res.status_code == 201, res.text
    imp = res.json()
    assert imp["status"] == "done" and imp["method"] == "structured-data"

    recipe = (await authenticated_client.get(f"/api/recipes/{imp['recipe_id']}")).json()
    assert recipe["title"] == "Best Pancakes & Syrup"
    assert recipe["needs_review"] is True
    assert recipe["source"] == {"kind": "url", "url": URL, "site": "food.example.com", "author": "Jo", "import_id": imp["id"]}
    assert recipe["ingredients"][0]["unit"] == "cups"
    assert len(recipe["photo_ids"]) == 1
    assert (await authenticated_client.get(f"/api/photos/{recipe['photo_ids'][0]}")).status_code == 200


async def test_importing_the_same_link_twice_returns_the_same_recipe(authenticated_client, web):
    web[URL] = PAGE
    first = (await authenticated_client.post("/api/imports/url", json={"url": URL})).json()
    second = (await authenticated_client.post("/api/imports/url", json={"url": URL})).json()
    assert second["recipe_id"] == first["recipe_id"]
    assert (await authenticated_client.get("/api/recipes")).json()["total"] == 1


async def test_same_link_for_two_users_makes_two_recipes(authenticated_client, other_client, web):
    web[URL] = PAGE
    await authenticated_client.post("/api/imports/url", json={"url": URL})
    res = await other_client.post("/api/imports/url", json={"url": URL})
    assert res.json()["status"] == "done"
    assert (await other_client.get("/api/recipes")).json()["total"] == 1


async def test_a_page_without_a_recipe_is_queued_for_an_agent(authenticated_client, web):
    web[URL] = "<html><body>Grandma's secret, no markup</body></html>"
    imp = (await authenticated_client.post("/api/imports/url", json={"url": URL})).json()
    assert imp["status"] == "queued" and imp["recipe_id"] is None
    assert "agent" in imp["message"]
    assert (await authenticated_client.get("/api/recipes")).json()["total"] == 0


async def test_an_unreachable_page_is_queued_for_an_agent(authenticated_client, web):
    imp = (await authenticated_client.post("/api/imports/url", json={"url": "https://gone.example.com/x"})).json()
    assert imp["status"] == "queued"
    assert "404" in imp["message"]


async def test_private_addresses_are_rejected_up_front(authenticated_client, web):
    res = await authenticated_client.post("/api/imports/url", json={"url": "http://private.example.com/x"})
    assert res.status_code == 422
    assert (await authenticated_client.get("/api/imports")).json() == []


async def test_image_import_queues_for_an_agent(authenticated_client):
    res = await authenticated_client.post(
        "/api/imports/images",
        files=[("files", ("card1.jpg", JPEG, "image/jpeg")), ("files", ("card2.png", PNG, "image/png"))],
    )
    assert res.status_code == 201, res.text
    imp = res.json()
    assert imp["kind"] == "image" and imp["status"] == "queued" and len(imp["photo_ids"]) == 2

    queued = (await authenticated_client.get("/api/imports?status=queued")).json()
    assert [i["id"] for i in queued] == [imp["id"]]
    # the agent can fetch the pictures with the same token
    assert (await authenticated_client.get(f"/api/photos/{imp['photo_ids'][0]}")).content == JPEG


async def test_image_import_rejects_bad_files_and_cleans_up(authenticated_client):
    res = await authenticated_client.post(
        "/api/imports/images",
        files=[("files", ("a.jpg", JPEG, "image/jpeg")), ("files", ("b.txt", b"hello", "text/plain"))],
    )
    assert res.status_code == 422
    assert (await authenticated_client.get("/api/imports")).json() == []


async def test_image_import_needs_files_and_has_a_cap(authenticated_client):
    assert (await authenticated_client.post("/api/imports/images")).status_code == 422
    many = [("files", (f"{i}.jpg", JPEG, "image/jpeg")) for i in range(9)]
    assert (await authenticated_client.post("/api/imports/images", files=many)).status_code == 422


AGENT_RECIPE = {
    "recipe": {
        "title": "Grandma's Meatloaf",
        "ingredients": [{"raw": "2 lbs ground beef"}, {"raw": "1 cup breadcrumbs"}],
        "steps": [{"text": "Mix and bake at 350."}],
        "tags": ["Dinner"],
    }
}


async def test_agent_flow_claim_then_complete(authenticated_client):
    imp = (await authenticated_client.post("/api/imports/images", files=[("files", ("c.jpg", JPEG, "image/jpeg"))])).json()
    iid = imp["id"]

    claimed = await authenticated_client.post(f"/api/imports/{iid}/claim")
    assert claimed.status_code == 200 and claimed.json()["status"] == "processing"
    assert (await authenticated_client.post(f"/api/imports/{iid}/claim")).status_code == 409  # taken

    done = await authenticated_client.post(f"/api/imports/{iid}/complete", json=AGENT_RECIPE)
    assert done.status_code == 200
    body = done.json()
    assert body["status"] == "done" and body["method"] == "agent"

    recipe = (await authenticated_client.get(f"/api/recipes/{body['recipe_id']}")).json()
    assert recipe["title"] == "Grandma's Meatloaf"
    assert recipe["needs_review"] is True
    assert recipe["source"]["kind"] == "image" and recipe["source"]["import_id"] == iid
    assert recipe["photo_ids"] == imp["photo_ids"]  # the card photos become the recipe's pictures
    assert recipe["ingredients"][0]["name"] == "ground beef"

    assert (await authenticated_client.post(f"/api/imports/{iid}/complete", json=AGENT_RECIPE)).status_code == 409
    assert (await authenticated_client.get("/api/recipes?needs_review=true")).json()["total"] == 1


async def test_a_stale_claim_can_be_retaken(authenticated_client):
    from datetime import datetime, timedelta, timezone

    from api.schemas.orm.recipe_import import RecipeImport

    imp = (await authenticated_client.post("/api/imports/images", files=[("files", ("c.jpg", JPEG, "image/jpeg"))])).json()
    await authenticated_client.post(f"/api/imports/{imp['id']}/claim")
    item = await RecipeImport.get(imp["id"])
    item.claimed_at = datetime.now(timezone.utc) - timedelta(minutes=30)
    await item.save()
    assert (await authenticated_client.post(f"/api/imports/{imp['id']}/claim")).status_code == 200


async def test_agent_can_finish_a_queued_url_import(authenticated_client, web):
    web[URL] = "<html>no markup</html>"
    imp = (await authenticated_client.post("/api/imports/url", json={"url": URL})).json()
    done = await authenticated_client.post(f"/api/imports/{imp['id']}/complete", json=AGENT_RECIPE)
    assert done.status_code == 200
    recipe = (await authenticated_client.get(f"/api/recipes/{done.json()['recipe_id']}")).json()
    assert recipe["source"]["kind"] == "url" and recipe["source"]["url"] == URL


async def test_fail_then_retry(authenticated_client):
    imp = (await authenticated_client.post("/api/imports/images", files=[("files", ("c.jpg", JPEG, "image/jpeg"))])).json()
    iid = imp["id"]
    assert (await authenticated_client.post(f"/api/imports/{iid}/retry")).status_code == 409  # not failed yet
    failed = await authenticated_client.post(f"/api/imports/{iid}/fail", json={"message": "Too blurry to read"})
    assert failed.json()["status"] == "failed" and failed.json()["message"] == "Too blurry to read"
    assert (await authenticated_client.get("/api/imports?status=queued")).json() == []
    retried = await authenticated_client.post(f"/api/imports/{iid}/retry")
    assert retried.json()["status"] == "queued"


async def test_deleting_an_unfinished_import_deletes_its_pictures(authenticated_client):
    imp = (await authenticated_client.post("/api/imports/images", files=[("files", ("c.jpg", JPEG, "image/jpeg"))])).json()
    assert (await authenticated_client.delete(f"/api/imports/{imp['id']}")).status_code == 204
    assert (await authenticated_client.get(f"/api/photos/{imp['photo_ids'][0]}")).status_code == 404
    assert (await authenticated_client.get(f"/api/imports/{imp['id']}")).status_code == 404


async def test_imports_are_private_to_their_owner(authenticated_client, other_client):
    imp = (await authenticated_client.post("/api/imports/images", files=[("files", ("c.jpg", JPEG, "image/jpeg"))])).json()
    iid = imp["id"]
    assert (await other_client.get(f"/api/imports/{iid}")).status_code == 404
    assert (await other_client.post(f"/api/imports/{iid}/claim")).status_code == 404
    assert (await other_client.post(f"/api/imports/{iid}/complete", json=AGENT_RECIPE)).status_code == 404
    assert (await other_client.post(f"/api/imports/{iid}/fail", json={"message": "x"})).status_code == 404
    assert (await other_client.delete(f"/api/imports/{iid}")).status_code == 404
    assert (await other_client.get("/api/imports")).json() == []
    assert (await other_client.get(f"/api/photos/{imp['photo_ids'][0]}")).status_code == 404

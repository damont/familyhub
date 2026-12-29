from tests.conftest import JPEG

CHILI = {
    "title": "Weeknight Chili",
    "description": "A big pot for a cold night.",
    "ingredients": [{"raw": "2 cans kidney beans"}, {"raw": "1 lb ground beef"}, {"raw": "1 onion, diced"}],
    "steps": [{"text": "Brown the beef."}, {"text": "Add everything else and simmer."}],
    "prep_minutes": 15,
    "cook_minutes": 45,
    "tags": ["Dinner", " dinner ", "Spicy"],
}


async def make(client, **overrides):
    res = await client.post("/api/recipes", json={**CHILI, **overrides})
    assert res.status_code == 201, res.text
    return res.json()


async def test_create_parses_and_cleans(authenticated_client):
    recipe = await make(authenticated_client)
    assert recipe["total_minutes"] == 60  # prep + cook when not given
    assert recipe["tags"] == ["dinner", "spicy"]
    beans = recipe["ingredients"][0]
    assert (beans["quantity"], beans["unit"], beans["name"]) == ("2", "cans", "kidney beans")
    assert recipe["ingredients"][2]["note"] == "diced"
    assert recipe["source"]["kind"] == "manual"
    assert recipe["needs_review"] is False


async def test_create_needs_a_title(authenticated_client):
    res = await authenticated_client.post("/api/recipes", json={"title": ""})
    assert res.status_code == 422


async def test_get_update_delete(authenticated_client):
    recipe = await make(authenticated_client)
    rid = recipe["id"]

    got = await authenticated_client.get(f"/api/recipes/{rid}")
    assert got.status_code == 200 and got.json()["title"] == "Weeknight Chili"

    upd = await authenticated_client.put(f"/api/recipes/{rid}", json={"favorite": True, "rating": 5, "notes": "Add more cumin"})
    assert upd.status_code == 200
    body = upd.json()
    assert body["favorite"] is True and body["rating"] == 5 and body["notes"] == "Add more cumin"
    assert body["title"] == "Weeknight Chili"  # untouched fields survive
    assert len(body["ingredients"]) == 3

    cleared = await authenticated_client.put(f"/api/recipes/{rid}", json={"notes": ""})
    assert cleared.json()["notes"] is None

    assert (await authenticated_client.delete(f"/api/recipes/{rid}")).status_code == 204
    assert (await authenticated_client.get(f"/api/recipes/{rid}")).status_code == 404


async def test_bad_ids_are_404(authenticated_client):
    assert (await authenticated_client.get("/api/recipes/not-an-id")).status_code == 404
    assert (await authenticated_client.get("/api/recipes/64b64b64b64b64b64b64b64b")).status_code == 404


async def test_rating_is_bounded(authenticated_client):
    recipe = await make(authenticated_client)
    res = await authenticated_client.put(f"/api/recipes/{recipe['id']}", json={"rating": 9})
    assert res.status_code == 422


async def test_search_by_words_across_fields(authenticated_client):
    await make(authenticated_client)
    await make(authenticated_client, title="Lemon Cake", ingredients=[{"raw": "2 cups flour"}, {"raw": "1 lemon"}], tags=["dessert"])

    def titles(res):
        return sorted(i["title"] for i in res.json()["items"])

    assert titles(await authenticated_client.get("/api/recipes?q=chili")) == ["Weeknight Chili"]
    assert titles(await authenticated_client.get("/api/recipes?q=LEMON")) == ["Lemon Cake"]
    assert titles(await authenticated_client.get("/api/recipes?q=beef")) == ["Weeknight Chili"]  # an ingredient
    assert titles(await authenticated_client.get("/api/recipes?q=dessert")) == ["Lemon Cake"]  # a tag
    assert titles(await authenticated_client.get("/api/recipes?q=lemon flour")) == ["Lemon Cake"]  # every word
    assert titles(await authenticated_client.get("/api/recipes?q=lemon beef")) == []
    assert (await authenticated_client.get("/api/recipes")).json()["total"] == 2


async def test_search_treats_input_as_text_not_regex(authenticated_client):
    await make(authenticated_client)
    res = await authenticated_client.get("/api/recipes", params={"q": ".*"})
    assert res.status_code == 200 and res.json()["total"] == 0
    res = await authenticated_client.get("/api/recipes", params={"q": "(unclosed"})
    assert res.status_code == 200


async def test_filters(authenticated_client):
    await make(authenticated_client, favorite=True)
    await make(authenticated_client, title="Toast", ingredients=[{"raw": "2 slices bread"}], prep_minutes=None,
               cook_minutes=None, tags=["breakfast"])
    api = authenticated_client

    assert (await api.get("/api/recipes?favorite=true")).json()["total"] == 1
    assert (await api.get("/api/recipes?tag=breakfast")).json()["total"] == 1
    assert (await api.get("/api/recipes?ingredient=beef,onion")).json()["total"] == 1
    assert (await api.get("/api/recipes?ingredient=beef,bread")).json()["total"] == 0
    assert (await api.get("/api/recipes?max_minutes=30")).json()["total"] == 0  # unknown time doesn't count as quick
    assert (await api.get("/api/recipes?max_minutes=60")).json()["total"] == 1


async def test_sort_and_paging(authenticated_client):
    for title in ("Banana Bread", "Apple Pie", "Cherry Tart"):
        await make(authenticated_client, title=title)
    res = await authenticated_client.get("/api/recipes?sort=title&limit=2")
    body = res.json()
    assert [i["title"] for i in body["items"]] == ["Apple Pie", "Banana Bread"]
    assert body["total"] == 3
    page2 = await authenticated_client.get("/api/recipes?sort=title&limit=2&skip=2")
    assert [i["title"] for i in page2.json()["items"]] == ["Cherry Tart"]


async def test_tags_are_counted(authenticated_client):
    await make(authenticated_client)
    await make(authenticated_client, title="Stew", tags=["dinner"])
    res = await authenticated_client.get("/api/recipes/tags")
    assert res.json()[0] == {"tag": "dinner", "count": 2}


async def test_users_cannot_see_or_touch_each_others_recipes(authenticated_client, other_client):
    recipe = await make(authenticated_client)
    rid = recipe["id"]

    assert (await other_client.get(f"/api/recipes/{rid}")).status_code == 404
    assert (await other_client.put(f"/api/recipes/{rid}", json={"title": "Mine now"})).status_code == 404
    assert (await other_client.delete(f"/api/recipes/{rid}")).status_code == 404
    assert (await other_client.get("/api/recipes?q=chili")).json()["total"] == 0
    assert (await other_client.get("/api/recipes/tags")).json() == []
    assert (await authenticated_client.get(f"/api/recipes/{rid}")).json()["title"] == "Weeknight Chili"


async def test_photos_attach_reorder_and_remove(authenticated_client, other_client):
    rid = (await make(authenticated_client))["id"]
    ids = []
    for name in ("a.jpg", "b.jpg"):
        res = await authenticated_client.post(f"/api/recipes/{rid}/photos", files={"file": (name, JPEG, "image/jpeg")})
        assert res.status_code == 201, res.text
        ids.append(res.json()["id"])

    summary = (await authenticated_client.get("/api/recipes")).json()["items"][0]
    assert summary["cover_photo_id"] == ids[0]

    pic = await authenticated_client.get(f"/api/photos/{ids[0]}")
    assert pic.status_code == 200 and pic.headers["content-type"] == "image/jpeg" and pic.content == JPEG
    assert (await other_client.get(f"/api/photos/{ids[0]}")).status_code == 404

    res = await authenticated_client.put(f"/api/recipes/{rid}", json={"photo_ids": [ids[1], ids[0]]})
    assert res.json()["photo_ids"] == [ids[1], ids[0]]

    res = await authenticated_client.put(f"/api/recipes/{rid}", json={"photo_ids": [ids[1]]})
    assert res.json()["photo_ids"] == [ids[1]]
    assert (await authenticated_client.get(f"/api/photos/{ids[0]}")).status_code == 404  # removed for real

    res = await authenticated_client.put(f"/api/recipes/{rid}", json={"photo_ids": ["64b64b64b64b64b64b64b64b"]})
    assert res.status_code == 422  # can't adopt a photo it doesn't own


async def test_non_images_are_refused(authenticated_client):
    rid = (await make(authenticated_client))["id"]
    res = await authenticated_client.post(f"/api/recipes/{rid}/photos", files={"file": ("x.jpg", b"<html>nope</html>", "image/jpeg")})
    assert res.status_code == 422
    empty = await authenticated_client.post(f"/api/recipes/{rid}/photos", files={"file": ("x.jpg", b"", "image/jpeg")})
    assert empty.status_code == 422


async def test_deleting_a_recipe_deletes_its_photos(authenticated_client):
    rid = (await make(authenticated_client))["id"]
    pid = (await authenticated_client.post(f"/api/recipes/{rid}/photos", files={"file": ("a.jpg", JPEG, "image/jpeg")})).json()["id"]
    await authenticated_client.delete(f"/api/recipes/{rid}")
    assert (await authenticated_client.get(f"/api/photos/{pid}")).status_code == 404


async def test_total_follows_prep_and_cook_only_when_they_change(authenticated_client):
    recipe = await make(authenticated_client, total_minutes=240)  # e.g. includes marinating
    rid = recipe["id"]
    same = await authenticated_client.put(f"/api/recipes/{rid}", json={"prep_minutes": 15, "cook_minutes": 45})
    assert same.json()["total_minutes"] == 240  # an edit that changes nothing keeps the total
    changed = await authenticated_client.put(f"/api/recipes/{rid}", json={"cook_minutes": 30})
    assert changed.json()["total_minutes"] == 45
    explicit = await authenticated_client.put(f"/api/recipes/{rid}", json={"cook_minutes": 20, "total_minutes": 90})
    assert explicit.json()["total_minutes"] == 90

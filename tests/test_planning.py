import pytest

from api.schemas.orm.week import Week

KID = {"id": "kid", "name": "Kid", "abbreviation": "K", "color": "pink"}


async def test_calendar_week_round_trip_and_html_page(authenticated_client, other_client):
    c = authenticated_client
    res = await c.put("/api/weeks/2027-01-06T05:00:00Z", json={"notes": "hello"})
    assert res.status_code == 200 and res.json()["week_start"].startswith("2027-01-04")
    weeks = (await c.get("/api/weeks", params={"start_date": "2027-01-04T00:00:00", "end_date": "2027-01-18T00:00:00"})).json()
    assert [w["notes"] for w in weeks] == ["hello", None, None]
    assert (await c.get("/api/weeks/2027-01-04/page")).status_code in (404, 422)
    await c.put("/api/weeks/2027-01-04T00:00:00/page", json={"html": "<p>x</p>"})
    assert (await c.get("/api/weeks/2027-01-04T00:00:00/page")).json()["html"] == "<p>x</p>"
    assert (await other_client.get("/api/weeks/2027-01-04T00:00:00")).json()["notes"] is None


async def test_invite_shares_data(authenticated_client, other_client):
    await authenticated_client.post("/api/camps", json={"name": "Art"})
    assert (await other_client.get("/api/camps")).json() == []
    code = (await authenticated_client.post("/api/family/invite")).json()["code"]
    joined = await other_client.post("/api/family/join", json={"code": code})
    assert len(joined.json()["members"]) == 2
    assert [c["name"] for c in (await other_client.get("/api/camps")).json()] == ["Art"]
    assert (await other_client.post("/api/family/join", json={"code": code})).status_code == 404


async def test_camp_plan_gaps_costs_and_calendar(authenticated_client, other_client):
    c = authenticated_client
    await c.put("/api/settings", json={"child_groups": [KID]})
    camp = (await c.post("/api/camps", json={"name": "Art", "cost_per_week": 200, "registration_opens": "2099-02-01"})).json()
    slot = {"child_id": "kid", "week_start": "2027-06-16", "camp_id": camp["id"], "status": "booked"}
    assert (await c.put("/api/camps/weeks", json=slot)).json()["week_start"] == "2027-06-14"
    plan = (await c.get("/api/camps/plan", params={"start": "2027-06-14", "end": "2027-06-21"})).json()
    assert plan["booked_cost"] == 200 and [g["week_start"] for g in plan["gaps"]] == ["2027-06-21"]
    assert plan["deadlines"][0]["kind"] == "registration"
    week = (await c.get("/api/weeks/2027-06-14T00:00:00")).json()
    assert week["camps"] == [{"child_name": "Kid", "camp_name": "Art", "status": "booked"}]
    assert (await other_client.put(f"/api/camps/{camp['id']}", json={"name": "x"})).status_code == 404
    assert (await c.put("/api/camps/weeks", json={**slot, "child_id": "nobody"})).status_code == 422
    await c.delete(f"/api/camps/{camp['id']}")
    assert (await c.get("/api/camps/plan", params={"start": "2027-06-14"})).json()["slots"] == []


async def test_meals_build_a_shopping_list_once(authenticated_client):
    c = authenticated_client
    recipe = (await c.post("/api/recipes", json={"title": "Soup", "ingredients": [{"raw": "2 onions"}]})).json()
    meal = await c.put("/api/meals/2027-01-05", json={"recipe_id": recipe["id"]})
    assert meal.json()["title"] == "Soup"
    assert (await c.put("/api/meals/2027-01-06", json={})).status_code == 422
    week = {"start": "2027-01-04", "end": "2027-01-10"}
    await c.post("/api/meals/shopping/build", json=week)
    items = (await c.post("/api/meals/shopping/build", json=week)).json()
    assert [i["text"] for i in items] == ["2 onions"]
    await c.put(f"/api/meals/shopping/{items[0]['id']}", json={"checked": True})
    await c.delete("/api/meals/shopping/checked")
    assert (await c.get("/api/meals/shopping")).json() == []
    today = (await c.get("/api/today", params={"day": "2027-01-05"})).json()
    assert today["dinner"]["title"] == "Soup"


async def test_trip_items(authenticated_client, other_client):
    c = authenticated_client
    trip = (await c.post("/api/trips", json={"name": "Beach", "start_date": "2027-07-01"})).json()
    trip = (await c.post(f"/api/trips/{trip['id']}/items", json={"kind": "booking", "title": "Hotel", "cost": 500})).json()
    item = trip["items"][0]["id"]
    trip = (await c.put(f"/api/trips/{trip['id']}/items/{item}", json={"done": True})).json()
    assert trip["spent"] == 500
    assert (await other_client.get(f"/api/trips/{trip['id']}")).status_code == 404
    assert (await c.put(f"/api/trips/{trip['id']}/items/nope", json={"done": True})).status_code == 404
    assert (await c.delete(f"/api/trips/{trip['id']}/items/{item}")).json()["items"] == []
    bad = await c.post("/api/trips", json={"name": "x", "start_date": "2027-07-02", "end_date": "2027-07-01"})
    assert bad.status_code == 422


async def test_registration_can_be_turned_off(client, monkeypatch):
    from api.config import get_settings

    monkeypatch.setattr(get_settings(), "allow_registration", False)
    res = await client.post("/api/auth/register", json={"name": "a", "email": "a@example.com", "password": "password123"})
    assert res.status_code == 403


async def test_days_written_with_a_date_still_show(authenticated_client):
    c = authenticated_client
    await c.put("/api/weeks/2026-12-28T00:00:00", json={"weekday_events": [
        {"title": "Heating service", "day": "Wednesday, December 30", "time": "12-4"}]})
    # As entries already in the database are: stored without passing through the API.
    await Week.get_motor_collection().update_many({}, {"$set": {"weekday_events.0.day": "Wednesday, December 30"}})

    week = (await c.get("/api/weeks/2026-12-28T00:00:00")).json()
    assert week["weekday_events"][0]["day"] == "wednesday"
    today = (await c.get("/api/today", params={"day": "2026-12-30"})).json()
    assert [e["title"] for e in today["events"]] == ["Heating service"]


async def test_add_event_by_date_appends_without_replacing(authenticated_client, other_client):
    c = authenticated_client
    await c.put("/api/weeks/2026-12-28T00:00:00", json={"weekday_events": [{"title": "School", "day": "monday"}]})
    body = {"date": "2026-12-30", "title": "Heating service", "time": "12-4"}
    first = (await c.post("/api/events", json=body)).json()
    assert first["created"] and first["day"] == "wednesday" and first["week_start"].startswith("2026-12-28")
    assert (await c.post("/api/events", json=body)).json()["created"] is False
    await c.post("/api/events", json={"date": "2027-01-02", "title": "Clines"})  # a Saturday, across the new year

    week = (await c.get("/api/weeks/2026-12-28T00:00:00")).json()
    assert [e["title"] for e in week["weekday_events"]] == ["School", "Heating service"]
    assert [(p["title"], p["day"]) for p in week["weekend_plans"]] == [("Clines", "saturday")]
    assert (await other_client.get("/api/weeks/2026-12-28T00:00:00")).json()["weekday_events"] == []

    for bad in ({"date": "2026-12-30", "title": " "}, {"title": "No date"}, {**body, "day": "friday"}):
        assert (await c.post("/api/events", json=bad)).status_code == 422


@pytest.mark.parametrize("day", ["2026-12-30", "tomorrow", ""])
async def test_week_update_refuses_a_day_that_would_not_show(authenticated_client, day):
    for field in ("weekday_events", "weekend_plans"):
        res = await authenticated_client.put("/api/weeks/2026-12-28T00:00:00", json={field: [{"title": "x", "day": day}]})
        assert res.status_code == 422 and "wednesday" in res.text

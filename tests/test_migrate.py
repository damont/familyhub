from datetime import datetime

import pytest
from beanie import PydanticObjectId
from motor.motor_asyncio import AsyncIOMotorClient

from api.utils.auth import hash_password
from scripts.migrate import MigrationError, migrate
from tests.conftest import MONGODB_URL, TEST_DB_NAME

ADA_CAL, ADA_REC, BO_CAL = PydanticObjectId(), PydanticObjectId(), PydanticObjectId()
MONDAY = datetime(2027, 1, 4)


@pytest.fixture
async def dbs(setup_test_db, tmp_path):
    client = AsyncIOMotorClient(MONGODB_URL)
    cal, rec = client["hub_src_calendar_test"], client["hub_src_recipes_test"]
    made = datetime(2026, 1, 1)
    await cal.users.insert_many([
        {"_id": ADA_CAL, "email": "Ada@example.com", "username": "Ada@example.com", "display_name": "Ada",
         "hashed_password": hash_password("short1"), "created_at": made,
         "settings": {"child_groups": [{"id": "kid", "name": "Kid", "abbreviation": "K", "color": "pink"}],
                      "default_months_out": 6}},
        {"_id": BO_CAL, "email": "bo@example.com", "username": "bo@example.com", "display_name": "Bo",
         "hashed_password": hash_password("password123"), "created_at": made},
    ])
    await rec.users.insert_one({"_id": ADA_REC, "email": "ada@example.com", "display_name": "Ada",
                                "hashed_password": hash_password("recipes-password"), "created_at": made})
    plan = {"title": "Zoo", "day": "saturday", "time": None, "description": None}
    await cal.weeks.insert_many([
        {"user_id": str(ADA_CAL), "week_start": MONDAY, "week_end": MONDAY, "weekend_plans": [plan],
         "notes": "Ada note", "created_at": made, "updated_at": made},
        {"user_id": str(BO_CAL), "week_start": MONDAY, "week_end": MONDAY, "weekend_plans": [plan],
         "notes": "Bo note", "created_at": made, "updated_at": datetime(2026, 2, 1),
         "html_page": "<h1>hi</h1>", "html_page_updated_at": made},
    ])
    await rec.recipes.insert_one({"user_id": str(ADA_REC), "title": "Soup", "created_at": made, "updated_at": made})
    key = f"photos/{ADA_REC}/a.jpg"
    await rec.photos.insert_one({"user_id": str(ADA_REC), "storage_key": key, "content_type": "image/jpeg",
                                 "size": 3, "created_at": made})
    old_uploads = tmp_path / "old"
    (old_uploads / key).parent.mkdir(parents=True)
    (old_uploads / key).write_bytes(b"abc")
    yield cal, rec, client[TEST_DB_NAME], old_uploads, tmp_path / "new", key
    await client.drop_database("hub_src_calendar_test")
    await client.drop_database("hub_src_recipes_test")
    client.close()


async def run(dbs, **kwargs):
    cal, rec, target, old, new, _ = dbs
    return await migrate(cal, rec, target, uploads_from=str(old), uploads_to=str(new), **kwargs)


async def test_dry_run_writes_nothing(dbs):
    report = await run(dbs)
    assert report.counts["users"]["copied"] == 2
    assert await dbs[2].users.count_documents({}) == 0
    assert not dbs[4].exists()


async def test_migrated_people_sign_in_and_see_their_data(dbs, client):
    await run(dbs, apply=True, families=["ada@example.com,BO@example.com"])
    for email, password in (("ada@example.com", "short1"), ("bo@example.com", "password123")):
        res = await client.post("/api/auth/login", json={"email": email, "password": password})
        assert res.status_code == 200, res.text
        headers = {"Authorization": f"Bearer {res.json()['access_token']}"}
        week = (await client.get("/api/weeks/2027-01-04T00:00:00", headers=headers)).json()
        assert week["notes"] == "Ada note\n\nBo note"
        assert len(week["weekend_plans"]) == 1 and week["has_html_page"]
        recipes = (await client.get("/api/recipes", headers=headers)).json()
        assert [r["title"] for r in recipes["items"]] == ["Soup"]
        settings = (await client.get("/api/settings", headers=headers)).json()
        assert settings["default_months_out"] == 6 and settings["child_groups"][0]["name"] == "Kid"
    assert (dbs[4] / dbs[5]).read_bytes() == b"abc"
    assert (await dbs[2].users.find_one({"email": "ada@example.com"}))["_id"] == ADA_CAL


async def test_separate_families_by_default(dbs):
    await run(dbs, apply=True)
    assert await dbs[2].families.count_documents({}) == 2
    assert await dbs[2].weeks.count_documents({}) == 2


async def test_running_again_keeps_hub_edits_unless_overwriting(dbs):
    await run(dbs, apply=True)
    await dbs[2].recipes.update_one({}, {"$set": {"title": "Edited in hub"}})
    report = await run(dbs, apply=True)
    assert report.counts["recipes"] == {"already_there": 1}
    assert (await dbs[2].recipes.find_one({}))["title"] == "Edited in hub"
    await run(dbs, apply=True, overwrite=True)
    assert (await dbs[2].recipes.find_one({}))["title"] == "Soup"
    assert await dbs[2].users.count_documents({}) == 2


async def test_old_databases_are_not_changed(dbs):
    before = [await dbs[0].users.find().to_list(None), await dbs[1].recipes.find().to_list(None)]
    await run(dbs, apply=True, overwrite=True)
    assert before == [await dbs[0].users.find().to_list(None), await dbs[1].recipes.find().to_list(None)]


async def test_unowned_weeks_are_reported_and_can_be_given_to_someone(dbs):
    week = {"week_start": datetime(2027, 3, 1), "notes": "from before accounts"}
    await dbs[0].weeks.insert_many([week, {"week_start": datetime(2027, 3, 8)}])
    report = await run(dbs)
    assert report.counts["weeks"]["unowned_empty_skipped"] == 1
    assert any("--unowned-weeks" in w for w in report.warnings)
    await run(dbs, apply=True, unowned_weeks="bo@example.com")
    kept = await dbs[2].weeks.find_one({"week_start": datetime(2027, 3, 1)})
    assert kept["notes"] == "from before accounts" and kept["family_id"] == str(BO_CAL)


async def test_skipped_account_and_its_weeks_stay_behind(dbs):
    old = await dbs[0].users.insert_one({"email": "old@example.com"})
    await dbs[0].weeks.insert_one({"user_id": str(old.inserted_id), "week_start": datetime(2027, 4, 5), "notes": "x"})
    report = await run(dbs, apply=True, skip=["OLD@example.com"])
    assert report.counts["weeks"]["skipped_account"] == 1
    assert not await dbs[2].users.find_one({"email": "old@example.com"})
    assert not await dbs[2].weeks.find_one({"week_start": datetime(2027, 4, 5)})


async def test_unknown_family_email_stops_before_writing(dbs):
    with pytest.raises(MigrationError):
        await run(dbs, apply=True, families=["nobody@example.com"])
    assert await dbs[2].users.count_documents({}) == 0

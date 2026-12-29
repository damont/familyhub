import json

import httpx
import pytest

from api.config import Settings
from api.services import events, vision
from worker.main import process, sweep
from tests.conftest import JPEG

REPLY = {
    "title": "Grandma's Soup",
    "servings": "6",
    "prep_minutes": "10",
    "cook_minutes": 30,
    "tags": ["Soup", " dinner "],
    "ingredients": [{"text": "2 cups chicken stock", "group": None}, "1 onion, diced"],
    "steps": [{"text": "Simmer."}, "Serve."],
}


@pytest.fixture
def bus(monkeypatch):
    """Capture published events instead of sending them to Redis; `run()` plays them to the worker."""
    sent: list[tuple[str, dict]] = []

    async def publish(topic, data):
        sent.append((topic, data))

    monkeypatch.setattr(events, "publish", publish)

    class Bus:
        events = sent

        async def run(self):
            while sent:
                topic, data = sent.pop(0)
                await process(topic, data)

    return Bus()


@pytest.fixture
def llm(monkeypatch):
    """Turn on the vision model and fake its HTTP endpoint. `calls` records requests."""
    calls: list[dict] = []
    state = {"status": 200, "content": "```json\n" + json.dumps(REPLY) + "\n```"}

    monkeypatch.setattr(
        "api.services.vision.get_settings",
        lambda: Settings(llm_api_key="secret-key", llm_base_url="https://llm.example/v1/", llm_model="vl-test"),
    )
    real_client = httpx.AsyncClient

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append({"url": str(request.url), "auth": request.headers.get("authorization"), "body": json.loads(request.content)})
        if state["status"] != 200:
            return httpx.Response(state["status"], text="nope")
        return httpx.Response(200, json={"choices": [{"message": {"content": state["content"]}}]})

    monkeypatch.setattr(
        "api.services.vision.httpx.AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )
    state["calls"] = calls
    return state


def test_vision_is_off_by_default():
    assert Settings(_env_file=None).llm_api_key is None


async def test_photo_import_is_read_by_the_vision_model(authenticated_client, llm, bus):
    res = await authenticated_client.post("/api/imports/images", files=[("files", ("a.jpg", JPEG, "image/jpeg"))])
    assert res.status_code == 201, res.text
    assert bus.events == [("import_queued", {"import_id": res.json()["id"]})]
    assert res.json()["status"] == "queued"  # the API answers before the worker reads anything
    await bus.run()
    imp = (await authenticated_client.get(f"/api/imports/{res.json()['id']}")).json()
    assert imp["status"] == "done" and imp["method"] == "vision", imp

    recipe = (await authenticated_client.get(f"/api/recipes/{imp['recipe_id']}")).json()
    assert recipe["title"] == "Grandma's Soup"
    assert recipe["needs_review"] is True
    assert recipe["tags"] == ["soup", "dinner"]
    assert recipe["prep_minutes"] == 10 and recipe["cook_minutes"] == 30
    assert recipe["ingredients"][0]["quantity"] == "2" and recipe["ingredients"][0]["unit"] == "cups"
    assert [s["text"] for s in recipe["steps"]] == ["Simmer.", "Serve."]
    assert recipe["photo_ids"] == imp["photo_ids"]

    call = llm["calls"][0]
    assert call["url"] == "https://llm.example/v1/chat/completions"
    assert call["auth"] == "Bearer secret-key"
    assert call["body"]["model"] == "vl-test"
    parts = call["body"]["messages"][0]["content"]
    assert parts[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")


@pytest.mark.parametrize(
    "status,content,expect",
    [
        (401, "", "API key"),
        (429, "", "busy"),
        (500, "", "error (500)"),
        (200, "I could not read that", "not a recipe"),
        (200, '{"error": "no recipe found"}', "No recipe could be found"),
        (200, '{"title": "Empty"}', "No recipe could be found"),
    ],
)
async def test_failures_become_a_failed_import_with_a_message(authenticated_client, llm, bus, status, content, expect):
    llm["status"], llm["content"] = status, content
    res = await authenticated_client.post("/api/imports/images", files=[("files", ("a.jpg", JPEG, "image/jpeg"))])
    await bus.run()
    imp = (await authenticated_client.get(f"/api/imports/{res.json()['id']}")).json()
    assert imp["status"] == "failed" and expect in imp["message"]
    assert "secret-key" not in json.dumps(imp)

    # Try again works once the model answers properly
    llm["status"], llm["content"] = 200, json.dumps(REPLY)
    assert (await authenticated_client.post(f"/api/imports/{imp['id']}/retry")).status_code == 200
    assert bus.events == [("import_queued", {"import_id": imp["id"]})]
    await bus.run()
    again = (await authenticated_client.get(f"/api/imports/{imp['id']}")).json()
    assert again["status"] == "done" and again["method"] == "vision"


async def test_without_a_key_photos_wait_for_an_agent(authenticated_client, bus):
    res = await authenticated_client.post("/api/imports/images", files=[("files", ("a.jpg", JPEG, "image/jpeg"))])
    await bus.run()  # the worker sees the event and leaves it alone
    imp = (await authenticated_client.get(f"/api/imports/{res.json()['id']}")).json()
    assert imp["status"] == "queued" and "agent" in imp["message"]


async def test_sweep_reads_imports_the_worker_never_heard_about(authenticated_client, llm, bus):
    res = await authenticated_client.post("/api/imports/images", files=[("files", ("a.jpg", JPEG, "image/jpeg"))])
    bus.events.clear()  # the event was lost (Redis down, worker restarting)
    await sweep()
    imp = (await authenticated_client.get(f"/api/imports/{res.json()['id']}")).json()
    assert imp["status"] == "done" and imp["method"] == "vision"
    assert len(llm["calls"]) == 1
    await sweep()  # nothing left to do
    assert len(llm["calls"]) == 1


async def test_a_claimed_import_is_not_read_twice(authenticated_client, llm, bus):
    res = await authenticated_client.post("/api/imports/images", files=[("files", ("a.jpg", JPEG, "image/jpeg"))])
    assert (await authenticated_client.post(f"/api/imports/{res.json()['id']}/claim")).status_code == 200  # an agent took it
    await bus.run()
    assert llm["calls"] == []


async def test_publish_writes_to_a_redis_stream():
    import fakeredis.aioredis

    r = fakeredis.aioredis.FakeRedis(decode_responses=True)
    events.set_redis(r)
    try:
        await events.publish("import_queued", {"import_id": "abc"})
        (_, fields), = await r.xrange("import_queued")
        assert json.loads(fields["data"]) == {"import_id": "abc"}
    finally:
        events.set_redis(None)
        await r.aclose()


async def test_publish_survives_redis_being_down(caplog):
    class Down:
        async def xadd(self, *a, **k):
            raise ConnectionError("down")

    events.set_redis(Down())
    try:
        await events.publish("import_queued", {"import_id": "abc"})  # must not raise
    finally:
        events.set_redis(None)

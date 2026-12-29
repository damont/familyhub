import os

import pytest
from beanie import init_beanie
from httpx import ASGITransport, AsyncClient
from motor.motor_asyncio import AsyncIOMotorClient

from api.main import DOCUMENT_MODELS, app
from api.schemas.orm.user import User
from api.services.families import ensure_family
from api.services.storage import LocalStorageBackend, set_storage
from api.utils.auth import create_access_token, hash_password

# Always suffixed _test so the real database is never touched.
TEST_DB_NAME = "family_hub_test"
MONGODB_URL = os.environ.get("TEST_MONGODB_URL", "mongodb://localhost:27017")

# A real 1x1 PNG and JPEG header, enough for the type check.
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 32


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
async def setup_test_db(tmp_path):
    client = AsyncIOMotorClient(MONGODB_URL)
    await init_beanie(database=client[TEST_DB_NAME], document_models=DOCUMENT_MODELS)
    set_storage(LocalStorageBackend(str(tmp_path / "uploads")))
    yield
    set_storage(None)
    await client.drop_database(TEST_DB_NAME)
    client.close()


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _make_client(email: str):
    user = User(email=email, display_name=email.split("@")[0], hashed_password=hash_password("password123"))
    await user.insert()
    await ensure_family(user)
    token = create_access_token(str(user.id))
    transport = ASGITransport(app=app)
    c = AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": f"Bearer {token}"})
    return c, user


@pytest.fixture
async def authenticated_client():
    c, _ = await _make_client("cook@example.com")
    async with c:
        yield c


@pytest.fixture
async def other_client():
    c, _ = await _make_client("other@example.com")
    async with c:
        yield c

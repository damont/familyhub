import logging
from contextlib import asynccontextmanager

from beanie import init_beanie
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient

from api.config import get_settings
from api.routes import auth, camps, events, family, imports, meals, photos, recipes, settings, today, trips, weeks
from api.services.events import close_events, init_events
from api.schemas.orm.camp import Camp, CampWeek
from api.schemas.orm.family import Family
from api.schemas.orm.meal import Meal, ShoppingItem
from api.schemas.orm.password_reset import PasswordResetToken
from api.schemas.orm.trip import Trip
from api.schemas.orm.week import Week
from api.schemas.orm.photo import Photo
from api.schemas.orm.recipe import Recipe
from api.schemas.orm.recipe_import import RecipeImport
from api.schemas.orm.user import User

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

DOCUMENT_MODELS = [
    User, PasswordResetToken, Family, Week, Recipe, Photo, RecipeImport,
    Camp, CampWeek, Meal, ShoppingItem, Trip,
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    client = AsyncIOMotorClient(settings.mongodb_url)
    await init_beanie(database=client[settings.mongodb_db_name], document_models=DOCUMENT_MODELS)
    logger.info("Connected to MongoDB database: %s", settings.mongodb_db_name)
    await init_events(settings.redis_url)
    yield
    await close_events()
    client.close()
    logger.info("Disconnected from MongoDB")


app = FastAPI(
    title="Rabid Flamingos Family Hub API",
    description=(
        "A family's calendar, recipes, meal plan, summer camps and trips. Used by the web app and by AI agents. "
        "Data is shared by everyone in the signed-in user's family. Weeks start on Monday; dates are YYYY-MM-DD. "
        "To add to the calendar, POST /api/events with a date. "
        "Agents read recipe photo imports from /api/imports?status=queued and send the recipe back."
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/api/agent",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
for module, prefix in [(today, "today"), (family, "family"), (settings, "settings"), (weeks, "weeks"), (events, "events"),
                       (camps, "camps"), (meals, "meals"), (trips, "trips")]:
    app.include_router(module.router, prefix=f"/api/{prefix}", tags=[prefix])
app.include_router(recipes.router, prefix="/api/recipes", tags=["recipes"])
app.include_router(photos.router, prefix="/api/photos", tags=["photos"])
app.include_router(imports.router, prefix="/api/imports", tags=["imports"])


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}


@app.get("/api/schema")
async def get_schema():
    return app.openapi()

"""Read a photographed recipe with an OpenAI-compatible vision model (Nebius by default).

Only talks to the configured LLM_BASE_URL. The key never leaves the server and is
never logged or returned.
"""
import base64
import json
import logging
import re
from typing import Any, Optional

import httpx

from api.config import get_settings
from api.schemas.dto.recipe import RecipeCreate
from api.schemas.orm.recipe import Step
from api.services.ingredients import parse_ingredient

logger = logging.getLogger(__name__)


class VisionError(Exception):
    """Reading the pictures failed. The message is safe to show the user."""


PROMPT = """You are reading photographs of a recipe (a cookbook page, a recipe card, a screenshot or handwriting).
Copy the recipe exactly as written. Do not invent anything that is not visible.
Answer with ONE JSON object and nothing else, in this shape:
{
  "title": "string",
  "description": "one or two sentences, or null",
  "servings": "e.g. 4, or 12 cookies, or null",
  "prep_minutes": number or null,
  "cook_minutes": number or null,
  "total_minutes": number or null,
  "cuisine": "string or null",
  "tags": ["up to 6 short lowercase words, like dinner, vegetarian"],
  "ingredients": [{"text": "1 1/2 cups all-purpose flour", "group": "For the sauce, or null"}],
  "steps": [{"text": "Whisk the flour and sugar.", "group": null}],
  "notes": "tips or notes printed on the page, or null"
}
Keep each ingredient on its own line exactly as printed, quantity included. Several pictures are
parts of the same recipe, in order. If the pictures do not contain a recipe, answer {"error": "no recipe found"}."""


def enabled() -> bool:
    return bool(get_settings().llm_api_key)


def _json_from(text: str) -> dict[str, Any]:
    """Models sometimes wrap JSON in ``` fences or add a sentence. Take the outermost object."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise VisionError("The reader's answer was not a recipe. Try again, or use a clearer picture.")
    try:
        value = json.loads(text[start : end + 1])
    except ValueError:
        raise VisionError("The reader's answer was garbled. Try again.")
    if not isinstance(value, dict):
        raise VisionError("The reader's answer was not a recipe. Try again.")
    return value


def _minutes(value: Any) -> Optional[int]:
    try:
        n = int(float(value))
    except (TypeError, ValueError):
        return None
    return n if 0 <= n <= 100000 else None


def _text(value: Any) -> Optional[str]:
    if value is None:
        return None
    s = str(value).strip()
    return s or None


def _lines(items: Any, key: str = "text") -> list[tuple[str, Optional[str]]]:
    out: list[tuple[str, Optional[str]]] = []
    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict):
            line, group = _text(item.get(key)), _text(item.get("group"))
        else:
            line, group = _text(item), None
        if line:
            out.append((line, group))
    return out


def to_recipe(data: dict[str, Any]) -> RecipeCreate:
    if data.get("error"):
        raise VisionError("No recipe could be found in those pictures.")
    title = _text(data.get("title"))
    ingredients = [parse_ingredient(line, group) for line, group in _lines(data.get("ingredients"))]
    steps = [Step(text=line, group=group) for line, group in _lines(data.get("steps"))]
    if not title or not (ingredients or steps):
        raise VisionError("No recipe could be found in those pictures.")
    tags = [t.strip().lower() for t in (data.get("tags") or []) if isinstance(t, str) and t.strip()][:8]
    return RecipeCreate(
        title=title[:200],
        description=_text(data.get("description")),
        servings=_text(data.get("servings")),
        prep_minutes=_minutes(data.get("prep_minutes")),
        cook_minutes=_minutes(data.get("cook_minutes")),
        total_minutes=_minutes(data.get("total_minutes")),
        cuisine=_text(data.get("cuisine")),
        tags=tags,
        ingredients=ingredients,
        steps=steps,
        notes=_text(data.get("notes")),
    )


async def read_recipe(images: list[tuple[bytes, str]]) -> RecipeCreate:
    """images: (bytes, content_type) pairs. Raises VisionError with a user-safe message."""
    settings = get_settings()
    if not settings.llm_api_key:
        raise VisionError("Automatic reading is not set up.")
    content: list[dict[str, Any]] = [{"type": "text", "text": PROMPT}]
    for data, content_type in images:
        encoded = base64.b64encode(data).decode()
        content.append({"type": "image_url", "image_url": {"url": f"data:{content_type};base64,{encoded}"}})
    body = {
        "model": settings.llm_model,
        "messages": [{"role": "user", "content": content}],
        "temperature": 0,
        "max_tokens": 4000,
    }
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            res = await client.post(url, json=body, headers={"Authorization": f"Bearer {settings.llm_api_key}"})
    except httpx.TimeoutException:
        raise VisionError("The reader took too long. Try again.")
    except httpx.HTTPError as exc:
        logger.warning("Vision request failed: %s", type(exc).__name__)
        raise VisionError("Could not reach the reader. Try again later.")
    if res.status_code in (401, 403):
        raise VisionError("The reader rejected the API key. Check LLM_API_KEY.")
    if res.status_code == 429:
        raise VisionError("The reader is busy right now. Try again in a minute.")
    if res.status_code >= 400:
        logger.warning("Vision request answered %s: %s", res.status_code, res.text[:300])
        raise VisionError(f"The reader answered with an error ({res.status_code}). Check LLM_MODEL.")
    try:
        text = res.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise VisionError("The reader's answer was empty. Try again.")
    if isinstance(text, list):  # some servers return content parts
        text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
    return to_recipe(_json_from(str(text)))

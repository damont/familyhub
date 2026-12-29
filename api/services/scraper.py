"""Read a recipe from a web page.

Most recipe sites publish a schema.org `Recipe` as JSON-LD. We fetch the page
(carefully: only public hosts), find that block and map it to our own shape.
A page with no structured recipe returns None and the import is handed to an agent.
"""

import asyncio
import ipaddress
import json
import logging
import re
import socket
from html import unescape
from html.parser import HTMLParser
from typing import Any, Optional
from urllib.parse import urljoin, urlparse

import httpx

from api.config import get_settings

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0 Safari/537.36 RecipeBox/1.0"
)
MAX_REDIRECTS = 5


class ScrapeError(Exception):
    """A page could not be fetched. The message is safe to show to the user."""


# --- fetching ---------------------------------------------------------------


def _is_public_ip(value: str) -> bool:
    try:
        return ipaddress.ip_address(value).is_global
    except ValueError:
        return False


async def check_public_url(url: str) -> str:
    """Return the URL if it is http(s) on a public host, else raise ScrapeError."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ScrapeError("That doesn't look like a web link (it must start with http:// or https://).")
    host = parsed.hostname
    if host.lower() in ("localhost",) or host.lower().endswith((".local", ".internal", ".lan")):
        raise ScrapeError("That address is not a public website.")
    try:
        literal = ipaddress.ip_address(host)
        addresses = [str(literal)]
    except ValueError:
        try:
            infos = await asyncio.to_thread(
                socket.getaddrinfo, host, parsed.port or (443 if parsed.scheme == "https" else 80),
                0, socket.SOCK_STREAM,
            )
        except socket.gaierror:
            raise ScrapeError("Could not find that website.")
        addresses = [info[4][0] for info in infos]
    if not addresses or not all(_is_public_ip(a) for a in addresses):
        raise ScrapeError("That address is not a public website.")
    return parsed.geturl()


async def _get(url: str, accept: str, max_bytes: int, timeout: float) -> tuple[bytes, str, str]:
    """GET with manual redirects so every hop is checked. Returns (body, content_type, final_url)."""
    current = url
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False,
                                 headers={"User-Agent": USER_AGENT, "Accept": accept}) as client:
        for _ in range(MAX_REDIRECTS + 1):
            current = await check_public_url(current)
            try:
                async with client.stream("GET", current) as response:
                    if response.is_redirect:
                        location = response.headers.get("location")
                        if not location:
                            raise ScrapeError("The website sent a broken redirect.")
                        current = urljoin(current, location)
                        continue
                    if response.status_code >= 400:
                        raise ScrapeError(f"The website answered with an error ({response.status_code}).")
                    body = bytearray()
                    async for chunk in response.aiter_bytes():
                        body.extend(chunk)
                        if len(body) > max_bytes:
                            raise ScrapeError("That page is too large to read.")
                    return bytes(body), response.headers.get("content-type", ""), current
            except httpx.TimeoutException:
                raise ScrapeError("The website took too long to answer.")
            except httpx.HTTPError:
                raise ScrapeError("Could not reach that website.")
    raise ScrapeError("The website redirected too many times.")


async def fetch_html(url: str) -> tuple[str, str]:
    """Fetch a page. Returns (html_text, final_url)."""
    settings = get_settings()
    body, content_type, final_url = await _get(
        url, "text/html,application/xhtml+xml", settings.scrape_max_bytes, settings.scrape_timeout_seconds
    )
    if content_type and "html" not in content_type.lower() and "xml" not in content_type.lower():
        raise ScrapeError("That link isn't a web page.")
    return body.decode("utf-8", errors="replace"), final_url


async def fetch_image(url: str, max_bytes: int) -> tuple[bytes, str]:
    """Fetch a picture. Returns (bytes, final_url). Raises ScrapeError."""
    settings = get_settings()
    body, _, final_url = await _get(url, "image/*", max_bytes, settings.scrape_timeout_seconds)
    return body, final_url


# --- parsing ----------------------------------------------------------------


class _JsonLdCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[str] = []
        self._capture = False
        self._buf: list[str] = []
        self.og: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        values = dict(attrs)
        if tag == "script" and (values.get("type") or "").lower() == "application/ld+json":
            self._capture = True
            self._buf = []
        elif tag == "meta" and (values.get("property") or "").startswith("og:") and values.get("content"):
            self.og[values["property"]] = values["content"]  # type: ignore[index]

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._capture:
            self._capture = False
            self.blocks.append("".join(self._buf))

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._buf.append(data)


def _walk(node: Any):
    if isinstance(node, list):
        for item in node:
            yield from _walk(item)
    elif isinstance(node, dict):
        yield node
        for key in ("@graph", "mainEntity", "mainEntityOfPage", "itemListElement"):
            if key in node:
                yield from _walk(node[key])


def _is_recipe(node: dict) -> bool:
    kind = node.get("@type")
    kinds = kind if isinstance(kind, list) else [kind]
    return any(isinstance(k, str) and k.lower().endswith("recipe") for k in kinds)


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return " ".join(t for t in (_text(v) for v in value) if t)
    if isinstance(value, dict):
        return _text(value.get("text") or value.get("name") or "")
    cleaned = re.sub(r"<[^>]+>", " ", str(value))
    return re.sub(r"\s+", " ", unescape(cleaned)).strip()


def parse_duration(value: Any) -> Optional[int]:
    """ISO 8601 duration ("PT1H30M") to minutes."""
    if not isinstance(value, str):
        return None
    match = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?", value.strip(), re.IGNORECASE)
    if not match:
        return None
    days, hours, minutes, seconds = match.groups()
    total = int(days or 0) * 1440 + int(hours or 0) * 60 + int(minutes or 0) + (1 if seconds and float(seconds) >= 30 else 0)
    return total or None


def _instructions(value: Any, group: Optional[str] = None) -> list[dict]:
    steps: list[dict] = []
    if isinstance(value, str):
        text = value.replace("<br>", "\n").replace("<br/>", "\n").replace("</li>", "\n").replace("</p>", "\n")
        for line in re.split(r"\r?\n+", text):
            cleaned = _text(line)
            if cleaned:
                steps.append({"text": cleaned, "group": group})
    elif isinstance(value, list):
        for item in value:
            steps.extend(_instructions(item, group))
    elif isinstance(value, dict):
        kind = value.get("@type")
        if kind == "HowToSection" or "itemListElement" in value:
            steps.extend(_instructions(value.get("itemListElement"), _text(value.get("name")) or group))
        else:
            cleaned = _text(value.get("text") or value.get("name"))
            if cleaned:
                steps.append({"text": cleaned, "group": group})
    return steps


def _image_url(value: Any, base: str) -> Optional[str]:
    if isinstance(value, str):
        return urljoin(base, value)
    if isinstance(value, list):
        for item in value:
            found = _image_url(item, base)
            if found:
                return found
    if isinstance(value, dict):
        return _image_url(value.get("url") or value.get("contentUrl"), base)
    return None


def _servings(value: Any) -> Optional[str]:
    items = value if isinstance(value, list) else [value]
    texts = [_text(v) for v in items if v is not None]
    for t in texts:
        if re.search(r"\d", t):
            return t[:60]
    return texts[0][:60] if texts and texts[0] else None


def _tags(recipe: dict) -> list[str]:
    tags: list[str] = []
    for key in ("recipeCategory", "recipeCuisine", "keywords"):
        value = recipe.get(key)
        parts = value if isinstance(value, list) else re.split(r"[,;]", str(value or ""))
        for part in parts:
            tag = _text(part).lower()
            if tag and tag not in tags and len(tag) <= 40:
                tags.append(tag)
    return tags[:8]


def extract_recipe(html: str, page_url: str) -> Optional[dict]:
    """Return a dict shaped like RecipeCreate (plus `image_url`), or None if the page has no recipe."""
    collector = _JsonLdCollector()
    try:
        collector.feed(html)
    except Exception:  # malformed HTML must never break an import
        logger.warning("Could not fully parse page HTML", exc_info=True)

    for block in collector.blocks:
        try:
            data = json.loads(block.strip(), strict=False)
        except ValueError:
            continue
        for node in _walk(data):
            if not _is_recipe(node):
                continue
            ingredients = [_text(i) for i in (node.get("recipeIngredient") or node.get("ingredients") or [])]
            ingredients = [i for i in ingredients if i]
            steps = _instructions(node.get("recipeInstructions"))
            title = _text(node.get("name")) or collector.og.get("og:title", "")
            if not title or not (ingredients or steps):
                continue
            author = node.get("author")
            if isinstance(author, list) and author:
                author = author[0]
            cuisine = _text(node.get("recipeCuisine")) or None
            return {
                "title": title[:200],
                "description": _text(node.get("description")) or None,
                "ingredients": [{"raw": i} for i in ingredients],
                "steps": steps,
                "prep_minutes": parse_duration(node.get("prepTime")),
                "cook_minutes": parse_duration(node.get("cookTime")),
                "total_minutes": parse_duration(node.get("totalTime")),
                "servings": _servings(node.get("recipeYield")),
                "tags": _tags(node),
                "cuisine": cuisine[:60] if cuisine else None,
                "author": _text(author.get("name") if isinstance(author, dict) else author) or None,
                "image_url": _image_url(node.get("image"), page_url) or collector.og.get("og:image"),
            }
    return None

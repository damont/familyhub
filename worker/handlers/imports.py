import logging

from api.services import imports as import_service
from api.services import vision
from worker.registry import handles

logger = logging.getLogger(__name__)


@handles("import_queued")
async def on_import_queued(data: dict) -> None:
    """A photo import is waiting. Read it if this server has a vision model; otherwise leave it for an agent."""
    if not vision.enabled():
        return
    await import_service.auto_read(data["import_id"])

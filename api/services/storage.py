import asyncio
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

from api.config import get_settings

logger = logging.getLogger(__name__)


class StorageBackend(ABC):
    """Where uploaded photo bytes live. Keys look like `photos/<user_id>/<photo_id>.jpg`."""

    @abstractmethod
    async def save(self, key: str, data: bytes, content_type: Optional[str] = None) -> str: ...

    @abstractmethod
    async def load(self, key: str) -> Optional[bytes]: ...

    @abstractmethod
    async def delete(self, key: str) -> bool: ...

    @abstractmethod
    async def exists(self, key: str) -> bool: ...


class LocalStorageBackend(StorageBackend):
    """Files on local disk (a mounted volume on the Pi)."""

    def __init__(self, base_dir: str = "./uploads"):
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = (self.base_dir / key).resolve()
        if self.base_dir != path and self.base_dir not in path.parents:
            raise ValueError("Invalid storage key")
        return path

    async def save(self, key: str, data: bytes, content_type: Optional[str] = None) -> str:
        path = self._path(key)

        def _write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        await asyncio.to_thread(_write)
        return key

    async def load(self, key: str) -> Optional[bytes]:
        path = self._path(key)
        if not path.is_file():
            return None
        return await asyncio.to_thread(path.read_bytes)

    async def delete(self, key: str) -> bool:
        path = self._path(key)
        if path.is_file():
            await asyncio.to_thread(path.unlink)
            return True
        return False

    async def exists(self, key: str) -> bool:
        return self._path(key).is_file()


_backend: Optional[StorageBackend] = None


def get_storage() -> StorageBackend:
    global _backend
    if _backend is None:
        settings = get_settings()
        if settings.storage_backend != "local":
            raise RuntimeError(f"Unsupported STORAGE_BACKEND: {settings.storage_backend}")
        _backend = LocalStorageBackend(settings.upload_dir)
    return _backend


def set_storage(backend: Optional[StorageBackend]) -> None:
    """Swap the backend (tests point it at a temp directory)."""
    global _backend
    _backend = backend

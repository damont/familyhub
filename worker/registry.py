"""Handler registry. Kept apart from worker.main so `python -m worker.main` and the
handlers share one registry (a module run with -m is loaded as __main__)."""
from typing import Awaitable, Callable

Handler = Callable[[dict], Awaitable[None]]
HANDLERS: dict[str, list[Handler]] = {}


def handles(topic: str):
    def decorator(fn: Handler) -> Handler:
        HANDLERS.setdefault(topic, []).append(fn)
        return fn

    return decorator

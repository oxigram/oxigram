"""How filters are called: awaited, or run in the client's executor."""

from __future__ import annotations

import inspect
from functools import lru_cache
from typing import Any


def is_async_callable(obj: Any) -> bool:
    """Whether calling ``obj`` gives a coroutine, by the ``__call__`` of its
    type (the one a call uses). Remembered per type: every update asks it of
    every filter, and ``inspect.iscoroutinefunction`` is slow for that."""
    return _has_async_call(type(obj))  # type: ignore[arg-type]  # classes are hashable


# Bounded, as each `filters.create()` makes a type of its own: a bot that
# makes filters as it runs must not keep them all alive.
@lru_cache(maxsize=1024)
def _has_async_call(cls: type) -> bool:
    return inspect.iscoroutinefunction(cls.__call__)

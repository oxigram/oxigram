from __future__ import annotations

from typing import Any


class Update:
    """Base class for update objects."""

    # Set by ``filters.regex`` / ``filters.command`` on a match.
    matches: Any | None = None
    command: Any | None = None


__all__ = ["Update"]

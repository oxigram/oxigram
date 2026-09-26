from __future__ import annotations

from typing import Any


class Update:
    """Base class for update objects (Pyrogram-compatible placeholder)."""

    # Filter bookkeeping shared by every update kind (set by filters like
    # ``filters.regex`` / ``filters.command``).
    matches: Any | None = None
    command: Any | None = None


__all__ = ["Update"]

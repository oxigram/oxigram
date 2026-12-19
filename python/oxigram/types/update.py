from __future__ import annotations

from typing import Any

from ..errors import ContinuePropagation, StopPropagation
from .object import Object


class Update(Object):
    """Base class for update objects."""

    # Set by ``filters.regex`` / ``filters.command`` on a match.
    matches: Any | None = None
    command: Any | None = None

    def stop_propagation(self) -> None:
        """Stop handling this update: no later handler group runs."""
        raise StopPropagation

    def continue_propagation(self) -> None:
        """Leave this handler and go on to the next one in the group."""
        raise ContinuePropagation


__all__ = ["Update"]

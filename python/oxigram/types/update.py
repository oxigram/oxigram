from __future__ import annotations

from typing import Any

from ..errors import ContinuePropagation, StopPropagation
from .object import Object


class Update(Object):
    """The base of the update objects handlers receive, such as messages.

    It adds the propagation controls. Calling them from a handler ends it on
    the spot: they work by raising an exception the dispatcher catches.

    Attributes:
        matches (list): The ``re.Match`` objects ``filters.regex`` found,
            set on the update when it matches. ``None`` otherwise.
        command (list[str]): The command and its arguments, set by
            ``filters.command`` when it matches. ``None`` otherwise.
    """

    # Set by ``filters.regex`` / ``filters.command`` on a match.
    matches: Any | None = None
    command: Any | None = None

    def stop_propagation(self) -> None:
        """Stop handling this update: no handler in a later group runs.

        Raises:
            StopPropagation: Always; the dispatcher catches it.
        """
        raise StopPropagation

    def continue_propagation(self) -> None:
        """Leave this handler and let the next one in the same group handle the update.

        Raises:
            ContinuePropagation: Always; the dispatcher catches it.
        """
        raise ContinuePropagation


__all__ = ["Update"]

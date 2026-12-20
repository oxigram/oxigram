"""`Client.get_available_reactions` — the emoji reactions Telegram offers."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import AvailableReaction

if TYPE_CHECKING:
    from .. import Client


async def get_available_reactions(self: Client) -> list[AvailableReaction]:
    """Get every emoji reaction Telegram offers.

    The list includes reactions only Premium accounts can send
    (``is_premium``) and ones Telegram no longer offers (``is_active`` is
    ``False``).

    Returns:
        The reactions, as :class:`~oxigram.types.AvailableReaction` objects.

    Example:
        ```python
        reactions = await app.get_available_reactions()
        usable = [r.emoji for r in reactions if r.is_active and not r.is_premium]
        ```
    """
    payload = await self._call(self._require_client().get_available_reactions)
    return [AvailableReaction(**reaction) for reaction in payload]

"""`Client.can_send_story` — how many more stories may be posted."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def can_send_story(self: Client, chat_id: int | str = "me") -> int:
    """How many more stories the account may post in a chat right now.

    Raises:
        RPCError: the account cannot post there (for example
            ``STORIES_TOO_MUCH``, or a channel that needs more boosts).
    """
    resolved = await self._resolve_chat_id(chat_id)
    return int(await self._call(self._require_client().can_send_story, resolved))

"""`Client.hide_general_forum_topic` — hide a forum's General topic."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client

# The General topic's id.
_GENERAL = 1


async def hide_general_forum_topic(self: Client, chat_id: int | str) -> bool:
    """Hide a forum's General topic from the topic list (closing it too)."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().edit_forum_topic, resolved, _GENERAL, hidden=True)
    return True

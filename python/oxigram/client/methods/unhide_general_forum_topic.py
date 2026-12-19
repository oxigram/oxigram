"""`Client.unhide_general_forum_topic` — show a forum's hidden General topic again."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client

# The General topic's id.
_GENERAL = 1


async def unhide_general_forum_topic(self: Client, chat_id: int | str) -> bool:
    """Show a forum's hidden General topic again."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().edit_forum_topic, resolved, _GENERAL, hidden=False)
    return True

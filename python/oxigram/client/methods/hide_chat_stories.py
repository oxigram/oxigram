"""`Client.hide_chat_stories` — hide a chat's stories."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def hide_chat_stories(self: Client, chat_id: int | str) -> bool:
    """Hide a chat's stories (they move to the hidden ones)."""
    resolved = await self._resolve_chat_id(chat_id)
    return bool(await self._call(self._require_client().toggle_peer_stories_hidden, resolved, True))

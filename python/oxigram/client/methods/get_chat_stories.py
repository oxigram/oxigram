"""`Client.get_chat_stories` — the stories a chat has up."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._stories import stories_from

if TYPE_CHECKING:
    from ...types import Story
    from .. import Client


async def get_chat_stories(self: Client, chat_id: int | str) -> list[Story]:
    """The stories a user or channel has up right now, oldest first."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_peer_stories, resolved)
    return stories_from(self, payload)

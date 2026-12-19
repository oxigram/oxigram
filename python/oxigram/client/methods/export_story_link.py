"""`Client.export_story_link` — a story's t.me link."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def export_story_link(self: Client, chat_id: int | str, story_id: int) -> str:
    """The t.me link of a story (the chat needs a public username)."""
    resolved = await self._resolve_chat_id(chat_id)
    return await self._call(self._require_client().export_story_link, resolved, story_id)

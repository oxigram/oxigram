"""`Client.set_chat_title` — rename a group or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_title(self: Client, chat_id: int | str, title: str) -> bool:
    """Change the title of a group or channel.

    Raises:
        ValueError: ``chat_id`` is a user.
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_chat_title, resolved, title)
    return True

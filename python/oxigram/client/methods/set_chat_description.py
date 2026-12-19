"""`Client.set_chat_description` — set the description of a group or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_description(self: Client, chat_id: int | str, description: str) -> bool:
    """Change the description of a group or channel.

    Raises:
        ValueError: ``chat_id`` is a user.
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_chat_description, resolved, description)
    return True

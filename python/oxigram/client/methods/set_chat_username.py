"""`Client.set_chat_username` — set the public username of a supergroup or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_username(self: Client, chat_id: int | str, username: str | None) -> bool:
    """Set the public username of a supergroup or channel; ``None`` makes
    it private.

    Raises:
        ValueError: ``chat_id`` is a user or a basic group.
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(self._require_client().set_chat_username, resolved, username or "")
    )

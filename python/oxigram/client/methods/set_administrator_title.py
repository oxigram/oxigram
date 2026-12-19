"""`Client.set_administrator_title` — set an administrator's custom title."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_administrator_title(
    self: Client, chat_id: int | str, user_id: int | str, title: str
) -> bool:
    """Set the custom title of a supergroup's owner or administrator; their
    rights are kept.

    Raises:
        ValueError: the user is not the owner or an administrator.
    """
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    await self._call(self._require_client().set_administrator_title, resolved, resolved_user, title)
    return True

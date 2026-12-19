"""`Client.leave_chat` — leave a group or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def leave_chat(self: Client, chat_id: int | str, delete: bool = False) -> bool:
    """Leave a group or channel. For a basic group, ``delete`` also clears
    the dialog.

    Raises:
        ValueError: ``chat_id`` is a user.
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().leave_chat, resolved, delete)
    return True

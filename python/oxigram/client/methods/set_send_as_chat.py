"""`Client.set_send_as_chat` — choose the default identity to send as."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_send_as_chat(self: Client, chat_id: int | str, send_as_chat_id: int | str) -> bool:
    """Choose which identity (the account or one of its channels) messages
    to ``chat_id`` are sent as by default; see :meth:`get_send_as_chats`."""
    resolved = await self._resolve_chat_id(chat_id)
    send_as = await self._resolve_chat_id(send_as_chat_id)
    return bool(await self._call(self._require_client().set_send_as_chat, resolved, send_as))

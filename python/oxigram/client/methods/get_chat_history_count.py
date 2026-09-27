"""`Client.get_chat_history_count` — the number of messages in a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_chat_history_count(self: Client, chat_id: int | str) -> int:
    """The number of messages a chat holds.

    Pyrogram's figure: a one-message history window — private chats and
    basic groups answer without a total count (the page length is all the
    wire says there), supergroups and channels with the real total.
    """
    resolved = await self._resolve_chat_id(chat_id)
    return int(await self._call(self._require_client().get_chat_history_count, resolved))

"""`Client.get_boosts_status` — a chat's boost level and progress."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatBoostStatus

if TYPE_CHECKING:
    from .. import Client


async def get_boosts_status(self: Client, chat_id: int | str) -> ChatBoostStatus:
    """Get a chat's boost level, and how many boosts the next one needs.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat: a numeric chat id or a username (with or without
            ``@``).

    Returns:
        The chat's boost status.

    Example:
        ```python
        status = await app.get_boosts_status("channel")
        print(status.level, status.boost_count, status.next_level_boost_count)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    data = await self._call(self._require_client().get_boosts_status, resolved)
    return ChatBoostStatus._parse(data)

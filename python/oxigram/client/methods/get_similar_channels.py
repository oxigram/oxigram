"""`Client.get_similar_channels` — channels like a channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import Chat
    from .. import Client


async def get_similar_channels(self: Client, chat_id: int | str | None = None) -> list[Chat]:
    """Get channels Telegram recommends: ones like a channel, or like the
    channels you joined.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The channel: a numeric chat id or a username (with or without
            ``@``). Left out, the recommendations follow every channel you
            joined.

    Returns:
        The recommended channels.

    Example:
        ```python
        for chat in await app.get_similar_channels("telegram"):
            print(chat.title)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id) if chat_id is not None else None
    payload = await self._call(self._require_client().get_similar_channels, resolved)
    return [self._chat(chat) for chat in payload]

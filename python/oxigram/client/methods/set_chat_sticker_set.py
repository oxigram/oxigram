"""`Client.set_chat_sticker_set` — set a supergroup's sticker set."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_sticker_set(self: Client, chat_id: int | str, sticker_set_name: str) -> bool:
    """Set the sticker set of a supergroup, the one its members can use
    without adding it.

    You need the right to change the chat's info. Telegram only lets
    supergroups with enough members have a sticker set: check
    :attr:`~oxigram.types.Chat.can_set_sticker_set`.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The supergroup: a numeric chat id or a username (with or
            without ``@``).
        sticker_set_name: The set's short name, the one in its
            ``t.me/addstickers`` link (also :attr:`~oxigram.types.Sticker.set_name`).

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user or a basic group.

    Example:
        ```python
        await app.set_chat_sticker_set(chat_id, "Animals")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_chat_sticker_set, resolved, sticker_set_name)
    return True

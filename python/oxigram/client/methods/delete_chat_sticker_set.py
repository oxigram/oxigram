"""`Client.delete_chat_sticker_set` — remove a supergroup's sticker set."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_chat_sticker_set(self: Client, chat_id: int | str) -> bool:
    """Remove the sticker set of a supergroup, the one
    :meth:`Client.set_chat_sticker_set` set.

    You need the right to change the chat's info.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The supergroup: a numeric chat id or a username (with or
            without ``@``).

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user or a basic group.

    Example:
        ```python
        await app.delete_chat_sticker_set(chat_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_chat_sticker_set, resolved, None)
    return True

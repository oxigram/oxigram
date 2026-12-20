"""`Client.archive_chats` — move dialogs to the archive."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def archive_chats(self: Client, chat_ids: int | str | Iterable[int | str]) -> bool:
    """Move dialogs to the archive.

    User accounts only.

    Args:
        chat_ids: The chat to archive, or an iterable of chats: each a numeric
            chat id, a username (with or without ``@``), or ``"me"`` /
            ``"self"`` for your own Saved Messages.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.archive_chats(chat_id)

        await app.archive_chats([chat_id, "username"])
        ```
    """
    if isinstance(chat_ids, (int, str)):
        chat_ids = [chat_ids]
    resolved = [await self._resolve_chat_id(chat_id) for chat_id in chat_ids]
    await self._call(self._require_client().set_chats_folder, resolved, 1)
    return True

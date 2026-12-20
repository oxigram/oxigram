"""`Client.reorder_folders` — change the order of the chat folders."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def reorder_folders(
    self: Client, folder_ids: list[int], main_chat_list_position: int = 0
) -> bool:
    """Change the order of the account's chat folders.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        folder_ids: Every folder's id, in the new order.
        main_chat_list_position: Where the "All chats" list goes among the
            folders, from 0 (first, the default). Only Telegram Premium
            accounts can move it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.reorder_folders([4, 2, 3])
        ```
    """
    order = list(folder_ids)
    order.insert(main_chat_list_position, 0)
    return bool(await self._call(self._require_client().reorder_folders, order))

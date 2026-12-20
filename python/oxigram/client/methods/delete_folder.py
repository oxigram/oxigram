"""`Client.delete_folder` — delete a chat folder."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_folder(self: Client, folder_id: int) -> bool:
    """Delete a chat folder. Its chats stay in the chat list.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        folder_id: The folder's id (:attr:`Folder.id`).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.delete_folder(2)
        ```
    """
    return bool(await self._call(self._require_client().update_folder, folder_id))
